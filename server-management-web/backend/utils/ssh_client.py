"""
SSH 连接模块 - 负责与服务器的 SSH 连接管理
"""
import paramiko
import logging
from typing import Optional, Dict, Any
import io

logger = logging.getLogger(__name__)


class SSHClient:
    """SSH 客户端类，用于管理与服务器的连接"""
    
    def __init__(self):
        self.client: Optional[paramiko.SSHClient] = None
        self.is_connected = False
        self.server_info: Dict[str, Any] = {}
    
    def connect(self, host: str, port: int, username: str, 
                password: Optional[str] = None, 
                pkey: Optional[paramiko.PKey] = None,
                timeout: int = 10) -> bool:
        """
        连接到远程服务器
        
        Args:
            host: 服务器地址
            port: SSH 端口
            username: 用户名
            password: 密码（可选）
            pkey: SSH 密钥（可选）
            timeout: 连接超时时间
            
        Returns:
            bool: 连接是否成功
        """
        try:
            self.client = paramiko.SSHClient()
            self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            connect_kwargs = {
                'hostname': host,
                'port': port,
                'username': username,
                'timeout': timeout,
                'allow_agent': False,
                'look_for_keys': False
            }
            
            if password:
                connect_kwargs['password'] = password
            if pkey:
                connect_kwargs['pkey'] = pkey
            
            self.client.connect(**connect_kwargs)
            self.is_connected = True
            self.server_info = {
                'host': host,
                'port': port,
                'username': username
            }
            logger.info(f"Successfully connected to {host}:{port}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to {host}:{port}: {str(e)}")
            self.is_connected = False
            return False
    
    def execute_command(self, command: str, timeout: int = 30) -> Dict[str, Any]:
        """
        执行远程命令
        
        Args:
            command: 要执行的命令
            timeout: 命令执行超时时间
            
        Returns:
            dict: 包含 exit_status, stdout, stderr 的结果
        """
        if not self.is_connected or not self.client:
            return {
                'exit_status': -1,
                'stdout': '',
                'stderr': 'Not connected to server'
            }
        
        try:
            stdin, stdout, stderr = self.client.exec_command(command, timeout=timeout)
            exit_status = stdout.channel.recv_exit_status()
            
            result = {
                'exit_status': exit_status,
                'stdout': stdout.read().decode('utf-8', errors='replace'),
                'stderr': stderr.read().decode('utf-8', errors='replace')
            }
            
            logger.debug(f"Command executed: {command}, status: {exit_status}")
            return result
            
        except Exception as e:
            logger.error(f"Command execution failed: {str(e)}")
            return {
                'exit_status': -1,
                'stdout': '',
                'stderr': f'Error: {str(e)}'
            }
    
    def execute_command_streaming(self, command: str, callback=None):
        """
        流式执行命令，实时返回输出
        
        Args:
            command: 要执行的命令
            callback: 回调函数，接收输出行
        """
        if not self.is_connected or not self.client:
            if callback:
                callback("Error: Not connected to server\n")
            return
        
        try:
            stdin, stdout, stderr = self.client.exec_command(command)
            
            # 读取标准输出
            while True:
                line = stdout.readline()
                if not line:
                    break
                if callback:
                    callback(line)
            
            # 读取错误输出
            while True:
                line = stderr.readline()
                if not line:
                    break
                if callback:
                    callback(line)
                    
        except Exception as e:
            if callback:
                callback(f"Error: {str(e)}\n")
    
    def get_sftp(self):
        """获取 SFTP 客户端"""
        if not self.is_connected or not self.client:
            return None
        return self.client.open_sftp()
    
    def upload_file(self, local_path: str, remote_path: str) -> bool:
        """上传文件到远程服务器"""
        try:
            sftp = self.get_sftp()
            if not sftp:
                return False
            sftp.put(local_path, remote_path)
            logger.info(f"File uploaded: {local_path} -> {remote_path}")
            return True
        except Exception as e:
            logger.error(f"File upload failed: {str(e)}")
            return False
    
    def download_file(self, remote_path: str, local_path: str) -> bool:
        """从远程服务器下载文件"""
        try:
            sftp = self.get_sftp()
            if not sftp:
                return False
            sftp.get(remote_path, local_path)
            logger.info(f"File downloaded: {remote_path} -> {local_path}")
            return True
        except Exception as e:
            logger.error(f"File download failed: {str(e)}")
            return False
    
    def disconnect(self):
        """断开连接"""
        if self.client:
            try:
                self.client.close()
            except Exception as e:
                logger.error(f"Error during disconnect: {str(e)}")
            finally:
                self.client = None
                self.is_connected = False
                logger.info("Disconnected from server")
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()


# 连接池管理
class SSHConnectionPool:
    """SSH 连接池"""
    
    def __init__(self, max_connections: int = 10):
        self.max_connections = max_connections
        self.connections: Dict[str, SSHClient] = {}
    
    def get_connection(self, server_id: str, host: str, port: int, 
                       username: str, password: str = None, 
                       pkey: paramiko.PKey = None) -> Optional[SSHClient]:
        """获取或创建连接"""
        if server_id in self.connections:
            conn = self.connections[server_id]
            if conn.is_connected:
                return conn
            else:
                conn.disconnect()
        
        if len(self.connections) >= self.max_connections:
            # 移除最旧的连接
            oldest_id = next(iter(self.connections))
            self.connections[oldest_id].disconnect()
            del self.connections[oldest_id]
        
        conn = SSHClient()
        if conn.connect(host, port, username, password, pkey):
            self.connections[server_id] = conn
            return conn
        return None
    
    def remove_connection(self, server_id: str):
        """移除连接"""
        if server_id in self.connections:
            self.connections[server_id].disconnect()
            del self.connections[server_id]
    
    def close_all(self):
        """关闭所有连接"""
        for conn in self.connections.values():
            conn.disconnect()
        self.connections.clear()


# 全局连接池实例
connection_pool = SSHConnectionPool()
