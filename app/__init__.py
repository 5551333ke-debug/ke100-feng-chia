import os
from flask import Flask

def create_app():
    """
    建立並配置 Flask 應用程式。
    """
    app = Flask(__name__, instance_relative_config=True)
    
    # 基本配置 (本地開發使用)
    app.config.from_mapping(
        SECRET_KEY='fcu_carpool_secret_key_2026',
    )

    # 確保 instance 資料夾存在
    try:
        os.makedirs(app.instance_path)
    except OSError:
        pass

    # 註冊 Blueprints
    from app.routes.auth import auth_bp
    from app.routes.rides import rides_bp
    from app.routes.notifications import notifications_bp
    from app.routes.ratings import ratings_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(rides_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(ratings_bp)

    # 提供 Flask CLI 命令來初始化資料庫
    @app.cli.command('init-db')
    def init_db_command():
        """清除舊資料並建立全新資料庫表結構。"""
        init_db(app)
        print('資料庫初始化成功！')

    return app

def init_db(app):
    """
    執行 SQL 語句初始化資料庫表。
    """
    from app.models import get_db_connection
    schema_path = os.path.join(app.root_path, '..', 'database', 'schema.sql')
    
    with get_db_connection() as conn:
        with open(schema_path, 'r', encoding='utf-8') as f:
            conn.executescript(f.read())
