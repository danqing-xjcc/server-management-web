"""
API 路由模块 - 定义所有 REST API 接口
"""
from flask import Blueprint, request, jsonify
import logging
import uuid
from datetime import datetime

logger = logging.getLogger(__name__)

# 创建蓝图
api_bp = Blueprint('api', __name__, url_prefix='/api')

# 内存数据库（示例用，实际应使用数据库）
servers_db = {}
commands_history = []
settings = {
    'ssh': {
        'port': 22,
        'timeout': 10,
        'retry_times': 3
    },
    'alerts': {
        'cpu_threshold': 80,
        'memory_threshold': 80,
        'disk_threshold': 90
    },
    'collection': {
        'interval': 60
    }
}

cuda_tasks = {}


# ==================== 服务器管理 API ====================

@api_bp.route('/servers', methods=['GET'])
def get_servers():
    """获取服务器列表"""
    try:
        servers_list = list(servers_db.values())
        return jsonify({
            'success': True,
            'data': servers_list,
            'total': len(servers_list)
        })
    except Exception as e:
        logger.error(f"Get servers failed: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/servers', methods=['POST'])
def add_server():
    """添加服务器"""
    try:
        data = request.get_json()
        
        # 验证必填字段
        required_fields = ['name', 'host', 'username']
        for field in required_fields:
            if not data.get(field):
                return jsonify({
                    'success': False,
                    'error': f'Missing required field: {field}'
                }), 400
        
        server_id = str(uuid.uuid4())
        server = {
            'id': server_id,
            'name': data['name'],
            'host': data['host'],
            'port': data.get('port', 22),
            'username': data.get('username', 'root'),
            'auth_type': data.get('auth_type', 'password'),
            'password': data.get('password', ''),
            'status': 'unknown',
            'hardware': {},
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }
        
        servers_db[server_id] = server
        
        # 测试连接
        from utils.ssh_client import SSHClient
        ssh = SSHClient()
        if ssh.connect(
            host=server['host'],
            port=server['port'],
            username=server['username'],
            password=server.get('password'),
            timeout=10
        ):
            server['status'] = 'online'
            ssh.disconnect()
        else:
            server['status'] = 'offline'
        
        return jsonify({
            'success': True,
            'data': server,
            'message': 'Server added successfully'
        }), 201
        
    except Exception as e:
        logger.error(f"Add server failed: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/servers/<server_id>', methods=['PUT'])
def update_server(server_id):
    """更新服务器"""
    try:
        if server_id not in servers_db:
            return jsonify({
                'success': False,
                'error': 'Server not found'
            }), 404
        
        data = request.get_json()
        server = servers_db[server_id]
        
        # 更新字段
        updatable_fields = ['name', 'host', 'port', 'username', 'password', 'auth_type']
        for field in updatable_fields:
            if field in data:
                server[field] = data[field]
        
        server['updated_at'] = datetime.now().isoformat()
        
        # 重新测试连接
        from utils.ssh_client import SSHClient
        ssh = SSHClient()
        if ssh.connect(
            host=server['host'],
            port=server['port'],
            username=server['username'],
            password=server.get('password'),
            timeout=10
        ):
            server['status'] = 'online'
            ssh.disconnect()
        else:
            server['status'] = 'offline'
        
        return jsonify({
            'success': True,
            'data': server,
            'message': 'Server updated successfully'
        })
        
    except Exception as e:
        logger.error(f"Update server failed: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/servers/<server_id>', methods=['DELETE'])
def delete_server(server_id):
    """删除服务器"""
    try:
        if server_id not in servers_db:
            return jsonify({
                'success': False,
                'error': 'Server not found'
            }), 404
        
        del servers_db[server_id]
        
        return jsonify({
            'success': True,
            'message': 'Server deleted successfully'
        })
        
    except Exception as e:
        logger.error(f"Delete server failed: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/servers/<server_id>/hardware', methods=['GET'])
def get_server_hardware(server_id):
    """获取服务器硬件信息"""
    try:
        if server_id not in servers_db:
            return jsonify({
                'success': False,
                'error': 'Server not found'
            }), 404
        
        server = servers_db[server_id]
        
        # 如果已有缓存的硬件信息，直接返回
        if server.get('hardware'):
            return jsonify({
                'success': True,
                'data': server['hardware']
            })
        
        # 否则实时采集
        from utils.ssh_client import SSHClient
        from utils.hardware_collector import HardwareCollector
        
        ssh = SSHClient()
        if ssh.connect(
            host=server['host'],
            port=server['port'],
            username=server['username'],
            password=server.get('password'),
            timeout=10
        ):
            collector = HardwareCollector(ssh)
            hardware_info = collector.collect_all()
            server['hardware'] = hardware_info
            ssh.disconnect()
            
            return jsonify({
                'success': True,
                'data': hardware_info
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to connect to server'
            }), 500
        
    except Exception as e:
        logger.error(f"Get hardware failed: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/servers/<server_id>/connect', methods=['POST'])
def test_connection(server_id):
    """测试服务器连接"""
    try:
        if server_id not in servers_db:
            return jsonify({
                'success': False,
                'error': 'Server not found'
            }), 404
        
        server = servers_db[server_id]
        
        from utils.ssh_client import SSHClient
        ssh = SSHClient()
        is_connected = ssh.connect(
            host=server['host'],
            port=server['port'],
            username=server['username'],
            password=server.get('password'),
            timeout=10
        )
        ssh.disconnect()
        
        server['status'] = 'online' if is_connected else 'offline'
        
        return jsonify({
            'success': True,
            'data': {
                'connected': is_connected,
                'status': server['status']
            }
        })
        
    except Exception as e:
        logger.error(f"Connection test failed: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


# ==================== 命令执行 API ====================

@api_bp.route('/commands/execute', methods=['POST'])
def execute_command():
    """执行命令"""
    try:
        data = request.get_json()
        command = data.get('command')
        server_ids = data.get('server_ids', [])
        
        if not command:
            return jsonify({
                'success': False,
                'error': 'Command is required'
            }), 400
        
        if not server_ids:
            return jsonify({
                'success': False,
                'error': 'Server IDs are required'
            }), 400
        
        from utils.ssh_client import SSHClient
        
        results = []
        for server_id in server_ids:
            if server_id not in servers_db:
                continue
            
            server = servers_db[server_id]
            ssh = SSHClient()
            
            if ssh.connect(
                host=server['host'],
                port=server['port'],
                username=server['username'],
                password=server.get('password'),
                timeout=10
            ):
                result = ssh.execute_command(command, timeout=30)
                ssh.disconnect()
                
                results.append({
                    'server_id': server_id,
                    'server_name': server['name'],
                    'success': result['exit_status'] == 0,
                    'output': result['stdout'],
                    'error': result['stderr']
                })
            else:
                results.append({
                    'server_id': server_id,
                    'server_name': server['name'],
                    'success': False,
                    'output': '',
                    'error': 'Connection failed'
                })
        
        # 记录到历史
        cmd_record = {
            'id': str(uuid.uuid4()),
            'command': command,
            'server_ids': server_ids,
            'results': results,
            'created_at': datetime.now().isoformat()
        }
        commands_history.append(cmd_record)
        
        return jsonify({
            'success': True,
            'data': {
                'task_id': cmd_record['id'],
                'results': results
            }
        })
        
    except Exception as e:
        logger.error(f"Execute command failed: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/commands/history', methods=['GET'])
def get_command_history():
    """获取命令执行历史"""
    try:
        limit = request.args.get('limit', 50, type=int)
        return jsonify({
            'success': True,
            'data': commands_history[-limit:]
        })
    except Exception as e:
        logger.error(f"Get command history failed: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


# ==================== CUDA 部署 API ====================

@api_bp.route('/cuda/versions', methods=['GET'])
def get_cuda_versions():
    """获取可用的 CUDA 版本"""
    versions = [
        {'cuda': '11.8', 'driver': '>=450.80.02', 'recommended': True},
        {'cuda': '11.7', 'driver': '>=450.80.02', 'recommended': False},
        {'cuda': '11.6', 'driver': '>=450.80.02', 'recommended': False},
        {'cuda': '11.5', 'driver': '>=450.80.02', 'recommended': False},
        {'cuda': '11.4', 'driver': '>=450.80.02', 'recommended': False},
        {'cuda': '11.3', 'driver': '>=450.80.02', 'recommended': False},
        {'cuda': '11.2', 'driver': '>=450.80.02', 'recommended': False},
        {'cuda': '11.1', 'driver': '>=450.80.02', 'recommended': False},
        {'cuda': '11.0', 'driver': '>=450.80.02', 'recommended': False},
        {'cuda': '10.2', 'driver': '>=440.33', 'recommended': False}
    ]
    
    return jsonify({
        'success': True,
        'data': versions
    })


@api_bp.route('/cuda/install', methods=['POST'])
def install_cuda():
    """开始 CUDA 安装"""
    try:
        data = request.get_json()
        cuda_version = data.get('version')
        server_ids = data.get('server_ids', [])
        
        if not cuda_version:
            return jsonify({
                'success': False,
                'error': 'CUDA version is required'
            }), 400
        
        task_id = str(uuid.uuid4())
        cuda_tasks[task_id] = {
            'version': cuda_version,
            'server_ids': server_ids,
            'status': 'pending',
            'progress': 0,
            'logs': [],
            'created_at': datetime.now().isoformat()
        }
        
        # 异步执行安装任务
        import threading
        thread = threading.Thread(
            target=_run_cuda_installation,
            args=(task_id, cuda_version, server_ids)
        )
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'success': True,
            'data': {
                'task_id': task_id,
                'status': 'pending'
            }
        })
        
    except Exception as e:
        logger.error(f"CUDA install failed: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


def _run_cuda_installation(task_id: str, version: str, server_ids: list):
    """后台执行 CUDA 安装"""
    try:
        task = cuda_tasks[task_id]
        task['status'] = 'running'
        
        for i, server_id in enumerate(server_ids):
            if server_id not in servers_db:
                continue
            
            server = servers_db[server_id]
            task['logs'].append(f"[{datetime.now().isoformat()}] Installing CUDA {version} on {server['name']}...")
            
            from utils.ssh_client import SSHClient
            ssh = SSHClient()
            
            if ssh.connect(
                host=server['host'],
                port=server['port'],
                username=server['username'],
                password=server.get('password'),
                timeout=10
            ):
                # 模拟安装步骤
                steps = [
                    'Adding NVIDIA repository...',
                    'Updating package list...',
                    'Installing NVIDIA driver...',
                    f'Installing CUDA Toolkit {version}...',
                    'Configuring environment...',
                    'Verifying installation...'
                ]
                
                for step in steps:
                    task['logs'].append(f"[{datetime.now().isoformat()}] {step}")
                    # 这里应该实际执行 SSH 命令
                
                ssh.disconnect()
                task['logs'].append(f"[{datetime.now().isoformat()}] Completed on {server['name']}")
            else:
                task['logs'].append(f"[{datetime.now().isoformat()}] Failed to connect to {server['name']}")
            
            # 更新进度
            task['progress'] = int((i + 1) / len(server_ids) * 100)
        
        task['status'] = 'completed'
        task['logs'].append(f"[{datetime.now().isoformat()}] Installation completed")
        
    except Exception as e:
        task = cuda_tasks.get(task_id, {})
        task['status'] = 'failed'
        task['logs'].append(f"[{datetime.now().isoformat()}] Error: {str(e)}")


@api_bp.route('/cuda/status/<task_id>', methods=['GET'])
def get_cuda_status(task_id):
    """获取 CUDA 安装状态"""
    try:
        if task_id not in cuda_tasks:
            return jsonify({
                'success': False,
                'error': 'Task not found'
            }), 404
        
        task = cuda_tasks[task_id]
        return jsonify({
            'success': True,
            'data': {
                'task_id': task_id,
                'version': task['version'],
                'status': task['status'],
                'progress': task['progress']
            }
        })
        
    except Exception as e:
        logger.error(f"Get CUDA status failed: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/cuda/logs/<task_id>', methods=['GET'])
def get_cuda_logs(task_id):
    """获取 CUDA 安装日志"""
    try:
        if task_id not in cuda_tasks:
            return jsonify({
                'success': False,
                'error': 'Task not found'
            }), 404
        
        task = cuda_tasks[task_id]
        return jsonify({
            'success': True,
            'data': {
                'task_id': task_id,
                'logs': task['logs']
            }
        })
        
    except Exception as e:
        logger.error(f"Get CUDA logs failed: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


# ==================== 系统设置 API ====================

@api_bp.route('/settings', methods=['GET'])
def get_settings():
    """获取系统设置"""
    try:
        return jsonify({
            'success': True,
            'data': settings
        })
    except Exception as e:
        logger.error(f"Get settings failed: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/settings', methods=['PUT'])
def update_settings():
    """更新系统设置"""
    try:
        data = request.get_json()
        
        # 更新 SSH 配置
        if 'ssh' in data:
            settings['ssh'].update(data['ssh'])
        
        # 更新告警配置
        if 'alerts' in data:
            settings['alerts'].update(data['alerts'])
        
        # 更新采集配置
        if 'collection' in data:
            settings['collection'].update(data['collection'])
        
        return jsonify({
            'success': True,
            'data': settings,
            'message': 'Settings updated successfully'
        })
        
    except Exception as e:
        logger.error(f"Update settings failed: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


# ==================== 仪表盘 API ====================

@api_bp.route('/dashboard/stats', methods=['GET'])
def get_dashboard_stats():
    """获取仪表盘统计数据"""
    try:
        total = len(servers_db)
        online = sum(1 for s in servers_db.values() if s.get('status') == 'online')
        offline = sum(1 for s in servers_db.values() if s.get('status') == 'offline')
        unknown = total - online - offline
        
        # 计算平均使用率
        cpu_usage = []
        memory_usage = []
        for server in servers_db.values():
            hw = server.get('hardware', {})
            if hw.get('cpu'):
                cpu_usage.append(hw['cpu'].get('usage', 0))
            if hw.get('memory'):
                memory_usage.append(hw['memory'].get('usage_percent', 0))
        
        return jsonify({
            'success': True,
            'data': {
                'servers': {
                    'total': total,
                    'online': online,
                    'offline': offline,
                    'unknown': unknown
                },
                'avg_cpu_usage': round(sum(cpu_usage) / len(cpu_usage), 2) if cpu_usage else 0,
                'avg_memory_usage': round(sum(memory_usage) / len(memory_usage), 2) if memory_usage else 0,
                'recent_commands': len(commands_history)
            }
        })
        
    except Exception as e:
        logger.error(f"Get dashboard stats failed: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/dashboard/activity', methods=['GET'])
def get_recent_activity():
    """获取最近活动"""
    try:
        activities = []
        
        # 最近的命令执行
        for cmd in commands_history[-10:]:
            activities.append({
                'type': 'command',
                'description': f"Executed: {cmd['command'][:50]}...",
                'time': cmd['created_at'],
                'status': 'success' if all(r.get('success') for r in cmd['results']) else 'partial'
            })
        
        # 服务器状态变化（简化版）
        for server in servers_db.values():
            activities.append({
                'type': 'server',
                'description': f"Server {server['name']} is {server['status']}",
                'time': server.get('updated_at', ''),
                'status': server['status']
            })
        
        # 按时间排序
        activities.sort(key=lambda x: x['time'], reverse=True)
        
        return jsonify({
            'success': True,
            'data': activities[:20]
        })
        
    except Exception as e:
        logger.error(f"Get recent activity failed: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500
