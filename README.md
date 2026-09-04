# 知史 · Know History

历史信息图与时间线可视化网站。技术栈：Flask + Python + MySQL + ECharts

## 当前阶段

第一部分：静态信息图的上传与展示 ✅

## 功能特性

### 前台展示
- 概览页：瀑布流艺术网格布局，展示缩略图、标题、摘要
- 详情页：高保真压缩图展示，点击弹框看有水印的原图
- 富文本正文内容展示
- 分享功能：微信、朋友圈、微博、复制链接
- 中英文备注「您可以分享，但请标注来源」
- 上下篇导航
- 页脚联系邮箱：me@know-history.com
- 完整的手机端响应式适配

### 后台管理
- 管理员登录
- 信息图上传（支持拖拽）
- 自动添加不可逆斜向平铺水印
- 自动生成缩略图
- 富文本编辑器（标题、列表、引用、链接等）
- 内容编辑、删除、发布/草稿状态切换
- 浏览量统计

## 项目结构

```
history-events/
├── app.py                 # Flask 应用入口
├── config.py              # 配置文件
├── requirements.txt       # Python 依赖
├── .env                   # 环境变量
├── models/
│   ├── __init__.py
│   └── infographic.py     # 数据模型
├── routes/
│   ├── __init__.py
│   ├── main.py            # 前台路由
│   └── admin.py           # 后台管理路由
├── utils/
│   ├── __init__.py
│   └── image_utils.py     # 图片处理（水印、缩略图）
├── templates/
│   ├── base.html
│   ├── index.html         # 概览页
│   ├── detail.html        # 详情页
│   └── admin/
│       ├── base_admin.html
│       ├── login.html
│       ├── dashboard.html
│       └── upload.html
├── static/
│   ├── css/style.css
│   └── uploads/           # 上传的图片（运行时生成）
│       ├── original/      # 原图
│       ├── watermarked/   # 带水印图
│       └── thumbnails/    # 缩略图
└── sql/
    └── init.sql           # 数据库初始化脚本
```

## 快速开始

### 1. 环境要求

- Python 3.9+
- MySQL 5.7+ 或 8.0+
- Pillow 依赖系统字体

### 2. 安装依赖

```bash
cd history-events
pip install -r requirements.txt --break-system-packages
```

### 3. 创建数据库

```bash
# 方式一：使用 SQL 脚本
mysql -u root -p < sql/init.sql

# 方式二：手动创建
mysql -u root -p -e "CREATE DATABASE history_events DEFAULT CHARSET utf8mb4;"
```

### 4. 配置环境变量

编辑 `.env` 文件，填入你的数据库连接信息和管理员账号密码：

```
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=你的密码
DB_NAME=history_events

ADMIN_USERNAME=admin
ADMIN_PASSWORD=你的管理员密码
SECRET_KEY=改成随机字符串
```

### 5. 启动服务

```bash
python app.py
```

访问：
- 前台：http://localhost:5000
- 后台：http://localhost:5000/admin/login

## 水印说明

上传的图片会自动添加不可逆的半透明斜向平铺水印：
- 水印文字：`index.know-history.art by @littlebirdcat`
- 水印以 30° 角平铺覆盖整张图片，无法被简单裁剪去除
- 水印为白色半透明 + 黑色阴影，保证在不同底色上都可见
- 水印直接合成到图片像素中，是不可逆的

## 部署建议

### 生产环境

```bash
# 安装 Gunicorn
pip install gunicorn

# 启动
gunicorn -w 4 -b 0.0.0.0:5000 app:create_app()
```

配合 Nginx 反向代理，静态文件由 Nginx 直接提供。

## 后续计划

第二部分：动态时间线展示
- 事件库数据管理
- 前端筛选器
- ECharts 时间线可视化
