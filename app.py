import os
from flask import Flask
from config import Config
from models import db


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # 初始化数据库
    db.init_app(app)

    # 创建上传目录
    upload_dirs = [
        os.path.join(app.config['UPLOAD_FOLDER'], 'original'),
        os.path.join(app.config['UPLOAD_FOLDER'], 'watermarked'),
        os.path.join(app.config['UPLOAD_FOLDER'], 'thumbnails'),
    ]
    for d in upload_dirs:
        os.makedirs(d, exist_ok=True)

    # 注册蓝图
    from routes.main import main_bp
    from routes.admin import admin_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')

    # 创建数据表（如果不存在）
    with app.app_context():
        db.create_all()

    return app


if __name__ == '__main__':
    app = create_app()
    port = int(os.getenv('PORT', 5001))
    debug = os.getenv('FLASK_DEBUG', '0') == '1'
    # SQLite 下禁用 reloader（多进程容易导致 database is locked）
    app.run(host='0.0.0.0', port=port, debug=debug, use_reloader=False)
