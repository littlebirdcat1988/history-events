import os
from dotenv import load_dotenv
from urllib.parse import quote_plus

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-me')

    # 数据库
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_PORT = int(os.getenv('DB_PORT', 3306))
    DB_USER = os.getenv('DB_USER', 'root')
    DB_PASSWORD = os.getenv('DB_PASSWORD', '')
    DB_NAME = os.getenv('DB_NAME', 'history_events')

    # 数据库类型：mysql 或 sqlite
    DB_TYPE = os.getenv('DB_TYPE', 'sqlite')

    if DB_TYPE == 'mysql':
        SQLALCHEMY_DATABASE_URI = (
            f"mysql+pymysql://{quote_plus(DB_USER)}:{quote_plus(DB_PASSWORD)}"
            f"@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"
        )
        SQLALCHEMY_ENGINE_OPTIONS = {
            'pool_pre_ping': True,
            'pool_recycle': 3600,
        }
    else:
        # SQLite：零配置，开箱即用
        db_path = os.path.join(BASE_DIR, 'instance', f'{DB_NAME}.db')
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        SQLALCHEMY_DATABASE_URI = f'sqlite:///{db_path}'
        SQLALCHEMY_ENGINE_OPTIONS = {
            # SQLite 写锁超时时间（秒），避免 database is locked
            'connect_args': {'timeout': 30},
        }
        # 单连接模式下禁用连接池，减少锁竞争
        SQLALCHEMY_POOL_SIZE = None

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # 上传
    UPLOAD_FOLDER = os.path.join(BASE_DIR, os.getenv('UPLOAD_FOLDER', 'static/uploads'))
    MAX_CONTENT_LENGTH = int(os.getenv('MAX_CONTENT_LENGTH', 16 * 1024 * 1024))
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

    # 水印
    WATERMARK_TEXT = os.getenv('WATERMARK_TEXT', 'index.know-history.art by @littlebirdcat')
    SITE_URL = os.getenv('SITE_URL', 'https://index.know-history.art')

    # 管理员
    ADMIN_USERNAME = os.getenv('ADMIN_USERNAME', 'admin')
    ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD', 'admin123')
