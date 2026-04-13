import sys
try:
    import torch
    print(f"PyTorch版本: {torch.__version__}")
    
    x = torch.randn(2, 3)
    print(f"CPU测试成功: {x.shape}")
    
    print("\nPyTorch CPU版本安装成功！")
except Exception as e:
    print(f"错误: {e}")
    sys.exit(1)
