import sys
import importlib


def check_environment():
    print("="*60)
    print("环境检查")
    print("="*60)
    
    print(f"\nPython版本: {sys.version}")
    
    required_packages = [
        'numpy',
        'pandas', 
        'sklearn',
        'tqdm',
        'yaml'
    ]
    
    print("\n检查依赖包:")
    all_ok = True
    for package in required_packages:
        try:
            if package == 'sklearn':
                module = importlib.import_module('sklearn')
            elif package == 'yaml':
                module = importlib.import_module('yaml')
            else:
                module = importlib.import_module(package)
            print(f"  [OK] {package}: {module.__version__ if hasattr(module, '__version__') else '已安装'}")
        except ImportError:
            print(f"  [X] {package}: 未安装")
            all_ok = False
    
    print("\n检查PyTorch:")
    try:
        import torch
        print(f"  [OK] PyTorch: {torch.__version__}")
        
        try:
            x = torch.randn(2, 3)
            print(f"  [OK] CPU: 可用")
        except Exception as e:
            print(f"  [X] CPU: 不可用 - {e}")
            all_ok = False
        
    except ImportError:
        print(f"  [X] PyTorch: 未安装")
        all_ok = False
    
    print("\n" + "="*60)
    if all_ok:
        print("环境检查完成！所有必需依赖已安装。")
    else:
        print("环境检查完成！部分依赖缺失，请安装后重试。")
    print("="*60)
    
    return all_ok


if __name__ == "__main__":
    check_environment()
