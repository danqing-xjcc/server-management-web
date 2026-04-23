<template>
  <div class="server-list">
    <div class="page-header flex-between mb-20">
      <h1 class="page-title">服务器列表</h1>
      <button class="btn btn-primary" @click="showAddModal = true">
        + 添加服务器
      </button>
    </div>

    <!-- 批量操作栏 -->
    <div v-if="selectedServers.length > 0" class="batch-actions card mb-20">
      <span class="selected-count">已选择 {{ selectedServers.length }} 台服务器</span>
      <div class="action-buttons">
        <button class="btn btn-sm btn-primary" @click="collectHardware">采集硬件信息</button>
        <button class="btn btn-sm btn-warning" @click="testConnection">测试连接</button>
        <button class="btn btn-sm btn-danger" @click="batchDelete">删除选中</button>
      </div>
    </div>

    <!-- 服务器表格 -->
    <div class="card">
      <table class="table">
        <thead>
          <tr>
            <th style="width: 50px;">
              <input type="checkbox" :checked="allSelected" @change="toggleAll" />
            </th>
            <th>名称</th>
            <th>地址</th>
            <th>端口</th>
            <th>状态</th>
            <th>CPU</th>
            <th>内存</th>
            <th>GPU</th>
            <th style="width: 200px;">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="server in servers" :key="server.id">
            <td>
              <input 
                type="checkbox" 
                :checked="selectedServers.includes(server.id)"
                @change="toggleSelect(server.id)"
              />
            </td>
            <td>
              <span class="server-name">{{ server.name }}</span>
            </td>
            <td>{{ server.host }}</td>
            <td>{{ server.port }}</td>
            <td>
              <span :class="['tag', getStatusTag(server.status)]">
                {{ getStatusText(server.status) }}
              </span>
            </td>
            <td>
              <span v-if="server.hardware?.cpu">
                {{ server.hardware.cpu.usage }}% ({{ server.hardware.cpu.cores }}核)
              </span>
              <span v-else>-</span>
            </td>
            <td>
              <span v-if="server.hardware?.memory">
                {{ server.hardware.memory.used }}/{{ server.hardware.memory.total }} MB
              </span>
              <span v-else>-</span>
            </td>
            <td>
              <span v-if="server.hardware?.gpu?.length">
                {{ server.hardware.gpu[0].model }}
              </span>
              <span v-else>-</span>
            </td>
            <td>
              <div class="action-buttons">
                <button class="btn btn-sm btn-default" @click="refreshHardware(server)">刷新</button>
                <button class="btn btn-sm btn-default" @click="editServer(server)">编辑</button>
                <button class="btn btn-sm btn-danger" @click="deleteServer(server)">删除</button>
              </div>
            </td>
          </tr>
          <tr v-if="servers.length === 0">
            <td colspan="9" class="text-center" style="padding: 40px; color: #999;">
              暂无服务器，请点击右上角添加
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 添加/编辑服务器模态框 -->
    <div v-if="showAddModal || showEditModal" class="modal-overlay" @click.self="closeModal">
      <div class="modal">
        <div class="modal-header">
          <h3>{{ showAddModal ? '添加服务器' : '编辑服务器' }}</h3>
          <button class="close-btn" @click="closeModal">×</button>
        </div>
        <div class="modal-body">
          <div class="form-group">
            <label class="form-label">服务器名称 *</label>
            <input v-model="formData.name" class="form-input" placeholder="例如：生产服务器 1" />
          </div>
          <div class="form-group">
            <label class="form-label">主机地址 *</label>
            <input v-model="formData.host" class="form-input" placeholder="例如：192.168.1.100" />
          </div>
          <div class="form-group">
            <label class="form-label">SSH 端口</label>
            <input v-model.number="formData.port" class="form-input" type="number" placeholder="22" />
          </div>
          <div class="form-group">
            <label class="form-label">用户名 *</label>
            <input v-model="formData.username" class="form-input" placeholder="root" />
          </div>
          <div class="form-group">
            <label class="form-label">密码</label>
            <input v-model="formData.password" class="form-input" type="password" placeholder="留空表示使用密钥认证" />
          </div>
          <div class="form-group">
            <label class="form-label">认证方式</label>
            <select v-model="formData.auth_type" class="form-input">
              <option value="password">密码认证</option>
              <option value="key">密钥认证</option>
            </select>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-default" @click="closeModal">取消</button>
          <button class="btn btn-primary" @click="submitForm" :disabled="submitting">
            {{ submitting ? '提交中...' : '确定' }}
          </button>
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
const showAddModal = ref(false)
const showEditModal = ref(false)
const submitting = ref(false)

const formData = ref({
  id: null,
  name: '',
  host: '',
  port: 22,
  username: 'root',
  password: '',
  auth_type: 'password'
})

