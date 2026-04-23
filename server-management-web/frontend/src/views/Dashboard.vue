<template>
  <div class="dashboard">
    <h1 class="page-title">仪表盘</h1>
    
    <!-- 统计卡片 -->
    <div class="stats-grid grid grid-4 mb-20">
      <div class="card stat-card">
        <div class="stat-icon" style="background: #e6f7ff;">🖥️</div>
        <div class="stat-info">
          <div class="stat-value">{{ stats.servers?.total || 0 }}</div>
          <div class="stat-label">服务器总数</div>
        </div>
      </div>
      
      <div class="card stat-card">
        <div class="stat-icon" style="background: #f6ffed;">✅</div>
        <div class="stat-info">
          <div class="stat-value">{{ stats.servers?.online || 0 }}</div>
          <div class="stat-label">在线服务器</div>
        </div>
      </div>
      
      <div class="card stat-card">
        <div class="stat-icon" style="background: #fff2f0;">❌</div>
        <div class="stat-info">
          <div class="stat-value">{{ stats.servers?.offline || 0 }}</div>
          <div class="stat-label">离线服务器</div>
        </div>
      </div>
      
      <div class="card stat-card">
        <div class="stat-icon" style="background: #fffbe6;">⚡</div>
        <div class="stat-info">
          <div class="stat-value">{{ stats.recent_commands || 0 }}</div>
          <div class="stat-label">命令执行次数</div>
        </div>
      </div>
    </div>

    <!-- 图表区域 -->
    <div class="charts-grid grid grid-2 mb-20">
      <!-- CPU/内存使用率 -->
      <div class="card">
        <div class="card-title">资源使用率</div>
        <div ref="usageChart" class="chart"></div>
      </div>
      
      <!-- 状态分布饼图 -->
      <div class="card">
        <div class="card-title">服务器状态分布</div>
        <div ref="statusChart" class="chart"></div>
      </div>
    </div>

    <!-- 最近活动 -->
    <div class="card">
      <div class="card-title flex-between">
        <span>最近活动</span>
        <button class="btn btn-sm btn-default" @click="loadActivity">刷新</button>
      </div>
      <div class="activity-list">
        <div v-for="(item, index) in activities" :key="index" class="activity-item">
          <div class="activity-icon">
            <span v-if="item.type === 'command'">💻</span>
            <span v-else>🖥️</span>
          </div>
          <div class="activity-content">
            <div class="activity-desc">{{ item.description }}</div>
            <div class="activity-time">{{ formatTime(item.time) }}</div>
          </div>
          <div class="activity-status">
            <span :class="['tag', getTagClass(item.status)]">
              {{ getStatusText(item.status) }}
            </span>
          </div>
        </div>
        <div v-if="activities.length === 0" class="text-center" style="padding: 40px; color: #999;">
          暂无活动记录
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import * as echarts from 'echarts'
import axios from 'axios'

const stats = ref({})
const activities = ref([])
const usageChart = ref(null)
const statusChart = ref(null)

// API 基础 URL
const API_BASE = '/api'

// 加载统计数据
const loadStats = async () => {
  try {
    const res = await axios.get(`${API_BASE}/dashboard/stats`)
    if (res.data.success) {
      stats.value = res.data.data
      updateCharts()
    }
  } catch (error) {
    console.error('Load stats failed:', error)
  }
}

// 加载活动
const loadActivity = async () => {
  try {
    const res = await axios.get(`${API_BASE}/dashboard/activity`)
    if (res.data.success) {
      activities.value = res.data.data
    }
  } catch (error) {
    console.error('Load activity failed:', error)
  }
}

// 更新图表
const updateCharts = () => {
  // 使用率图表
  if (usageChart.value) {
    const chart = echarts.init(usageChart.value)
    chart.setOption({
      tooltip: {
        trigger: 'axis'
      },
      xAxis: {
        type: 'category',
        data: ['CPU', '内存']
      },
      yAxis: {
        type: 'value',
        max: 100,
        axisLabel: {
          formatter: '{value}%'
        }
      },
      series: [{
        data: [
          stats.value.avg_cpu_usage || 0,
          stats.value.avg_memory_usage || 0
        ],
        type: 'bar',
        itemStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: '#1890ff' },
            { offset: 1, color: '#69c0ff' }
          ])
        },
        label: {
          show: true,
          position: 'top',
          formatter: '{c}%'
        }
      }]
    })
  }

  // 状态分布饼图
  if (statusChart.value) {
    const chart = echarts.init(statusChart.value)
    chart.setOption({
      tooltip: {
        trigger: 'item'
      },
      legend: {
        orient: 'vertical',
        left: 'left'
      },
      series: [{
        type: 'pie',
        radius: '50%',
        data: [
          { value: stats.value.servers?.online || 0, name: '在线' },
          { value: stats.value.servers?.offline || 0, name: '离线' },
          { value: stats.value.servers?.unknown || 0, name: '未知' }
        ],
        emphasis: {
          itemStyle: {
            shadowBlur: 10,
            shadowOffsetX: 0,
            shadowColor: 'rgba(0, 0, 0, 0.5)'
          }
        },
        label: {
          formatter: '{b}: {c} ({d}%)'
        }
      }]
    })
  }
}

// 格式化时间
const formatTime = (timeStr) => {
  if (!timeStr) return ''
  const date = new Date(timeStr)
  return date.toLocaleString('zh-CN')
}

// 获取标签样式
const getTagClass = (status) => {
  const map = {
    'success': 'tag-success',
    'online': 'tag-success',
    'failed': 'tag-error',
    'offline': 'tag-error',
    'partial': 'tag-warning',
    'unknown': 'tag-info'
  }
  return map[status] || 'tag-info'
}

// 获取状态文本
const getStatusText = (status) => {
  const map = {
    'success': '成功',
    'online': '在线',
    'failed': '失败',
    'offline': '离线',
    'partial': '部分成功',
    'unknown': '未知'
  }
  return map[status] || status
}

onMounted(() => {
  loadStats()
  loadActivity()
  
  // 定时刷新
  const interval = setInterval(() => {
    loadStats()
  }, 30000)
  
  window.addEventListener('resize', () => {
    if (usageChart.value) echarts.getInstanceByDom(usageChart.value)?.resize()
    if (statusChart.value) echarts.getInstanceByDom(statusChart.value)?.resize()
  })
})
</script>

<style scoped>
.page-title {
  font-size: 24px;
  font-weight: 600;
  margin-bottom: 24px;
  color: #1f2937;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 16px;
}

.stat-icon {
  width: 60px;
  height: 60px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28px;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: #1f2937;
}

.stat-label {
  font-size: 14px;
  color: #666;
  margin-top: 4px;
}

.chart {
  height: 300px;
  width: 100%;
}

.activity-list {
  max-height: 400px;
  overflow-y: auto;
}

.activity-item {
  display: flex;
  align-items: flex-start;
  padding: 12px 0;
  border-bottom: 1px solid #f0f0f0;
}

.activity-item:last-child {
  border-bottom: none;
}

.activity-icon {
  font-size: 20px;
  margin-right: 12px;
}

.activity-content {
  flex: 1;
}

.activity-desc {
  font-size: 14px;
  color: #333;
  margin-bottom: 4px;
}

.activity-time {
  font-size: 12px;
  color: #999;
}

.activity-status {
  margin-left: 12px;
}
</style>
