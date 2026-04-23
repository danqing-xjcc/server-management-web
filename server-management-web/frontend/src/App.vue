<template>
  <div id="app">
    <div class="layout">
      <!-- 侧边栏 -->
      <aside class="sidebar">
        <div class="logo">
          <h2>🖥️ 服务器管理</h2>
        </div>
        <nav class="menu">
          <router-link to="/" class="menu-item">
            <span class="icon">📊</span>
            <span>仪表盘</span>
          </router-link>
          <router-link to="/servers" class="menu-item">
            <span class="icon">🖥️</span>
            <span>服务器列表</span>
          </router-link>
          <router-link to="/terminal" class="menu-item">
            <span class="icon">💻</span>
            <span>命令终端</span>
          </router-link>
          <router-link to="/cuda" class="menu-item">
            <span class="icon">⚡</span>
            <span>CUDA 部署</span>
          </router-link>
          <router-link to="/settings" class="menu-item">
            <span class="icon">⚙️</span>
            <span>系统设置</span>
          </router-link>
        </nav>
      </aside>

      <!-- 主内容区 -->
      <main class="main-content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup>
// 根组件
</script>

<style scoped>
.layout {
  display: flex;
  min-height: 100vh;
}

.sidebar {
  width: 240px;
  background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%);
  color: white;
  padding: 20px 0;
  position: fixed;
  height: 100vh;
  overflow-y: auto;
}

.logo {
  padding: 0 20px 30px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  margin-bottom: 20px;
}

.logo h2 {
  font-size: 18px;
  font-weight: 600;
  margin: 0;
}

.menu {
  display: flex;
  flex-direction: column;
}

.menu-item {
  display: flex;
  align-items: center;
  padding: 12px 20px;
  color: rgba(255, 255, 255, 0.7);
  text-decoration: none;
  transition: all 0.3s;
  cursor: pointer;
}

.menu-item:hover {
  background: rgba(255, 255, 255, 0.1);
  color: white;
}

.menu-item.router-link-active {
  background: rgba(24, 144, 255, 0.2);
  color: #1890ff;
  border-right: 3px solid #1890ff;
}

.icon {
  margin-right: 12px;
  font-size: 18px;
}

.main-content {
  flex: 1;
  margin-left: 240px;
  background: #f0f2f5;
  padding: 24px;
  min-height: 100vh;
}
</style>
