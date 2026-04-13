import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
import pandas as pd
import os
import argparse
import yaml
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, confusion_matrix, precision_score, recall_score, f1_score
from torch.utils.data import DataLoader, TensorDataset
from tqdm import tqdm
import warnings
warnings.filterwarnings('ignore')


class PhysicsConstrainedLayer(nn.Module):
    def __init__(self, G_min=1e-5, G_max=1e-1, alpha=20, 
                 delta_G_thresh=0.05, beta=10, gamma=0.1):
        super().__init__()
        self.G_min = G_min
        self.G_max = G_max
        self.alpha = alpha
        self.delta_G_thresh = delta_G_thresh
        self.beta = beta
        self.gamma = gamma
        
    def forward(self, x):
        batch_size, seq_len, _ = x.shape
        
        G_linear = torch.exp(x)
        
        mask_range = torch.sigmoid(self.alpha * (G_linear - self.G_min)) * \
                     torch.sigmoid(self.alpha * (self.G_max - G_linear))
        
        if seq_len > 1:
            delta_G = torch.abs(G_linear[:, 1:, :] - G_linear[:, :-1, :])
            delta_G = F.pad(delta_G, (0, 0, 0, 1), mode='replicate')
            mask_smooth = torch.sigmoid(self.beta * (self.delta_G_thresh - delta_G))
        else:
            mask_smooth = torch.ones_like(G_linear)
        
        physics_mask = mask_range * mask_smooth
        x_processed = x * physics_mask + x * (1 - physics_mask) * self.gamma
        
        return x_processed, physics_mask


