# 免费部署指南

## 推荐方案对比

| 平台 | 免费额度 | 速度 | 难度 | 推荐指数 |
|-------|---------|------|--------|----------|
| Vercel | 100GB/月 | ⚡⚡⚡ | ⭐ | ⭐⭐⭐⭐⭐⭐⭐ |
| Netlify | 100GB/月 | ⚡⚡⚡ | ⭐⭐ | ⭐⭐⭐⭐⭐ |
| GitHub Pages | 1GB/月 | ⚡⚡ | ⭐⭐ | ⭐⭐⭐⭐ |
| Cloudflare Pages | Unlimited | ⚡⚡⚡ | ⭐ | ⭐⭐⭐⭐⭐ |

---

## 🚀 方案1：Vercel 部署（最推荐）

### 优点
- ✅ 全球CDN加速，访问速度极快
- ✅ 自动HTTPS
- ✅ 支持自定义域名
- ✅ 每次提交自动部署
- ✅ 预览URL
- ✅ 100GB免费带宽/月

### 部署步骤

#### 方法A：通过 Vercel 网站部署（最简单）

1. **访问 Vercel**
   - 打开 https://vercel.com
   - 使用 GitHub 账号登录

2. **导入项目**
   - 点击 "New Project"
   - 选择 "Continue with GitHub"
   - 选择您的仓库

3. **配置项目**
   - Framework Preset: "Other"
   - Root Directory: `./`（或留空）
   - Build Command: 留空
   - Output Directory: `./`（或留空）
   - 点击 "Deploy"

4. **等待部署完成**
   - 通常 1-2 分钟
   - 部署完成后会显示访问URL

#### 方法B：通过 Vercel CLI 部署

```bash
# 1. 安装 Node.js（如果还没有）
# 访问 https://nodejs.org/ 下载安装

# 2. 安装 Vercel CLI
npm install -g vercel

# 3. 登录 Vercel
vercel login

# 4. 部署项目
cd E:\cnCODE\binary_classification_app
vercel

# 5. 按照提示操作
# - ? Set up and deploy? Yes
# - ? Which scope? 选择您的账号
# - ? Link to existing project? No
# - ? What's your project's name? 输入项目名称
# - ? In which directory is your code located? ./
# - ? Want to override the settings? No
```

### 自定义域名（可选）

1. 在 Vercel 项目设置中
2. 点击 "Domains"
3. 添加您的域名
4. 按照提示配置DNS

---

## 🌐 方案2：Netlify 部署

### 优点
- ✅ 免费额度充足
- ✅ 表单功能支持
- ✅ 自动部署
- ✅ CDN加速

### 部署步骤

#### 方法A：通过 Netlify 网站部署

1. **访问 Netlify**
   - 打开 https://app.netlify.com
   - 注册/登录账号

2. **拖拽部署**
   - 将项目文件夹拖拽到 Netlify 界面
   - 等待部署完成

#### 方法B：通过 Netlify CLI 部署

```bash
# 1. 安装 Netlify CLI
npm install -g netlify-cli

# 2. 登录
netlify login

# 3. 部署
cd E:\cnCODE\binary_classification_app
netlify deploy --prod
```

---

## 📦 方案3：GitHub Pages 部署

### 优点
- ✅ 完全免费
- ✅ 与GitHub集成
- ✅ 自动HTTPS

### 部署步骤

1. **创建 GitHub 仓库**
   - 访问 https://github.com/new
   - 创建新仓库 `binary-classification-app`

2. **推送代码**
   ```bash
   cd E:\cnCODE\binary_classification_app
   git init
   git add .
   git commit -m "Initial commit"
   git branch -M main
   git remote add origin https://github.com/您的用户名/binary-classification-app.git
   git push -u origin main
   ```

3. **启用 GitHub Pages**
   - 进入仓库 Settings
   - 找到 "Pages" 设置
   - Source 选择 "Deploy from a branch"
   - Branch 选择 "main"
   - 点击 Save

4. **访问网站**
   - 等待 1-2 分钟
   - 访问 `https://您的用户名.github.io/binary-classification-app`

---

## ☁️ 方案4：Cloudflare Pages 部署

### 优点
- ✅ 无限带宽
- ✅ 全球CDN
- ✅ 完全免费

### 部署步骤

1. **访问 Cloudflare Pages**
   - 打开 https://pages.cloudflare.com
   - 登录 Cloudflare 账号

2. **创建项目**
   - 点击 "Create a project"
   - 连接 GitHub 账号

3. **选择仓库**
   - 选择您的仓库
   - 配置构建设置（静态网站无需配置）

4. **部署完成**
   - 自动部署
   - 获得 `*.pages.dev` 域名

---

## 📝 部署前检查清单

- [ ] 项目文件完整（index.html、images/等）
- [ ] 移除不必要的文件（venv/、__pycache__/等）
- [ ] 图片路径正确
- [ ] 测试本地运行正常
- [ ] README.md 文件完整

---

## 🔧 常见问题

### Q: 部署后页面空白？
A: 检查控制台错误（F12），通常是资源路径问题

### Q: 图片无法显示？
A: 确保图片在 `images/` 文件夹中，路径为 `images/1.png`

### Q: 如何更新网站？
A: 推送新代码到 GitHub，Vercel/Netlify 会自动重新部署

### Q: 可以使用自己的域名吗？
A: 可以！在平台设置中添加自定义域名并配置DNS

### Q: 免费额度用完了怎么办？
A: 这些平台的免费额度对个人项目完全够用，不够可以升级或换平台

---

## 📊 性能优化建议

1. **图片优化**
   - 压缩图片大小
   - 使用 WebP 格式

2. **CDN加速**
   - 所有平台都提供免费CDN

3. **代码压缩**
   - 启用 Gzip 压缩
   - 移除未使用的代码

---

## 🎯 推荐选择

**个人项目/学习项目**：Vercel（最简单）
**团队项目**：Netlify（功能全面）
**开源项目**：GitHub Pages（与代码集成）
**高性能需求**：Cloudflare Pages（无限带宽）

---

## 📞 需要帮助？

如果遇到问题：
1. 查看平台文档
2. 搜索错误信息
3. 查看项目 Issues

祝部署顺利！🎉
