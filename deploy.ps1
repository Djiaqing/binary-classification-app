# 部署到GitHub Pages脚本

# 设置Git路径
$gitExe = "C:\Program Files\Git\bin\git.exe"

# 检查Git
if (-not (Test-Path $gitExe)) {
    Write-Host "错误: Git未安装" -ForegroundColor Red
    Write-Host "请先安装Git: https://git-scm.com/download/win" -ForegroundColor Yellow
    return
}

# 进入项目目录
Set-Location "$PSScriptRoot"

# 检查GitHub仓库
if (-not (Test-Path ".git")) {
    Write-Host "初始化Git仓库..." -ForegroundColor Green
    & $gitExe init
    & $gitExe config user.name "Your Name"
    & $gitExe config user.email "your-email@example.com"
}

# 添加文件
Write-Host "添加文件..." -ForegroundColor Green
& $gitExe add .

# 提交
Write-Host "提交更改..." -ForegroundColor Green
& $gitExe commit -m "Deploy to GitHub Pages"

Write-Host "`n请在GitHub上创建一个新仓库:"
Write-Host "1. 访问 https://github.com/new"
Write-Host "2. 仓库名: binary-classification-app"
Write-Host "3. 选择公开仓库"
Write-Host "4. 点击 Create repository"

Write-Host "`n然后运行以下命令:"
Write-Host "$gitExe remote add origin https://github.com/your-username/binary-classification-app.git"
Write-Host "$gitExe branch -M main"
Write-Host "$gitExe push -u origin main"

Write-Host "`n最后在GitHub仓库设置中启用Pages"
Write-Host "1. 进入 Settings -> Pages"
Write-Host "2. Source 选择 main 分支"
Write-Host "3. 点击 Save"

Write-Host "`n部署完成后访问: https://your-username.github.io/binary-classification-app/"
Write-Host "`n按Enter键继续..."
Read-Host
