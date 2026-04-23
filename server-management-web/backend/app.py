"""
Flask 主应用入口
"""
import os
import logging
from flask import Flask, send_from_directory
from flask_cors import CORS

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def create_app():
    """创建 Flask 应用"""
    app = Flask(__name__, static_folder='../frontend/dist', static_url_path='')
    
    # 启用 CORS
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    
    # 配置
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key')
    app.config['JSON_AS_ASCII'] = False
    
    # 注册蓝图
    from routes.api import api_bp
    app.register_blueprint(api_bp)
    
    # 前端路由处理（SPA）
    @app.route('/')
    def index():
        return send_from_directory(app.static_folder, 'index.html')
    
    @app.route('/<path:path>')
    def serve_static(path):
        if os.path.exists(os.path.join(app.static_folder, path)):
            return send_from_directory(app.static_folder, path)
        return send_from_directory(app.static_folder, 'index.html')
    
    # 启动定时任务
    from utils.scheduler import scheduler, status_check_task, hardware_collection_task
    from routes.api import servers_db
    
    class ServerManager:
        """服务器管理器（用于定时任务）"""
        def get_all_servers(self):
            return list(servers_db.values())
        
        def update_status(self, server_id, status):
            if server_id in servers_db:
                servers_db[server_id]['status'] = status
        
        def update_hardware(self, server_id, hardware):
            if server_id in servers_db:
                servers_db[server_id]['hardware'] = hardware
    
    server_manager = ServerManager()
    
    # 启动调度器
    scheduler.start()
    
    # 添加状态检查任务（每 30 秒）
    scheduler.add_interval_task(
        task_id='status_check',
        func=status_check_task,
        interval_seconds=30,
        args=(server_manager,),
        immediate=True
    )
    
    # 添加硬件采集任务（每 60 秒）
    scheduler.add_interval_task(
        task_id='hardware_collection',
        func=hardware_collection_task,
        interval_seconds=60,
        args=(server_manager,),
        immediate=False
    )
    
    logger = logging.getLogger(__name__)
    logger.info("Flask application created successfully")
    
    return app


if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000, debug=True)
