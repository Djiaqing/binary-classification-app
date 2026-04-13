import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
import pandas as pd
import os
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, confusion_matrix, precision_score, recall_score, f1_score
from torch.utils.data import DataLoader, TensorDataset

# 物理约束层
class PhysicsConstrainedLayer(nn.Module):
    """
    物理约束层：对单分子电导-位移数据进行物理约束
    约束1：电导值应在有效范围内 [G_min, G_max]
    约束2：电导变化率应平滑
    """
    def __init__(self, G_min=1e-5, G_max=1e-1, alpha=20, 
                 delta_G_thresh=0.05, beta=10, gamma=0.1):
        super().__init__()
        self.G_min = G_min
        self.G_max = G_max
        self.alpha = alpha  # 电导范围约束强度
        self.delta_G_thresh = delta_G_thresh
        self.beta = beta    # 变化率约束强度
        self.gamma = gamma  # 平滑约束强度
        
    def forward(self, x):
        """
        x: 输入数据 (batch_size, seq_len, 1)，单位 log(G/G0)
        返回: (x_processed, physics_mask)
        """
        batch_size, seq_len, _ = x.shape
        
        # 转换到线性尺度计算物理约束
        G_linear = torch.exp(x)  # 从log(G/G0)转换到G/G0
        
        # 约束1：电导范围约束
        # 创建软掩码：在有效范围内接近1，范围外接近0
        mask_range = torch.sigmoid(self.alpha * (G_linear - self.G_min)) * \
                     torch.sigmoid(self.alpha * (self.G_max - G_linear))
        
        # 约束2：电导变化率约束
        if seq_len > 1:
            delta_G = torch.abs(G_linear[:, 1:, :] - G_linear[:, :-1, :])
            delta_G = F.pad(delta_G, (0, 0, 0, 1), mode='replicate')  # 填充保持维度
            mask_smooth = torch.sigmoid(self.beta * (self.delta_G_thresh - delta_G))
        else:
            mask_smooth = torch.ones_like(G_linear)
        
        # 组合物理掩码
        physics_mask = mask_range * mask_smooth
        
        # 应用掩码到输入（软约束）
        x_processed = x * physics_mask + x * (1 - physics_mask) * self.gamma
        
        return x_processed, physics_mask