class PhysicsConstrainedCNN(nn.Module):
    def __init__(self, 
                 seq_len=200,
                 num_classes=2,
                 use_physics_constraint=True,
                 G_min=1e-5, G_max=1e-1, alpha=20,
                 delta_G_thresh=0.05, beta=10, gamma=0.1,
                 conv_channels=[16, 32, 64],
                 kernel_size=3,
                 dropout_rate=0.3):
        super().__init__()
        self.use_physics_constraint = use_physics_constraint
        self.seq_len = seq_len
        self.num_classes = num_classes
        
        if self.use_physics_constraint:
            self.physics_layer = PhysicsConstrainedLayer(
                G_min, G_max, alpha, delta_G_thresh, beta, gamma
            )
        
        self.conv_block1 = nn.Sequential(
            nn.Conv1d(in_channels=1, out_channels=conv_channels[0],
                      kernel_size=kernel_size, padding=kernel_size//2),
            nn.BatchNorm1d(conv_channels[0]),
            nn.ReLU(),
            nn.MaxPool1d(kernel_size=2, stride=2)
        )
        
        self.conv_block2 = nn.Sequential(
            nn.Conv1d(in_channels=conv_channels[0], out_channels=conv_channels[1],
                      kernel_size=kernel_size, padding=kernel_size//2),
            nn.BatchNorm1d(conv_channels[1]),
            nn.ReLU(),
            nn.MaxPool1d(kernel_size=2, stride=2)
        )
        
        self.conv_block3 = nn.Sequential(
            nn.Conv1d(in_channels=conv_channels[1], out_channels=conv_channels[2],
                      kernel_size=kernel_size, padding=kernel_size//2),
            nn.BatchNorm1d(conv_channels[2]),
            nn.ReLU(),
            nn.MaxPool1d(kernel_size=2, stride=2)
        )
        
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
        batch_size, seq_len, _ = x.shape
        physics_mask = None
        
        if self.use_physics_constraint:
            x, physics_mask = self.physics_layer(x)
        
        x = x.permute(0, 2, 1)
        
        feat1 = self.conv_block1(x)
        feat2 = self.conv_block2(feat1)
        feat3 = self.conv_block3(feat2)
        
        x_flat = feat3.view(batch_size, -1)
        logits = self.classifier(x_flat)
        
        if return_attention:
            return logits, physics_mask, feat3
        else:
            return logits


def load_data(data_dir, seq_len=200):
    X = []
    y = []
    class_labels = []
    
    if not os.path.exists(data_dir):
        raise FileNotFoundError(f"数据目录不存在: {data_dir}")
    
    for class_idx, folder_name in enumerate(sorted(os.listdir(data_dir))):
        folder_path = os.path.join(data_dir, folder_name)
        if os.path.isdir(folder_path):
            class_labels.append(folder_name)
            for file_name in os.listdir(folder_path):
                if file_name.endswith('.txt'):
                    file_path = os.path.join(folder_path, file_name)
                    try:
                        data = pd.read_csv(file_path, sep=r'\s+', header=None)
                        if data.shape[1] >= 2:
                            conductance = data.iloc[:, 1].values
                            
                            if len(conductance) >= seq_len:
                                conductance = conductance[:seq_len]
                            else:
                                conductance = np.pad(conductance, (0, seq_len - len(conductance)), mode='edge')
                            
                            conductance = np.log(conductance + 1e-10)
                            conductance = (conductance - conductance.mean()) / (conductance.std() + 1e-10)
                            
                            X.append(conductance)
                            y.append(class_idx)
                    except Exception as e:
                        print(f"警告: 无法读取文件 {file_path}: {e}")
    
    if len(X) == 0:
        raise ValueError("未找到有效的数据文件！请检查数据目录结构。")
    
    X = np.array(X)
    y = np.array(y)
    X = X.reshape(X.shape[0], X.shape[1], 1)
    
    return X, y, class_labels


def train_model(model, train_loader, test_loader, num_epochs=50, learning_rate=0.001, device='cpu'):
    model = model.to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
    
    best_accuracy = 0.0
    best_model_state = None
    
    print(f"\n{'='*60}")
    print("开始训练...")
    print(f"{'='*60}")
    
    for epoch in range(num_epochs):
        model.train()
        train_loss = 0.0
        
        pbar = tqdm(train_loader, desc=f'Epoch {epoch+1}/{num_epochs}', leave=False)
        for batch_x, batch_y in pbar:
            batch_x, batch_y = batch_x.to(device), batch_y.to(device)
            
            optimizer.zero_grad()
            outputs = model(batch_x)
            loss = criterion(outputs, batch_y)
            loss.backward()
            optimizer.step()
            
            train_loss += loss.item()
            pbar.set_postfix({'Loss': f'{loss.item():.4f}'})
        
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
        
        if (epoch + 1) % 5 == 0 or epoch == 0:
            print(f'Epoch [{epoch+1}/{num_epochs}], Loss: {train_loss/len(train_loader):.4f}, Accuracy: {accuracy:.2f}%')
        
        if accuracy > best_accuracy:
            best_accuracy = accuracy
            best_model_state = model.state_dict().copy()
    
    if best_model_state is not None:
        model.load_state_dict(best_model_state)
    
    print(f"\n{'='*60}")
    print(f"训练完成！最佳准确率: {best_accuracy:.2f}%")
    print(f"{'='*60}")
    
    return model, best_accuracy


def evaluate_model(model, test_loader, class_labels, device='cpu'):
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


def predict_single_file(model, file_path, seq_len=200, class_labels=None, device='cpu'):
    try:
        data = pd.read_csv(file_path, sep=r'\s+', header=None)
        if data.shape[1] < 2:
            raise ValueError("文件数据格式不正确，至少需要两列数据")
        
        conductance = data.iloc[:, 1].values
        
        if len(conductance) >= seq_len:
            conductance = conductance[:seq_len]
        else:
            conductance = np.pad(conductance, (0, seq_len - len(conductance)), mode='edge')
        
        conductance = np.log(conductance + 1e-10)
        conductance = (conductance - conductance.mean()) / (conductance.std() + 1e-10)
        
        X = torch.FloatTensor(conductance).reshape(1, seq_len, 1).to(device)
        
        model.eval()
        with torch.no_grad():
            outputs = model(X)
            probabilities = F.softmax(outputs, dim=1)
            _, predicted = torch.max(outputs.data, 1)
        
        pred_class = predicted.item()
        confidence = probabilities[0][pred_class].item()
        
        if class_labels and pred_class < len(class_labels):
            class_name = class_labels[pred_class]
        else:
            class_name = f"Class {pred_class}"
        
        return {
            'file': os.path.basename(file_path),
            'predicted_class': pred_class,
            'class_name': class_name,
            'confidence': confidence,
            'probabilities': probabilities[0].cpu().numpy()
        }
    
    except Exception as e:
        print(f"预测文件 {file_path} 时出错: {e}")
        return None


def save_model(model, config, save_path):
    os.makedirs(os.path.dirname(save_path) if os.path.dirname(save_path) else '.', exist_ok=True)
    torch.save({
        'model_state_dict': model.state_dict(),
        'config': config,
        'seq_len': model.seq_len,
        'num_classes': model.num_classes,
        'use_physics_constraint': model.use_physics_constraint
    }, save_path)
    print(f"模型已保存到: {save_path}")


def load_model(load_path, device='cpu'):
    checkpoint = torch.load(load_path, map_location=device)
    config = checkpoint.get('config', {})
    
    model = PhysicsConstrainedCNN(
        seq_len=checkpoint.get('seq_len', 200),
        num_classes=checkpoint.get('num_classes', 2),
        use_physics_constraint=checkpoint.get('use_physics_constraint', True),
        **config
    )
    
    model.load_state_dict(checkpoint['model_state_dict'])
    model = model.to(device)
    model.eval()
    
    return model, config


def load_config(config_path):
    if os.path.exists(config_path):
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    return {}


def main():
    parser = argparse.ArgumentParser(
        description='物理约束CNN分类应用',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  训练模型: python app.py train --data_dir ../data --model_path my_model.pth
  预测单文件: python app.py predict --model_path my_model.pth --file test.txt
  批量预测: python app.py predict --model_path my_model.pth --dir test_dir
  使用配置文件: python app.py train --config config.yaml
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    train_parser = subparsers.add_parser('train', help='训练模型')
    train_parser.add_argument('--data_dir', type=str, default='../data', help='数据目录路径')
    train_parser.add_argument('--model_path', type=str, default='./Model/physics_constrained_cnn.pth', help='模型保存路径')
    train_parser.add_argument('--config', type=str, help='配置文件路径')
    train_parser.add_argument('--seq_len', type=int, default=200, help='序列长度')
    train_parser.add_argument('--num_epochs', type=int, default=50, help='训练轮数')
    train_parser.add_argument('--batch_size', type=int, default=32, help='批次大小')
    train_parser.add_argument('--learning_rate', type=float, default=0.001, help='学习率')
    train_parser.add_argument('--use_physics', action='store_true', default=True, help='使用物理约束')
    train_parser.add_argument('--no_physics', action='store_false', dest='use_physics', help='不使用物理约束')
    
    predict_parser = subparsers.add_parser('predict', help='使用模型进行预测')
    predict_parser.add_argument('--model_path', type=str, required=True, help='模型文件路径')
    predict_parser.add_argument('--file', type=str, help='单个文件路径')
    predict_parser.add_argument('--dir', type=str, help='包含多个文件的目录路径')
    predict_parser.add_argument('--output', type=str, help='预测结果输出文件')
    
    info_parser = subparsers.add_parser('info', help='查看模型信息')
    info_parser.add_argument('--model_path', type=str, required=True, help='模型文件路径')
    
    args = parser.parse_args()
    
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"使用设备: {device}")
    
    if args.command == 'train':
        config = load_config(args.config) if args.config else {}
        
        data_dir = config.get('data_dir', args.data_dir)
        model_path = config.get('model_path', args.model_path)
        seq_len = config.get('seq_len', args.seq_len)
        num_epochs = config.get('num_epochs', args.num_epochs)
        batch_size = config.get('batch_size', args.batch_size)
        learning_rate = config.get('learning_rate', args.learning_rate)
        use_physics = config.get('use_physics', args.use_physics)
        
        try:
            print(f"\n加载数据从: {data_dir}")
            X, y, class_labels = load_data(data_dir, seq_len)
            
            print(f"加载了 {len(X)} 个样本，共 {len(class_labels)} 个类别")
            print(f"类别标签: {class_labels}")
            
            X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
            
            print(f"训练集大小: {len(X_train)}")
            print(f"测试集大小: {len(X_test)}")
            
            X_train_tensor = torch.FloatTensor(X_train)
            y_train_tensor = torch.LongTensor(y_train)
            X_test_tensor = torch.FloatTensor(X_test)
            y_test_tensor = torch.LongTensor(y_test)
            
            train_dataset = TensorDataset(X_train_tensor, y_train_tensor)
            test_dataset = TensorDataset(X_test_tensor, y_test_tensor)
            train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
            test_loader = DataLoader(test_dataset, batch_size=batch_size, shuffle=False)
            
            model_config = config.get('model', {})
            model = PhysicsConstrainedCNN(
                seq_len=seq_len,
                num_classes=len(class_labels),
                use_physics_constraint=use_physics,
                **model_config
            )
            
            print("\n模型架构:")
            print(model)
            
            total_params = sum(p.numel() for p in model.parameters())
            trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
            print(f"\n总参数数量: {total_params:,}")
            print(f"可训练参数数量: {trainable_params:,}")
            
            model, best_accuracy = train_model(model, train_loader, test_loader, num_epochs, learning_rate, device)
            
            print("\n评估模型...")
            results = evaluate_model(model, test_loader, class_labels, device)
            
            print(f"\n{'='*60}")
            print("测试结果:")
            print(f"{'='*60}")
            print(f"准确率: {results['accuracy']:.4f}")
            print(f"精确率: {results['precision']:.4f}")
            print(f"召回率: {results['recall']:.4f}")
            print(f"F1分数: {results['f1']:.4f}")
            print(f"\n混淆矩阵:")
            print(results['confusion_matrix'])
            print(f"\n类别对应: {class_labels}")
            
            save_config = {
                'data_dir': data_dir,
                'seq_len': seq_len,
                'num_epochs': num_epochs,
                'batch_size': batch_size,
                'learning_rate': learning_rate,
                'use_physics': use_physics,
                'class_labels': class_labels,
                'model': model_config
            }
            
            save_model(model, save_config, model_path)
            
        except Exception as e:
            print(f"\n错误: {e}")
            print("\n提示: 请确保数据目录结构正确，每个类别有一个子文件夹，且文件夹内有.txt文件。")
    
    elif args.command == 'predict':
        try:
            print(f"加载模型从: {args.model_path}")
            model, config = load_model(args.model_path, device)
            
            class_labels = config.get('class_labels', None)
            seq_len = config.get('seq_len', 200)
            
            results = []
            
            if args.file:
                if os.path.exists(args.file):
                    print(f"\n预测文件: {args.file}")
                    result = predict_single_file(model, args.file, seq_len, class_labels, device)
                    if result:
                        results.append(result)
                else:
                    print(f"文件不存在: {args.file}")
            
            elif args.dir:
                if os.path.exists(args.dir):
                    print(f"\n批量预测目录: {args.dir}")
                    txt_files = [f for f in os.listdir(args.dir) if f.endswith('.txt')]
                    print(f"找到 {len(txt_files)} 个txt文件")
                    
                    for txt_file in tqdm(txt_files, desc="预测进度"):
                        file_path = os.path.join(args.dir, txt_file)
                        result = predict_single_file(model, file_path, seq_len, class_labels, device)
                        if result:
                            results.append(result)
                else:
                    print(f"目录不存在: {args.dir}")
            
            else:
                print("请指定 --file 或 --dir 参数")
                return
            
            if results:
                print(f"\n{'='*60}")
                print("预测结果:")
                print(f"{'='*60}")
                
                for result in results:
                    print(f"\n文件: {result['file']}")
                    print(f"预测类别: {result['class_name']} (ID: {result['predicted_class']})")
                    print(f"置信度: {result['confidence']:.2%}")
                
                if args.output:
                    df = pd.DataFrame(results)
                    df.to_csv(args.output, index=False, encoding='utf-8-sig')
                    print(f"\n结果已保存到: {args.output}")
            
        except Exception as e:
            print(f"\n错误: {e}")
    
    elif args.command == 'info':
        try:
            print(f"加载模型信息从: {args.model_path}")
            model, config = load_model(args.model_path, device)
            
            print(f"\n{'='*60}")
            print("模型信息:")
            print(f"{'='*60}")
            print(f"序列长度: {config.get('seq_len', '未知')}")
            print(f"类别数量: {model.num_classes}")
            print(f"类别标签: {config.get('class_labels', '未知')}")
            print(f"使用物理约束: {config.get('use_physics', '未知')}")
            print(f"训练轮数: {config.get('num_epochs', '未知')}")
            print(f"批次大小: {config.get('batch_size', '未知')}")
            print(f"学习率: {config.get('learning_rate', '未知')}")
            
            total_params = sum(p.numel() for p in model.parameters())
            trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
            print(f"\n总参数数量: {total_params:,}")
            print(f"可训练参数数量: {trainable_params:,}")
            
            print(f"\n模型架构:")
            print(model)
            
        except Exception as e:
            print(f"\n错误: {e}")
    
    else:
        parser.print_help()


if __name__ == "__main__":
    main()

