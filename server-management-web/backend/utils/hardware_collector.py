"""
硬件信息采集模块 - 负责采集服务器的硬件信息
"""
import logging
from typing import Dict, Any, List, Optional
from .ssh_client import SSHClient

logger = logging.getLogger(__name__)


class HardwareCollector:
    """硬件信息采集器"""
    
    def __init__(self, ssh_client: SSHClient):
        self.ssh_client = ssh_client
    
    def collect_all(self) -> Dict[str, Any]:
        """
        采集所有硬件信息
        
        Returns:
            dict: 包含 CPU、内存、磁盘、GPU 信息的字典
        """
        if not self.ssh_client.is_connected:
            return {'error': 'Not connected to server'}
        
        hardware_info = {
            'cpu': self._collect_cpu_info(),
            'memory': self._collect_memory_info(),
            'disk': self._collect_disk_info(),
            'gpu': self._collect_gpu_info(),
            'network': self._collect_network_info()
        }
        
        return hardware_info
    
    def _collect_cpu_info(self) -> Dict[str, Any]:
        """采集 CPU 信息"""
        default_cpu = {
            'model': 'Unknown',
            'cores': 0,
            'usage': 0.0,
            'load_avg': [0.0, 0.0, 0.0]
        }
        
        try:
            # 获取 CPU 型号和核心数
            result = self.ssh_client.execute_command(
                "cat /proc/cpuinfo | grep 'model name' | head -1 | cut -d':' -f2 | xargs"
            )
            model = result['stdout'].strip() if result['exit_status'] == 0 else 'Unknown'
            
            result = self.ssh_client.execute_command(
                "nproc"
            )
            cores = int(result['stdout'].strip()) if result['exit_status'] == 0 else 0
            
            # 获取 CPU 使用率
            result = self.ssh_client.execute_command(
                "top -bn1 | grep 'Cpu(s)' | awk '{print $2}' | cut -d'%' -f1"
            )
            usage = float(result['stdout'].strip()) if result['exit_status'] == 0 and result['stdout'].strip() else 0.0
            
            # 获取负载平均值
            result = self.ssh_client.execute_command(
                "cat /proc/loadavg"
            )
            if result['exit_status'] == 0:
                load_avg = [float(x) for x in result['stdout'].strip().split()[:3]]
            else:
                load_avg = [0.0, 0.0, 0.0]
            
            return {
                'model': model,
                'cores': cores,
                'usage': round(usage, 2),
                'load_avg': load_avg
            }
            
        except Exception as e:
            logger.error(f"Failed to collect CPU info: {str(e)}")
            return default_cpu
    
    def _collect_memory_info(self) -> Dict[str, Any]:
        """采集内存信息"""
        default_memory = {
            'total': 0,
            'used': 0,
            'free': 0,
            'available': 0,
            'usage_percent': 0.0
        }
        
        try:
            # 使用 free 命令获取内存信息（单位：MB）
            result = self.ssh_client.execute_command(
                "free -m | grep Mem"
            )
            
            if result['exit_status'] == 0:
                parts = result['stdout'].strip().split()
                if len(parts) >= 7:
                    total = int(parts[1])
                    used = int(parts[2])
                    free = int(parts[3])
                    available = int(parts[6]) if len(parts) > 6 else free
                    
                    return {
                        'total': total,
                        'used': used,
                        'free': free,
                        'available': available,
                        'usage_percent': round((used / total) * 100, 2) if total > 0 else 0.0
                    }
            
            return default_memory
            
        except Exception as e:
            logger.error(f"Failed to collect memory info: {str(e)}")
            return default_memory
    
    def _collect_disk_info(self) -> List[Dict[str, Any]]:
        """采集磁盘信息"""
        try:
            result = self.ssh_client.execute_command(
                "df -h --output=target,size,used,avail,pcent | tail -n +2"
            )
            
            if result['exit_status'] != 0:
                return []
            
            disks = []
            for line in result['stdout'].strip().split('\n'):
                if line.strip():
                    parts = line.split()
                    if len(parts) >= 5:
                        mount_point = parts[0]
                        total_str = parts[1].rstrip('GMTK')
                        used_str = parts[2].rstrip('GMTK')
                        avail_str = parts[3].rstrip('GMTK')
                        percent_str = parts[4].rstrip('%')
                        
                        # 转换为 GB
                        unit = parts[1][-1] if parts[1][-1] in 'GMTK' else ''
                        multiplier = {'G': 1, 'T': 1024, 'M': 0.001, 'K': 0.000001}.get(unit, 1)
                        
                        disks.append({
                            'mount': mount_point,
                            'total': round(float(total_str) * multiplier, 2),
                            'used': round(float(used_str) * multiplier, 2),
                            'available': round(float(avail_str) * multiplier, 2),
                            'usage_percent': float(percent_str) if percent_str.isdigit() else 0.0
                        })
            
            return disks
            
        except Exception as e:
            logger.error(f"Failed to collect disk info: {str(e)}")
            return []
    
    def _collect_gpu_info(self) -> List[Dict[str, Any]]:
        """采集 GPU 信息（NVIDIA）"""
        try:
            # 检查是否有 nvidia-smi
            result = self.ssh_client.execute_command("which nvidia-smi")
            if result['exit_status'] != 0:
                return []
            
            # 获取 GPU 信息
            result = self.ssh_client.execute_command(
                "nvidia-smi --query-gpu=name,memory.total,memory.used,temperature.gpu,utilization.gpu --format=csv,noheader"
            )
            
            if result['exit_status'] != 0:
                return []
            
            gpus = []
            for line in result['stdout'].strip().split('\n'):
                if line.strip():
                    parts = [p.strip() for p in line.split(',')]
                    if len(parts) >= 5:
                        gpus.append({
                            'model': parts[0],
                            'memory_total': int(parts[1].split()[0]) if 'MiB' in parts[1] else 0,
                            'memory_used': int(parts[2].split()[0]) if 'MiB' in parts[2] else 0,
                            'temperature': int(parts[3].split()[0]) if 'C' in parts[3] else 0,
                            'utilization': int(parts[4].split()[0]) if '%' in parts[4] else 0
                        })
            
            return gpus
            
        except Exception as e:
            logger.error(f"Failed to collect GPU info: {str(e)}")
            return []
    
    def _collect_network_info(self) -> List[Dict[str, Any]]:
        """采集网络接口信息"""
        try:
            result = self.ssh_client.execute_command(
                "ip -o addr show | grep inet | awk '{print $2, $3, $4}'"
            )
            
            if result['exit_status'] != 0:
                return []
            
            interfaces = []
            for line in result['stdout'].strip().split('\n'):
                if line.strip():
                    parts = line.split()
                    if len(parts) >= 3:
                        interfaces.append({
                            'name': parts[0].rstrip(':'),
                            'ip': parts[1],
                            'mac': parts[2] if len(parts) > 2 else ''
                        })
            
            return interfaces
            
        except Exception as e:
            logger.error(f"Failed to collect network info: {str(e)}")
            return []


def collect_hardware(server_config: Dict[str, Any]) -> Dict[str, Any]:
    """
    便捷函数：连接到服务器并采集硬件信息
    
    Args:
        server_config: 服务器配置字典，包含 host, port, username, password 等
        
    Returns:
        dict: 硬件信息
    """
    from .ssh_client import SSHClient
    
    ssh = SSHClient()
    try:
        if ssh.connect(
            host=server_config.get('host', ''),
            port=server_config.get('port', 22),
            username=server_config.get('username', ''),
            password=server_config.get('password'),
            timeout=server_config.get('timeout', 10)
        ):
            collector = HardwareCollector(ssh)
            return collector.collect_all()
        else:
            return {'error': 'Connection failed'}
    finally:
        ssh.disconnect()
