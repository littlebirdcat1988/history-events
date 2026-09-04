# 知史 · Know History

历史信息图与时间线可视化网站。技术栈：Flask + Python + MySQL + ECharts

## 项目模块

### 第一部分：静态信息图上传展示 ✅
- 信息图上传、水印、缩略图
- 瀑布流概览页 + 详情页
- 后台管理系统

### 第二部分：事件抽取工具 ✅
- 从文本文件中抽取历史事件
- 写入 MongoDB 存储
- 阿里千问 API 驱动

### 第三部分：动态时间线展示（规划中）
- 事件库数据管理
- 前端筛选器
- ECharts 时间线可视化

---

## 一、静态信息图展示网站

### 功能特性

#### 前台展示
- 概览页：瀑布流艺术网格布局，展示缩略图、标题、摘要
- 详情页：高保真压缩图展示，点击弹框看有水印的原图
- 富文本正文内容展示
- 分享功能：微信、朋友圈、微博、复制链接
- 中英文备注「您可以分享，但请标注来源」
- 上下篇导航
- 页脚联系邮箱：me@know-history.com
- 完整的手机端响应式适配

#### 后台管理
- 管理员登录
- 信息图上传（支持拖拽，最多 5 张）
- 自动添加不可逆斜向平铺水印
- 自动生成缩略图
- 富文本编辑器（标题、列表、引用、链接等）
- 内容编辑、删除、发布/草稿状态切换
- 浏览量统计
- AJAX 上传进度条

### 项目结构

```
history-events/
├── app.py                 # Flask 应用入口
├── config.py              # 配置文件
├── requirements.txt       # Python 依赖
├── .env                   # 环境变量
├── extract_events.py      # 事件抽取脚本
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
├── scripts/
│   └── seed_data.py       # 示例数据脚本
└── sql/
    └── init.sql           # 数据库初始化脚本
```

### 快速开始

#### 1. 环境要求

- Python 3.9+
- MySQL 5.7+ 或 8.0+
- Pillow 依赖系统字体

#### 2. 安装依赖

```bash
cd history-events
pip install -r requirements.txt --break-system-packages
```

#### 3. 创建数据库

```bash
# 方式一：使用 SQL 脚本
mysql -u root -p < sql/init.sql

# 方式二：手动创建
mysql -u root -p -e "CREATE DATABASE history_events DEFAULT CHARSET utf8mb4;"
```

#### 4. 配置环境变量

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

#### 5. 启动服务

```bash
python app.py
```

访问：
- 前台：http://localhost:5001
- 后台：http://localhost:5001/admin/login

### 水印说明

上传的图片会自动添加不可逆的半透明斜向平铺水印：
- 水印文字：`index.know-history.art by @littlebirdcat`
- 水印以 30° 角平铺覆盖整张图片，无法被简单裁剪去除
- 水印为白色半透明 + 黑色阴影，保证在不同底色上都可见
- 水印直接合成到图片像素中，是不可逆的

### 部署建议

#### 生产环境

```bash
# 安装 Gunicorn
pip install gunicorn

# 启动
gunicorn -w 4 -b 0.0.0.0:5000 app:create_app()
```

配合 Nginx 反向代理，静态文件由 Nginx 直接提供。

---

## 二、事件抽取工具

用阿里千问从文本文件抽取事件，并写入 MongoDB。

### 使用方法

1. 配置 API Key：

```bash
export DASHSCOPE_API_KEY="你的DashScope API Key"
```

2. 安装依赖：

```bash
pip install pymongo --break-system-packages
```

3. 配置 MongoDB：

```bash
export MONGODB_URI="mongodb://localhost:27017"
export MONGODB_DB="history_events"
export MONGODB_COLLECTION="events"
```

4. 将 `test.txt` 放在本目录。

5. 运行：

```bash
python3 extract_events.py -i test.txt
```

运行时会输出进度，例如已处理行数、已抽取事件数、兜底事件数、耗时和速度。默认每 10 行提示一次：

```bash
python3 extract_events.py -i test.txt --progress-every 10
```

脚本默认开启 3 个并发请求来提升速度：

```bash
python3 extract_events.py -i test.txt --max-workers 3
```

如果遇到接口限流，可以降低并发：

```bash
python3 extract_events.py -i test.txt --max-workers 1
```

脚本默认逐行传给模型，优先保证不漏事件：

```bash
python3 extract_events.py -i test.txt
```

如果想降低调用次数，可以调大批次，但召回率可能下降：

```bash
python3 extract_events.py -i test.txt --line-batch-size 5
```

默认开启漏行重试：如果某一行没有返回事件，会自动对该行单独再请求一次。可以关闭，但不建议：

```bash
python3 extract_events.py -i test.txt --no-retry-missing
```

如果你的阿里控制台里模型 ID 不是默认的 `qwen-plus`，可以指定模型：

```bash
python3 extract_events.py -i test.txt --model "你的模型ID"
```

也可以使用环境变量：

```bash
export QWEN_MODEL="你的模型ID"
python3 extract_events.py
```

### 输出字段

MongoDB 文档写入到默认集合 `history_events.events`，也可以用 `--mongo-db` 和 `--mongo-collection` 指定。文档结构包含：

- `_id`：用 `time + description` 作为种子生成的 SHA-256 唯一 ID
- `time`
- `place`
- `both_parties`：事件参与主体，可以是国家、地区、人、组织等多个主体，保存为 JSON 数组字符串，例如 `["中国","苏联"]`；没有明确参与方时为 `[]`
- `result`
- `description`
- `is_deleted`：默认 `0`，表示数据是否删除
- `is_dealed`：默认 `0`，表示是否完成下游的数据处理

写入使用 upsert。如果同一个 `_id` 已存在，会更新 `time/place/both_parties/result/description`，但不会重置已有的 `is_deleted` 和 `is_dealed`。

脚本只保留同时具备 `time`、`place`、`description` 的事件，并按 `time`、`place`、`both_parties`、`result` 四个字段完全一致进行去重。

抽取时会优先识别每行开头标题里的主事件。例如 `1825年美国副总统丹尼尔·汤普金斯去世` 会作为一条主事件处理，地点可取标题中的国家/地区信息。

如果模型重试后仍漏掉某行，脚本会尝试根据行首标题生成兜底事件，并在控制台输出"建议人工复核"的提示。
