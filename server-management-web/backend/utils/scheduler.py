"""
定时任务调度模块 - 负责管理后台定时任务
"""
import logging
from typing import Dict, Any, Callable, Optional
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
import json

logger = logging.getLogger(__name__)


class TaskScheduler:
    """任务调度器"""
    
    def __init__(self):
        self.scheduler = BackgroundScheduler()
        self.tasks: Dict[str, Dict[str, Any]] = {}
        self._running = False
    
    def start(self):
        """启动调度器"""
        if not self._running:
            self.scheduler.start()
            self._running = True
            logger.info("Task scheduler started")
    
    def stop(self):
        """停止调度器"""
        if self._running:
            self.scheduler.shutdown(wait=True)
            self._running = False
            logger.info("Task scheduler stopped")
    
    def add_interval_task(
        self,
        task_id: str,
        func: Callable,
        interval_seconds: int,
        args: tuple = None,
        kwargs: dict = None,
        immediate: bool = True
    ) -> bool:
        """
        添加间隔执行的任务
        
        Args:
            task_id: 任务 ID
            func: 要执行的函数
            interval_seconds: 间隔秒数
            args: 函数参数
            kwargs: 函数关键字参数
            immediate: 是否立即执行一次
            
        Returns:
            bool: 是否添加成功
        """
        try:
            # 如果任务已存在，先移除
            if self.scheduler.get_job(task_id):
                self.scheduler.remove_job(task_id)
            
            # 添加新任务
            self.scheduler.add_job(
                func=func,
                trigger=IntervalTrigger(seconds=interval_seconds),
                id=task_id,
                args=args or (),
                kwargs=kwargs or {},
                replace_existing=True
            )
            
            self.tasks[task_id] = {
                'type': 'interval',
                'interval': interval_seconds,
                'func': func.__name__,
                'status': 'running'
            }
            
            # 立即执行一次
            if immediate:
                try:
                    func(*(args or ()), **(kwargs or {}))
                except Exception as e:
                    logger.error(f"Error in immediate execution of {task_id}: {str(e)}")
            
            logger.info(f"Added interval task: {task_id} (every {interval_seconds}s)")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add interval task {task_id}: {str(e)}")
            return False
    
    def add_cron_task(
        self,
        task_id: str,
        func: Callable,
        cron_expression: str,
        args: tuple = None,
        kwargs: dict = None
    ) -> bool:
        """
        添加 Cron 表达式任务
        
        Args:
            task_id: 任务 ID
            func: 要执行的函数
            cron_expression: Cron 表达式 (格式：minute hour day month day_of_week)
            args: 函数参数
            kwargs: 函数关键字参数
            
        Returns:
            bool: 是否添加成功
        """
        try:
            if self.scheduler.get_job(task_id):
                self.scheduler.remove_job(task_id)
            
            # 解析简单的 Cron 表达式
            parts = cron_expression.split()
            if len(parts) == 5:
                minute, hour, day, month, day_of_week = parts
                
                self.scheduler.add_job(
                    func=func,
                    trigger=CronTrigger(
                        minute=minute if minute != '*' else None,
                        hour=hour if hour != '*' else None,
                        day=day if day != '*' else None,
                        month=month if month != '*' else None,
                        day_of_week=day_of_week if day_of_week != '*' else None
                    ),
                    id=task_id,
                    args=args or (),
                    kwargs=kwargs or {},
                    replace_existing=True
                )
                
                self.tasks[task_id] = {
                    'type': 'cron',
                    'cron': cron_expression,
                    'func': func.__name__,
                    'status': 'running'
                }
                
                logger.info(f"Added cron task: {task_id} ({cron_expression})")
                return True
            else:
                logger.error(f"Invalid cron expression: {cron_expression}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to add cron task {task_id}: {str(e)}")
            return False
    
    def remove_task(self, task_id: str) -> bool:
        """移除任务"""
        try:
            if self.scheduler.get_job(task_id):
                self.scheduler.remove_job(task_id)
            
            if task_id in self.tasks:
                del self.tasks[task_id]
            
            logger.info(f"Removed task: {task_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to remove task {task_id}: {str(e)}")
            return False
    
    def pause_task(self, task_id: str) -> bool:
        """暂停任务"""
        try:
            job = self.scheduler.get_job(task_id)
            if job:
                job.modify(next_run_time=None)
                if task_id in self.tasks:
                    self.tasks[task_id]['status'] = 'paused'
                logger.info(f"Paused task: {task_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to pause task {task_id}: {str(e)}")
            return False
    
    def resume_task(self, task_id: str) -> bool:
        """恢复任务"""
        try:
            job = self.scheduler.get_job(task_id)
            if job:
                # 需要重新调度
                if task_id in self.tasks:
                    task_info = self.tasks[task_id]
                    self.tasks[task_id]['status'] = 'running'
                    logger.info(f"Resumed task: {task_id}")
                    return True
            return False
        except Exception as e:
            logger.error(f"Failed to resume task {task_id}: {str(e)}")
            return False
    
    def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """获取任务状态"""
        job = self.scheduler.get_job(task_id)
        if job:
            task_info = self.tasks.get(task_id, {})
            task_info['next_run'] = str(job.next_run_time) if job.next_run_time else None
            return task_info
        return None
    
    def list_tasks(self) -> Dict[str, Dict[str, Any]]:
        """列出所有任务"""
        result = {}
        for job in self.scheduler.get_jobs():
            task_id = job.id
            task_info = self.tasks.get(task_id, {})
            task_info['next_run'] = str(job.next_run_time) if job.next_run_time else None
            result[task_id] = task_info
        return result


