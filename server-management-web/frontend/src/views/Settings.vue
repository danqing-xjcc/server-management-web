<template>
  <div class="settings-page">
    <h1 class="page-title">系统设置</h1>

    <div class="grid grid-2">
      <!-- SSH 配置 -->
      <div class="card">
        <div class="card-title">SSH 连接配置</div>
        <div class="form-group">
          <label class="form-label">默认端口</label>
          <input v-model.number="settings.ssh.port" class="form-input" type="number" />
        </div>
        <div class="form-group">
          <label class="form-label">连接超时 (秒)</label>
          <input v-model.number="settings.ssh.timeout" class="form-input" type="number" />
        </div>
        <div class="form-group">
          <label class="form-label">重试次数</label>
          <input v-model.number="settings.ssh.retry_times" class="form-input" type="number" />
        </div>
      </div>

      <!-- 告警阈值 -->
      <div class="card">
        <div class="card-title">告警阈值 (%)</div>
        <div class="form-group">
          <label class="form-label">CPU 使用率告警</label>
          <input v-model.number="settings.alerts.cpu_threshold" class="form-input" type="number" min="0" max="100" />
        </div>
        <div class="form-group">
          <label class="form-label">内存使用率告警</label>
          <input v-model.number="settings.alerts.memory_threshold" class="form-input" type="number" min="0" max="100" />
        </div>
        <div class="form-group">
          <label class="form-label">磁盘使用率告警</label>
          <input v-model.number="settings.alerts.disk_threshold" class="form-input" type="number" min="0" max="100" />
        </div>
      </div>

      <!-- 采集配置 -->
      <div class="card">
        <div class="card-title">数据采集配置</div>
        <div class="form-group">
          <label class="form-label">硬件信息采集间隔 (秒)</label>
          <input v-model.number="settings.collection.interval" class="form-input" type="number" min="10" />
          <p class="form-tip">建议不低于 30 秒，过于频繁可能影响服务器性能</p>
        </div>
      </div>

      <!-- 系统信息 -->
      <div class="card">
        <div class="card-title">系统信息</div>
        <div class="info-item">
          <span class="info-label">系统版本:</span>
          <span class="info-value">v1.0.0</span>
        </div>
        <div class="info-item">
          <span class="info-label">后端框架:</span>
          <span class="info-value">Flask + Python</span>
        </div>
        <div class="info-item">
          <span class="info-label">前端框架:</span>
          <span class="info-value">Vue 3 + Vite</span>
        </div>
        <div class="info-item">
          <span class="info-label">构建时间:</span>
          <span class="info-value">{{ buildTime }}</span>
        </div>
      </div>
    </div>

    <!-- 保存按钮 -->
    <div class="mt-20 text-right">
      <button class="btn btn-default mr-10" @click="resetSettings">重置</button>
      <button class="btn btn-primary" @click="saveSettings" :disabled="saving">
        {{ saving ? '保存中...' : '保存设置' }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'

const API_BASE = '/api'

const saving = ref(false)
const buildTime = ref(new Date().toLocaleString('zh-CN'))

// 默认设置
const defaultSettings = {
  ssh: {
    port: 22,
    timeout: 10,
    retry_times: 3
  },
  alerts: {
    cpu_threshold: 80,
    memory_threshold: 80,
    disk_threshold: 90
  },
  collection: {
    interval: 60
  }
}

const settings = ref(JSON.parse(JSON.stringify(defaultSettings)))

// 加载设置
const loadSettings = async () => {
  try {
    const res = await axios.get(`${API_BASE}/settings`)
    if (res.data.success) {
      settings.value = res.data.data
    }
  } catch (error) {
    console.error('Load settings failed:', error)
  }
}

// 保存设置
const saveSettings = async () => {
  saving.value = true
  
  try {
    const res = await axios.put(`${API_BASE}/settings`, settings.value)
    if (res.data.success) {
      alert('设置保存成功')
    }
  } catch (error) {
    console.error('Save settings failed:', error)
    alert('保存失败')
  } finally {
    saving.value = false
  }
}

// 重置设置
const resetSettings = () => {
  if (confirm('确定要重置为默认设置吗？')) {
    settings.value = JSON.parse(JSON.stringify(defaultSettings))
  }
}

onMounted(() => {
  loadSettings()
})
</script>

<style scoped>
.page-title {
  font-size: 24px;
  font-weight: 600;
  margin-bottom: 24px;
  color: #1f2937;
}

.form-tip {
  font-size: 12px;
  color: #999;
  margin-top: 4px;
}

.info-item {
  display: flex;
  justify-content: space-between;
  padding: 12px 0;
  border-bottom: 1px solid #f0f0f0;
}

.info-item:last-child {
  border-bottom: none;
}

.info-label {
  color: #666;
}

.info-value {
  font-weight: 500;
  color: #333;
}

.mr-10 {
  margin-right: 10px;
}
</style>
