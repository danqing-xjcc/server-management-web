<template>
  <div class="terminal-page">
    <h1 class="page-title">命令终端</h1>

    <div class="grid grid-2 mb-20">
      <!-- 服务器选择 -->
      <div class="card">
        <div class="card-title">选择服务器</div>
        <div class="server-selector">
          <div v-for="server in servers" :key="server.id" class="server-option">
            <label>
              <input 
                type="checkbox" 
                :checked="selectedServers.includes(server.id)"
                @change="toggleServer(server.id)"
              />
              <span :class="['server-status', server.status]"></span>
              {{ server.name }} ({{ server.host }})
            </label>
          </div>
          <div v-if="servers.length === 0" class="text-center" style="padding: 20px; color: #999;">
            暂无服务器，请先在服务器列表中添加
          </div>
        </div>
      </div>

      <!-- 命令模板 -->
      <div class="card">
        <div class="card-title">命令模板</div>
        <div class="template-list">
          <button 
            v-for="(tpl, index) in templates" 
            :key="index"
            class="btn btn-sm btn-default template-btn"
            @click="useTemplate(tpl.command)"
          >
            {{ tpl.name }}
          </button>
        </div>
        <div class="mt-20">
          <label class="form-label">自定义命令</label>
          <textarea 
            v-model="command" 
            class="form-input" 
            rows="3"
            placeholder="输入要执行的命令..."
          ></textarea>
        </div>
        <button 
          class="btn btn-primary mt-10" 
          @click="executeCommand"
          :disabled="!canExecute"
        >
          执行命令
        </button>
      </div>
    </div>

    <!-- 输出区域 -->
    <div class="card output-card">
      <div class="card-title flex-between">
        <span>执行结果</span>
        <button class="btn btn-sm btn-default" @click="clearOutput">清空</button>
      </div>
      <div class="output-container">
        <div v-for="(output, idx) in outputs" :key="idx" class="output-item">
          <div class="output-header">
            <span class="output-server">{{ output.serverName }}</span>
            <span :class="['tag', output.success ? 'tag-success' : 'tag-error']">
              {{ output.success ? '成功' : '失败' }}
            </span>
          </div>
          <pre class="output-content">{{ output.content }}</pre>
        </div>
        <div v-if="outputs.length === 0" class="text-center" style="padding: 40px; color: #999;">
          暂无输出，执行命令后将在此显示结果
        </div>
      </div>
    </div>

    <!-- 执行历史 -->
    <div class="card mt-20">
      <div class="card-title flex-between">
        <span>执行历史</span>
        <button class="btn btn-sm btn-default" @click="loadHistory">刷新</button>
      </div>
      <div class="history-list">
        <div v-for="item in history" :key="item.id" class="history-item">
          <div class="history-command">{{ item.command }}</div>
          <div class="history-meta">
            <span>{{ formatTime(item.created_at) }}</span>
            <span>{{ item.results?.length || 0 }} 台服务器</span>
          </div>
        </div>
        <div v-if="history.length === 0" class="text-center" style="padding: 20px; color: #999;">
          暂无历史记录
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import axios from 'axios'

const API_BASE = '/api'

const servers = ref([])
const selectedServers = ref([])
const command = ref('')
const outputs = ref([])
const history = ref([])

// 常用命令模板
const templates = [
  { name: '查看 CPU', command: 'lscpu | head -20' },
  { name: '查看内存', command: 'free -h' },
  { name: '查看磁盘', command: 'df -h' },
  { name: '查看 GPU', command: 'nvidia-smi' },
  { name: '查看负载', command: 'uptime' },
  { name: '查看进程', command: 'ps aux | head -20' },
  { name: '网络信息', command: 'ip addr show' },
  { name: '系统版本', command: 'cat /etc/os-release' }
]

// 是否可以执行
const canExecute = computed(() => {
  return selectedServers.value.length > 0 && command.value.trim()
})

// 加载服务器列表
const loadServers = async () => {
  try {
    const res = await axios.get(`${API_BASE}/servers`)
    if (res.data.success) {
      servers.value = res.data.data
    }
  } catch (error) {
    console.error('Load servers failed:', error)
  }
}

// 切换服务器选择
const toggleServer = (id) => {
  const index = selectedServers.value.indexOf(id)
  if (index > -1) {
    selectedServers.value.splice(index, 1)
  } else {
    selectedServers.value.push(id)
  }
}

// 使用模板
const useTemplate = (cmd) => {
  command.value = cmd
}

// 执行命令
const executeCommand = async () => {
  if (!canExecute.value) return

  outputs.value = []
  
  try {
    const res = await axios.post(`${API_BASE}/commands/execute`, {
      command: command.value,
      server_ids: selectedServers.value
    })
    
    if (res.data.success) {
      const results = res.data.data.results
      for (const r of results) {
        outputs.value.push({
          serverName: r.server_name,
          success: r.success,
          content: r.output || r.error
        })
      }
      
      // 刷新历史
      loadHistory()
    }
  } catch (error) {
    console.error('Execute command failed:', error)
    outputs.value.push({
      serverName: '系统',
      success: false,
      content: '执行失败：' + error.message
    })
  }
}

// 清空输出
const clearOutput = () => {
  outputs.value = []
}

// 加载历史
const loadHistory = async () => {
  try {
    const res = await axios.get(`${API_BASE}/commands/history?limit=10`)
    if (res.data.success) {
      history.value = res.data.data.reverse()
    }
  } catch (error) {
    console.error('Load history failed:', error)
  }
}

// 格式化时间
const formatTime = (timeStr) => {
  if (!timeStr) return ''
  const date = new Date(timeStr)
  return date.toLocaleString('zh-CN')
}

onMounted(() => {
  loadServers()
  loadHistory()
})
</script>

<style scoped>
.page-title {
  font-size: 24px;
  font-weight: 600;
  margin-bottom: 24px;
  color: #1f2937;
}

.server-selector {
  max-height: 200px;
  overflow-y: auto;
}

.server-option {
  padding: 8px 0;
}

.server-option label {
  display: flex;
  align-items: center;
  cursor: pointer;
}

.server-option input {
  margin-right: 8px;
}

.server-status {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 8px;
}

.server-status.online {
  background: #52c41a;
}

.server-status.offline {
  background: #f5222d;
}

.server-status.unknown {
  background: #faad14;
}

.template-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.template-btn {
  min-width: 100px;
}

.output-card {
  min-height: 300px;
}

.output-container {
  max-height: 400px;
  overflow-y: auto;
  background: #1e1e1e;
  border-radius: 6px;
  padding: 16px;
}

.output-item {
  margin-bottom: 16px;
  padding-bottom: 16px;
  border-bottom: 1px solid #333;
}

.output-item:last-child {
  border-bottom: none;
}

.output-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.output-server {
  font-weight: 600;
  color: #1890ff;
}

.output-content {
  background: #2d2d2d;
  color: #f8f8f2;
  padding: 12px;
  border-radius: 4px;
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 13px;
  line-height: 1.5;
  white-space: pre-wrap;
  word-break: break-all;
  overflow-x: auto;
}

.history-list {
  max-height: 300px;
  overflow-y: auto;
}

.history-item {
  padding: 12px 0;
  border-bottom: 1px solid #f0f0f0;
}

.history-item:last-child {
  border-bottom: none;
}

.history-command {
  font-family: monospace;
  background: #f5f5f5;
  padding: 8px 12px;
  border-radius: 4px;
  margin-bottom: 8px;
  font-size: 13px;
}

.history-meta {
  font-size: 12px;
  color: #999;
  display: flex;
  gap: 16px;
}
</style>