# 物理约束CNN模型
class PhysicsConstrainedCNN(nn.Module):
    """
    面向单分子电导-位移时序数据的物理约束CNN模型
    支持多分类任务，内置可解释性输出接口
    """
    def __init__(self, 
                 seq_len=200,          # 输入序列长度
                 num_classes=2,        # 分类类别数
                 use_physics_constraint=True,  # 是否启用物理约束层
                 # 物理约束层参数
                 G_min=1e-5, G_max=1e-1, alpha=20,
                 delta_G_thresh=0.05, beta=10, gamma=0.1,
                 # CNN架构参数
                 conv_channels=[16, 32, 64],  # 三层卷积的通道数
                 kernel_size=3,        # 卷积核尺寸
                 dropout_rate=0.3):    # Dropout比率
        super().__init__()
        self.use_physics_constraint = use_physics_constraint
        self.seq_len = seq_len
        
        # --- 1. 物理约束层（可选） ---
        if self.use_physics_constraint:
            self.physics_layer = PhysicsConstrainedLayer(
                G_min, G_max, alpha, delta_G_thresh, beta, gamma
            )
        
        # --- 2. CNN特征提取 backbone ---
        # 卷积块1
        self.conv_block1 = nn.Sequential(
            nn.Conv1d(in_channels=1, out_channels=conv_channels[0],
                      kernel_size=kernel_size, padding=kernel_size//2),
            nn.BatchNorm1d(conv_channels[0]),
            nn.ReLU(),
            nn.MaxPool1d(kernel_size=2, stride=2)
        )
        
        # 卷积块2
        self.conv_block2 = nn.Sequential(
            nn.Conv1d(in_channels=conv_channels[0], out_channels=conv_channels[1],
                      kernel_size=kernel_size, padding=kernel_size//2),
            nn.BatchNorm1d(conv_channels[1]),
            nn.ReLU(),
            nn.MaxPool1d(kernel_size=2, stride=2)
        )
        
        # 卷积块3
        self.conv_block3 = nn.Sequential(
            nn.Conv1d(in_channels=conv_channels[1], out_channels=conv_channels[2],
                      kernel_size=kernel_size, padding=kernel_size//2),
            nn.BatchNorm1d(conv_channels[2]),
            nn.ReLU(),
            nn.MaxPool1d(kernel_size=2, stride=2)
        )
        
        # --- 3. 分类头 ---
        # 计算卷积后的序列长度
        with torch.no_grad():
            dummy_input = torch.zeros(1, 1, seq_len)
            dummy_out = self.conv_block3(self.conv_block2(self.conv_block1(dummy_input)))
            self.flatten_dim = dummy_out.numel()
        
        self.classifier = nn.Sequential(
            nn.Linear(self.flatten_dim, 64),
            nn.ReLU(),
            nn.Dropout(dropout_rate),
            nn.Linear(64, num_classes)
        )
    
    def forward(self, x, return_attention=False):
        """
        前向传播
        x: 原始输入 (batch_size, seq_len, 1)
        return_attention: 是否返回物理掩码和中间层特征
        """
        batch_size, seq_len, _ = x.shape
        physics_mask = None
        
        # --- 1. 物理约束预处理 ---
        if self.use_physics_constraint:
            x, physics_mask = self.physics_layer(x)
        
        # --- 2. 维度转换 ---
        x = x.permute(0, 2, 1)  # (batch_size, 1, seq_len)
        
        # --- 3. CNN特征提取 ---
        feat1 = self.conv_block1(x)
        feat2 = self.conv_block2(feat1)
        feat3 = self.conv_block3(feat2)
        
        # --- 4. 分类 ---
        x_flat = feat3.view(batch_size, -1)
        logits = self.classifier(x_flat)
        
        if return_attention:
            return logits, physics_mask, feat3
        else:
            return logits


# 读取数据函数
def load_data(data_dir, seq_len=200):
    """加载数据并处理为适合CNN的格式"""
    X = []
    y = []
    class_labels = []
    
    # 遍历每个文件夹作为一个类别
    for class_idx, folder_name in enumerate(sorted(os.listdir(data_dir))):
        folder_path = os.path.join(data_dir, folder_name)
        if os.path.isdir(folder_path):
            class_labels.append(folder_name)
            # 遍历文件夹中的每个txt文件
            for file_name in os.listdir(folder_path):
                if file_name.endswith('.txt'):
                    file_path = os.path.join(folder_path, file_name)
                    try:
                        data = pd.read_csv(file_path, sep='\s+', header=None)
                        if data.shape[1] >= 2:
                            # 取第二列作为电导值（假设第一列是位移，第二列是电导）
                            conductance = data.iloc[:, 1].values
                            
                            # 归一化或截断到固定长度
                            if len(conductance) >= seq_len:
                                conductance = conductance[:seq_len]
                            else:
                                # 填充
                                conductance = np.pad(conductance, (0, seq_len - len(conductance)), mode='edge')
                            
                            # 转换为log尺度并归一化
                            conductance = np.log(conductance + 1e-10)  # 避免log(0)
                            conductance = (conductance - conductance.mean()) / (conductance.std() + 1e-10)
                            
                            X.append(conductance)
                            y.append(class_idx)
                    except Exception as e:
                        print(f"Error reading file {file_path}: {e}")
    
    X = np.array(X)
    y = np.array(y)
    
    # 调整形状为 (samples, seq_len, 1)
    X = X.reshape(X.shape[0], X.shape[1], 1)
    
    return X, y, class_labels


# 训练函数
def train_model(model, train_loader, test_loader, num_epochs=50, learning_rate=0.001, device='cpu'):
    """训练模型"""
    model = model.to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
    
    best_accuracy = 0.0
    
    for epoch in range(num_epochs):
        model.train()
        train_loss = 0.0
        
        for batch_x, batch_y in train_loader:
            batch_x, batch_y = batch_x.to(device), batch_y.to(device)
            
            optimizer.zero_grad()
            outputs = model(batch_x)
            loss = criterion(outputs, batch_y)
            loss.backward()
            optimizer.step()
            
            train_loss += loss.item()
        
        # 验证
        model.eval()
        correct = 0
        total = 0
        
        with torch.no_grad():
            for batch_x, batch_y in test_loader:
                batch_x, batch_y = batch_x.to(device), batch_y.to(device)
                outputs = model(batch_x)
                _, predicted = torch.max(outputs.data, 1)
                total += batch_y.size(0)
                correct += (predicted == batch_y).sum().item()
        
        accuracy = 100 * correct / total
        
        if (epoch + 1) % 10 == 0:
            print(f'Epoch [{epoch+1}/{num_epochs}], Loss: {train_loss/len(train_loader):.4f}, Accuracy: {accuracy:.2f}%')
        
        if accuracy > best_accuracy:
            best_accuracy = accuracy
    
    return model, best_accuracy


# 评估函数
def evaluate_model(model, test_loader, device='cpu'):
    """评估模型性能"""
    model.eval()
    all_preds = []
    all_labels = []
    
    with torch.no_grad():
        for batch_x, batch_y in test_loader:
            batch_x, batch_y = batch_x.to(device), batch_y.to(device)
            outputs = model(batch_x)
            _, predicted = torch.max(outputs.data, 1)
            all_preds.extend(predicted.cpu().numpy())
            all_labels.extend(batch_y.cpu().numpy())
    
    accuracy = accuracy_score(all_labels, all_preds)
    precision = precision_score(all_labels, all_preds, average='macro', zero_division=0)
    recall = recall_score(all_labels, all_preds, average='macro', zero_division=0)
    f1 = f1_score(all_labels, all_preds, average='macro', zero_division=0)
    cm = confusion_matrix(all_labels, all_preds)
    
    return {
        'accuracy': accuracy,
        'precision': precision,
        'recall': recall,
        'f1': f1,
        'confusion_matrix': cm
    }


# 主函数
def main():
    # 配置参数
    data_dir = "../data"  # 数据目录
    seq_len = 200         # 序列长度
    num_epochs = 50       # 训练轮数
    batch_size = 32       # 批次大小
    learning_rate = 0.001 # 学习率
    
    # 物理约束参数
    G_min = 1e-5          # 最小电导值
    G_max = 1e-1          # 最大电导值
    
    # 设备配置
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"Using device: {device}")
    
    # 加载数据
    print("Loading data...")
    X, y, class_labels = load_data(data_dir, seq_len)
    
    if len(X) == 0:
        print("No data found. Please check your data directory.")
        return
    
    print(f"Loaded {len(X)} samples from {len(class_labels)} classes.")
    print(f"Class labels: {class_labels}")
    
    # 划分训练集和测试集
    split_idx = int(len(X) * 4 / 5)
    X_train, X_test = X[:split_idx], X[split_idx:]
    y_train, y_test = y[:split_idx], y[split_idx:]
    
    print(f"Training set size: {len(X_train)}")
    print(f"Test set size: {len(X_test)}")
    
    # 转换为PyTorch张量
    X_train_tensor = torch.FloatTensor(X_train)
    y_train_tensor = torch.LongTensor(y_train)
    X_test_tensor = torch.FloatTensor(X_test)
    y_test_tensor = torch.LongTensor(y_test)
    
    # 创建数据加载器
    train_dataset = TensorDataset(X_train_tensor, y_train_tensor)
    test_dataset = TensorDataset(X_test_tensor, y_test_tensor)
    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
    test_loader = DataLoader(test_dataset, batch_size=batch_size, shuffle=False)
    
    # 创建模型
    num_classes = len(class_labels)
    model = PhysicsConstrainedCNN(
        seq_len=seq_len,
        num_classes=num_classes,
        use_physics_constraint=True,
        G_min=G_min,
        G_max=G_max
    )
    
    print("\nModel architecture:")
    print(model)
    
    # 统计模型参数量
    total_params = sum(p.numel() for p in model.parameters())
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"\nTotal parameters: {total_params:,}")
    print(f"Trainable parameters: {trainable_params:,}")
    
    # 训练模型
    print("\nTraining model...")
    model, best_accuracy = train_model(model, train_loader, test_loader, num_epochs, learning_rate, device)
    
    # 评估模型
    print("\nEvaluating model...")
    results = evaluate_model(model, test_loader, device)
    
    print(f"\nTest Results:")
    print(f"Accuracy: {results['accuracy']:.4f}")
    print(f"Precision: {results['precision']:.4f}")
    print(f"Recall: {results['recall']:.4f}")
    print(f"F1 Score: {results['f1']:.4f}")
    print(f"\nConfusion Matrix:")
    print(results['confusion_matrix'])
    
    # 保存模型
    torch.save(model.state_dict(), "physics_constrained_cnn.pth")
    print("\nModel saved as physics_constrained_cnn.pth")


if __name__ == "__main__":
    main()
