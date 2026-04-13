# 部署到GitHub Pages脚本

# 检查Git
Write-Host "检查Git..."

# 初始化Git仓库
Write-Host "初始化Git仓库..."
& "C:\Program Files\Git\bin\git.exe" init
& "C:\Program Files\Git\bin\git.exe" config user.name "User"
& "C:\Program Files\Git\bin\git.exe" config user.email "user@example.com"

# 添加文件
Write-Host "添加文件..."
& "C:\Program Files\Git\bin\git.exe" add .

# 提交
Write-Host "提交更改..."
& "C:\Program Files\Git\bin\git.exe" commit -m "Deploy"

Write-Host "\n部署准备完成！"
Write-Host "\n下一步："
Write-Host "1. 在GitHub创建仓库: binary-classification-app"
Write-Host "2. 运行: git remote add origin https://github.com/your-username/binary-classification-app.git"
Write-Host "3. 运行: git push -u origin main"
Write-Host "4. 在GitHub设置中启用Pages"
