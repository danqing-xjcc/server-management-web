# 服务器管理系统 - 产品需求文档 (PRD)

## 1. 项目概述

### 1.1 项目名称
Server Management Web - 服务器管理系统

### 1.2 项目目标
提供一个基于 Web 的服务器管理平台，支持多服务器管理、远程命令执行、硬件信息采集、CUDA 驱动安装等功能。

### 1.3 技术栈
- **后端**: Flask + Python
- **前端**: Vue 3 + Vite
- **通信**: REST API + WebSocket
- **SSH**: paramiko 库

## 2. 功能模块

### 2.1 仪表盘 (Dashboard)
- 服务器统计卡片（总数、在线数、离线数）
- CPU/内存使用率趋势图表
- 服务器状态分布饼图
- 最近活动日志列表

### 2.2 服务器列表 (Server List)
- 服务器增删改查
- 批量选择服务器
- 硬件信息采集：
  - CPU 信息（型号、核心数、使用率）
  - 内存信息（总量、已用、剩余）
  - 磁盘信息（分区、使用率）
  - GPU 信息（型号、显存、温度）
- 连接状态检测

### 2.3 远程命令执行 (Terminal)
- 多服务器同时执行命令
- 命令模板管理
- 实时输出显示
- 执行历史记录
- 命令超时控制

### 2.4 CUDA 驱动安装 (Cuda Deploy)
- NVIDIA 驱动版本选择
- CUDA Toolkit 版本选择
- 安装进度实时监控
- 安装日志查看
- 预检查（驱动兼容性、磁盘空间）

### 2.5 系统设置 (Settings)
- SSH 连接配置（端口、超时、密钥）
- 告警阈值设置（CPU、内存、磁盘）
- 硬件信息采集间隔
- 用户权限管理

## 3. API 接口设计

### 3.1 服务器管理
- `GET /api/servers` - 获取服务器列表
- `POST /api/servers` - 添加服务器
- `PUT /api/servers/:id` - 更新服务器
- `DELETE /api/servers/:id` - 删除服务器
- `GET /api/servers/:id/hardware` - 获取硬件信息
- `POST /api/servers/:id/connect` - 测试连接

### 3.2 命令执行
- `POST /api/commands/execute` - 执行命令
- `GET /api/commands/history` - 获取执行历史
- `WS /api/commands/ws` - WebSocket 实时输出

### 3.3 CUDA 部署
- `GET /api/cuda/versions` - 获取可用版本
- `POST /api/cuda/install` - 开始安装
- `GET /api/cuda/status/:taskId` - 获取安装状态
- `GET /api/cuda/logs/:taskId` - 获取安装日志

### 3.4 系统设置
- `GET /api/settings` - 获取配置
- `PUT /api/settings` - 更新配置

## 4. 非功能性需求

### 4.1 性能要求
- 页面加载时间 < 2 秒
- 命令执行响应时间 < 500ms
- 支持同时管理 100+ 服务器

### 4.2 安全要求
- SSH 密钥认证支持
- 操作日志审计
- 敏感信息加密存储

### 4.3 可用性
- 7x24 小时运行
- 断线自动重连
- 操作确认机制

## 5. 数据模型

### 5.1 服务器 (Server)
```json
{
  "id": "string",
  "name": "string",
  "host": "string",
  "port": 22,
  "username": "string",
  "auth_type": "password|key",
  "status": "online|offline|unknown",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

### 5.2 硬件信息 (Hardware)
```json
{
  "server_id": "string",
  "cpu": {"model": "string", "cores": 8, "usage": 45.5},
  "memory": {"total": 16384, "used": 8192, "free": 8192},
  "disk": [{"mount": "/", "total": 100, "used": 50}],
  "gpu": [{"model": "RTX 3090", "memory": 24, "temp": 65}],
  "collected_at": "datetime"
}
```

### 5.3 命令执行记录 (CommandLog)
```json
{
  "id": "string",
  "command": "string",
  "servers": ["server_id1", "server_id2"],
  "output": "string",
  "status": "running|success|failed",
  "created_at": "datetime",
  "completed_at": "datetime"
}
```

## 6. 界面原型

### 6.1 布局
- 顶部导航栏
- 左侧菜单栏
- 主内容区域

### 6.2 配色方案
- 主色调：#1890ff
- 成功色：#52c41a
- 警告色：#faad14
- 错误色：#f5222d

## 7. 开发计划

### Phase 1: 基础框架
- 项目初始化
- 数据库设计
- 基础 API 开发

### Phase 2: 核心功能
- 服务器管理
- SSH 连接模块
- 硬件信息采集

### Phase 3: 高级功能
- 远程命令执行
- CUDA 部署
- 定时任务

### Phase 4: 优化完善
- 性能优化
- 安全加固
- 文档完善
