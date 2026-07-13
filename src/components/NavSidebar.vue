<template>
  <aside class="sidebar">
    <div class="logo">⚡ Demo</div>

    <nav class="nav">
      <router-link
        v-for="item in menuItems"
        :key="item.path"
        :to="item.path"
        class="nav-item"
        :class="{ active: isActive(item.path) }"
      >
        <span class="nav-icon">{{ item.icon }}</span>
        <span class="nav-label">{{ item.label }}</span>
        <span class="nav-dot" v-if="isActive(item.path)"></span>
      </router-link>
    </nav>

    <div class="sidebar-footer">
      <span class="version">v1.0</span>
    </div>
  </aside>
</template>

<script setup>
import { useRoute } from 'vue-router'

const route = useRoute()

const menuItems = [
  { path: '/', label: '首页', icon: '🏠' },
  { path: '/vehicles', label: '车辆列表', icon: '🚗' },
  { path: '/monitor', label: '车辆管控', icon: '📡' },
  { path: '/system', label: '系统管理', icon: '⚙' },
  { path: '/timer', label: '计时器', icon: '⏱' },
  { path: '/map', label: '地图', icon: '📍' },
]

function isActive(path) {
  if (path === '/') return route.path === '/'
  return route.path.startsWith(path)
}
</script>

<style scoped>
.sidebar {
  width: 200px;
  min-width: 200px;
  height: 100vh;
  background: var(--bg-sidebar);
  border-right: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  user-select: none;
}

.logo {
  padding: 20px 20px 28px;
  font-size: 1.15rem;
  font-weight: 700;
  letter-spacing: 1px;
  color: var(--text-primary);
}

.nav {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 0 10px;
}

.nav-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  border-radius: 8px;
  color: var(--text-secondary);
  text-decoration: none;
  transition: all 0.2s ease;
  font-size: 0.93rem;
}

.nav-item:hover {
  color: var(--text-primary);
  background: var(--bg-hover);
}

.nav-item.active {
  color: #fff;
  background: rgba(91, 141, 239, 0.12);
}

.nav-dot {
  position: absolute;
  right: 10px;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--accent);
  box-shadow: 0 0 8px var(--accent-glow);
}

.nav-icon { font-size: 1.1rem; }
.nav-label { font-weight: 500; }

.sidebar-footer {
  padding: 14px 20px;
  border-top: 1px solid var(--border);
}
.version {
  font-size: 0.78rem;
  color: var(--text-muted);
}
</style>
