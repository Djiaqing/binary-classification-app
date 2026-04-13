#!/bin/bash

# 部署到GitHub Pages脚本
echo "开始部署到GitHub Pages..."

# 检查Git
if ! command -v git &> /dev/null; then
    echo "错误: Git未安装"
    echo "请先安装Git: https://git-scm.com/download/win"
    exit 1
fi

# 检查GitHub仓库
if [ ! -d ".git" ]; then
    echo "初始化Git仓库..."
    git init
    git config user.name "Your Name"
    git config user.email "your-email@example.com"
fi

# 添加文件
echo "添加文件..."
git add .

# 提交
echo "提交更改..."
git commit -m "Deploy to GitHub Pages"

# 提示创建GitHub仓库
echo "\n请在GitHub上创建一个新仓库:"
echo "1. 访问 https://github.com/new"
echo "2. 仓库名: binary-classification-app"
echo "3. 选择公开仓库"
echo "4. 点击 Create repository"
echo "\n然后运行以下命令:"
echo "git remote add origin https://github.com/your-username/binary-classification-app.git"
echo "git branch -M main"
echo "git push -u origin main"
echo "\n最后在GitHub仓库设置中启用Pages"
echo "1. 进入 Settings -> Pages"
echo "2. Source 选择 main 分支"
echo "3. 点击 Save"
echo "\n部署完成后访问: https://your-username.github.io/binary-classification-app/"
