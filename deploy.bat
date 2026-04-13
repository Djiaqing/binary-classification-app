@echo off

REM 部署到GitHub Pages脚本
echo 开始部署到GitHub Pages...

REM 设置Git路径
set GIT_EXE="C:\Program Files\Git\bin\git.exe"

REM 检查Git
if not exist %GIT_EXE% (
    echo 错误: Git未安装
    echo 请先安装Git: https://git-scm.com/download/win
    pause
    exit /b 1
)

REM 进入项目目录
cd /d "%~dp0"

REM 检查GitHub仓库
if not exist ".git" (
    echo 初始化Git仓库...
    %GIT_EXE% init
    %GIT_EXE% config user.name "Your Name"
    %GIT_EXE% config user.email "your-email@example.com"
)

REM 添加文件
echo 添加文件...
%GIT_EXE% add .

REM 提交
echo 提交更改...
%GIT_EXE% commit -m "Deploy to GitHub Pages"

echo.
echo 请在GitHub上创建一个新仓库:
echo 1. 访问 https://github.com/new
echo 2. 仓库名: binary-classification-app
echo 3. 选择公开仓库
echo 4. 点击 Create repository
echo.
echo 然后在命令提示符中运行以下命令:
echo %GIT_EXE% remote add origin https://github.com/your-username/binary-classification-app.git
echo %GIT_EXE% branch -M main
echo %GIT_EXE% push -u origin main
echo.
echo 最后在GitHub仓库设置中启用Pages
echo 1. 进入 Settings -> Pages
echo 2. Source 选择 main 分支
echo 3. 点击 Save
echo.
echo 部署完成后访问: https://your-username.github.io/binary-classification-app/
echo.
pause