// 计算是否全选
const allSelected = computed(() => {
  return servers.value.length > 0 && selectedServers.value.length === servers.value.length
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

// 切换全选
const toggleAll = () => {
  if (allSelected.value) {
    selectedServers.value = []
  } else {
    selectedServers.value = servers.value.map(s => s.id)
  }
}

// 切换单个选择
const toggleSelect = (id) => {
  const index = selectedServers.value.indexOf(id)
  if (index > -1) {
    selectedServers.value.splice(index, 1)
  } else {
    selectedServers.value.push(id)
  }
}

// 获取状态标签样式
const getStatusTag = (status) => {
  const map = {
    'online': 'tag-success',
    'offline': 'tag-error',
    'unknown': 'tag-warning'
  }
  return map[status] || 'tag-info'
}

// 获取状态文本
const getStatusText = (status) => {
  const map = {
    'online': '在线',
    'offline': '离线',
    'unknown': '未知'
  }
  return map[status] || status
}

// 刷新硬件信息
const refreshHardware = async (server) => {
  try {
    const res = await axios.get(`${API_BASE}/servers/${server.id}/hardware`)
    if (res.data.success) {
      server.hardware = res.data.data
    }
  } catch (error) {
    console.error('Refresh hardware failed:', error)
    alert('获取硬件信息失败')
  }
}

// 批量采集硬件
const collectHardware = async () => {
  for (const id of selectedServers.value) {
    const server = servers.value.find(s => s.id === id)
    if (server) {
      await refreshHardware(server)
    }
  }
  alert('硬件信息采集完成')
}

// 批量测试连接
const testConnection = async () => {
  for (const id of selectedServers.value) {
    try {
      await axios.post(`${API_BASE}/servers/${id}/connect`)
    } catch (error) {
      console.error(`Test connection failed for ${id}`)
    }
  }
  loadServers()
  alert('连接测试完成')
}

// 批量删除
const batchDelete = async () => {
  if (!confirm(`确定要删除选中的 ${selectedServers.value.length} 台服务器吗？`)) return
  
  for (const id of selectedServers.value) {
    try {
      await axios.delete(`${API_BASE}/servers/${id}`)
    } catch (error) {
      console.error(`Delete server ${id} failed`)
    }
  }
  selectedServers.value = []
  loadServers()
}

// 编辑服务器
const editServer = (server) => {
  formData.value = {
    id: server.id,
    name: server.name,
    host: server.host,
    port: server.port,
    username: server.username,
    password: '',
    auth_type: server.auth_type || 'password'
  }
  showEditModal.value = true
}

// 删除服务器
const deleteServer = async (server) => {
  if (!confirm(`确定要删除服务器 "${server.name}" 吗？`)) return
  
  try {
    await axios.delete(`${API_BASE}/servers/${server.id}`)
    loadServers()
  } catch (error) {
    console.error('Delete server failed:', error)
    alert('删除失败')
  }
}

// 关闭模态框
const closeModal = () => {
  showAddModal.value = false
  showEditModal.value = false
  formData.value = {
    id: null,
    name: '',
    host: '',
    port: 22,
    username: 'root',
    password: '',
    auth_type: 'password'
  }
}

// 提交表单
const submitForm = async () => {
  if (!formData.value.name || !formData.value.host || !formData.value.username) {
    alert('请填写必填字段')
    return
  }
  
  submitting.value = true
  
  try {
    if (showAddModal.value) {
      await axios.post(`${API_BASE}/servers`, formData.value)
    } else {
      await axios.put(`${API_BASE}/servers/${formData.value.id}`, formData.value)
    }
    
    closeModal()
    loadServers()
  } catch (error) {
    console.error('Submit form failed:', error)
    alert('操作失败')
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  loadServers()
})
</script>

<style scoped>
.page-title {
  font-size: 24px;
  font-weight: 600;
  color: #1f2937;
}

.batch-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.selected-count {
  font-weight: 500;
  color: #1890ff;
}

.action-buttons {
  display: flex;
  gap: 8px;
}

.server-name {
  font-weight: 500;
}

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal {
  background: white;
  border-radius: 8px;
  width: 500px;
  max-width: 90%;
  max-height: 90vh;
  overflow-y: auto;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  border-bottom: 1px solid #e8e8e8;
}

.modal-header h3 {
  margin: 0;
  font-size: 18px;
}

.close-btn {
  background: none;
  border: none;
  font-size: 24px;
  cursor: pointer;
  color: #999;
}

.close-btn:hover {
  color: #333;
}

.modal-body {
  padding: 20px;
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding: 16px 20px;
  border-top: 1px solid #e8e8e8;
}
</style>