# 全局调度器实例
scheduler = TaskScheduler()


# 预定义的定时任务函数
def hardware_collection_task(server_manager, server_ids: list = None):
    """
    硬件信息采集定时任务
    
    Args:
        server_manager: 服务器管理器实例
        server_ids: 要采集的服务器 ID 列表，None 表示所有服务器
    """
    from utils.hardware_collector import HardwareCollector
    from utils.ssh_client import connection_pool
    
    logger.info("Starting hardware collection task")
    
    servers = server_manager.get_all_servers()
    if server_ids:
        servers = [s for s in servers if s['id'] in server_ids]
    
    for server in servers:
        try:
            if server.get('status') != 'online':
                continue
            
            conn = connection_pool.get_connection(
                server_id=server['id'],
                host=server['host'],
                port=server.get('port', 22),
                username=server.get('username', ''),
                password=server.get('password')
            )
            
            if conn:
                collector = HardwareCollector(conn)
                hardware_info = collector.collect_all()
                
                # 更新服务器的硬件信息
                server_manager.update_hardware(server['id'], hardware_info)
                
                logger.debug(f"Collected hardware info for server: {server['id']}")
            
        except Exception as e:
            logger.error(f"Failed to collect hardware for server {server['id']}: {str(e)}")


def status_check_task(server_manager):
    """
    服务器状态检查定时任务
    
    Args:
        server_manager: 服务器管理器实例
    """
    from utils.ssh_client import SSHClient
    
    logger.info("Starting status check task")
    
    servers = server_manager.get_all_servers()
    
    for server in servers:
        try:
            ssh = SSHClient()
            is_connected = ssh.connect(
                host=server['host'],
                port=server.get('port', 22),
                username=server.get('username', ''),
                password=server.get('password'),
                timeout=5
            )
            
            new_status = 'online' if is_connected else 'offline'
            old_status = server.get('status')
            
            if new_status != old_status:
                server_manager.update_status(server['id'], new_status)
                logger.info(f"Server {server['id']} status changed: {old_status} -> {new_status}")
            
            ssh.disconnect()
            
        except Exception as e:
            server_manager.update_status(server['id'], 'offline')
            logger.error(f"Status check failed for server {server['id']}: {str(e)}")
