<template>
  <div class="cuda-deploy">
    <h1 class="page-title">CUDA 驱动安装</h1>

    <div class="grid grid-2 mb-20">
      <!-- 版本选择 -->
      <div class="card">
        <div class="card-title">选择 CUDA 版本</div>
        <div class="version-list">
          <div 
            v-for="v in versions" 
            :key="v.cuda"
            :class="['version-item', { selected: selectedVersion === v.cuda }]"
            @click="selectedVersion = v.cuda"
          >
            <div class="version-info">
              <span class="version-name">CUDA {{ v.cuda }}</span>
              <span v-if="v.recommended" class="tag tag-success">推荐</span>
            </div>
            <div class="version-driver">
              驱动要求：{{ v.driver }}
            </div>
          </div>
        </div>
      </div>

      <!-- 服务器选择 -->
      <div class="card">
        <div class="card-title">选择目标服务器</div>
        <div class="server-selector">
          <div v-for="server in gpuServers" :key="server.id" class="server-option">
            <label>
              <input 
                type="checkbox" 
                :checked="selectedServers.includes(server.id)"
                @change="toggleServer(server.id)"
              />
              <span :class="['server-status', server.status]"></span>
              {{ server.name }}
              <span v-if="server.hardware?.gpu?.length" class="gpu-info">
                ({{ server.hardware.gpu[0].model }})
              </span>
            </label>
          </div>
          <div v-if="gpuServers.length === 0" class="text-center" style="padding: 20px; color: #999;">
            暂无可用服务器
          </div>
        </div>
      </div>
    </div>

    <!-- 安装按钮 -->
    <div class="card mb-20">
      <div class="flex-between">
        <div>
          <strong>已选择：</strong>
          <span>{{ selectedServers.length }} 台服务器</span>
          <span v-if="selectedVersion" style="margin-left: 20px;">
            <strong>CUDA 版本：</strong>{{ selectedVersion }}
          </span>
        </div>
        <button 
          class="btn btn-primary btn-lg" 
          @click="startInstall"
          :disabled="!canInstall"
        >
          开始安装
        </button>
      </div>
    </div>

    <!-- 安装进度 -->
    <div v-if="currentTask" class="card mb-20">
      <div class="card-title flex-between">
        <span>安装进度</span>
        <span :class="['tag', getTaskTag(currentTask.status)]">
          {{ getStatusText(currentTask.status) }}
        </span>
      </div>
      <div class="progress mb-10">
        <div 
          class="progress-bar" 
          :style="{ width: currentTask.progress + '%' }"
          :class="getProgressClass(currentTask.progress)"
        ></div>
      </div>
      <div class="text-right">{{ currentTask.progress }}%</div>
    </div>

    <!-- 安装日志 -->
    <div v-if="logs.length > 0" class="card">
      <div class="card-title flex-between">
        <span>安装日志</span>
        <button class="btn btn-sm btn-default" @click="logs = []">清空</button>
      </div>
      <div class="log-container">
        <div v-for="(log, index) in logs" :key="index" class="log-line">
          {{ log }}
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import axios from 'axios'

const API_BASE = '/api'

const versions = ref([])
const servers = ref([])
const selectedVersion = ref('')
const selectedServers = ref([])
const currentTask = ref(null)
const logs = ref([])

// 筛选有 GPU 的服务器
const gpuServers = computed(() => {
  return servers.value.filter(s => s.status === 'online')
})

// 是否可以安装
const canInstall = computed(() => {
  return selectedVersion.value && selectedServers.value.length > 0
})

// 加载 CUDA 版本
const loadVersions = async () => {
  try {
    const res = await axios.get(`${API_BASE}/cuda/versions`)
    if (res.data.success) {
      versions.value = res.data.data
      // 默认选择推荐版本
      const recommended = versions.value.find(v => v.recommended)
      if (recommended) {
        selectedVersion.value = recommended.cuda
      }
    }
  } catch (error) {
    console.error('Load versions failed:', error)
  }
}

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

// 获取任务标签样式
const getTaskTag = (status) => {
  const map = {
    'pending': 'tag-warning',
    'running': 'tag-info',
    'completed': 'tag-success',
    'failed': 'tag-error'
  }
  return map[status] || 'tag-info'
}

// 获取状态文本
const getStatusText = (status) => {
  const map = {
    'pending': '等待中',
    'running': '进行中',
    'completed': '已完成',
    'failed': '失败'
  }
  return map[status] || status
}

// 获取进度条样式
const getProgressClass = (progress) => {
  if (progress >= 100) return 'success'
  if (progress >= 50) return 'warning'
  return ''
}

// 开始安装
const startInstall = async () => {
  if (!canInstall.value) return
  
  if (!confirm(`确定要在 ${selectedServers.value.length} 台服务器上安装 CUDA ${selectedVersion.value} 吗？`)) {
    return
  }

  try {
    const res = await axios.post(`${API_BASE}/cuda/install`, {
      version: selectedVersion.value,
      server_ids: selectedServers.value
    })
    
    if (res.data.success) {
      currentTask.value = {
        id: res.data.data.task_id,
        status: 'pending',
        progress: 0
      }
      logs.value = []
      
      // 轮询任务状态
      pollTaskStatus()
    }
  } catch (error) {
    console.error('Start install failed:', error)
    alert('启动安装失败')
  }
}

// 轮询任务状态
const pollTaskStatus = async () => {
  if (!currentTask.value) return
  
  const poll = async () => {
    try {
      const [statusRes, logsRes] = await Promise.all([
        axios.get(`${API_BASE}/cuda/status/${currentTask.value.id}`),
        axios.get(`${API_BASE}/cuda/logs/${currentTask.value.id}`)
      ])
      
      if (statusRes.data.success) {
        currentTask.value = {
          ...currentTask.value,
          ...statusRes.data.data
        }
      }
      
      if (logsRes.data.success) {
        logs.value = logsRes.data.data.logs
      }
      
      // 如果任务未完成，继续轮询
      if (currentTask.value.status !== 'completed' && currentTask.value.status !== 'failed') {
        setTimeout(poll, 2000)
      }
    } catch (error) {
      console.error('Poll status failed:', error)
    }
  }
  
  poll()
}

onMounted(() => {
  loadVersions()
  loadServers()
})
</script>

<style scoped>
.page-title {
  font-size: 24px;
  font-weight: 600;
  margin-bottom: 24px;
  color: #1f2937;
}

.version-list {
  max-height: 300px;
  overflow-y: auto;
}

.version-item {
  padding: 12px;
  border: 2px solid #e8e8e8;
  border-radius: 6px;
  margin-bottom: 12px;
  cursor: pointer;
  transition: all 0.3s;
}

.version-item:hover {
  border-color: #1890ff;
}

.version-item.selected {
  border-color: #1890ff;
  background: #e6f7ff;
}

.version-info {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.version-name {
  font-weight: 600;
  font-size: 16px;
}

.version-driver {
  font-size: 13px;
  color: #666;
}

.server-selector {
  max-height: 300px;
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

.gpu-info {
  font-size: 12px;
  color: #999;
  margin-left: 8px;
}

.log-container {
  background: #1e1e1e;
  color: #f8f8f2;
  padding: 16px;
  border-radius: 6px;
  max-height: 400px;
  overflow-y: auto;
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 13px;
  line-height: 1.8;
}

.log-line {
  white-space: pre-wrap;
  word-break: break-all;
}
</style>
