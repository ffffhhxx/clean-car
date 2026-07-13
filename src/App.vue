<template>
  <div class="app-layout">
    <NavSidebar />
    <div class="main-area">
      <HistoryTabs />
      <main class="content">
        <router-view v-slot="{ Component }">
          <transition name="page" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </main>
    </div>
  </div>
</template>

<script setup>
import { watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useHistoryStore } from './stores/history.js'
import NavSidebar from './components/NavSidebar.vue'
import HistoryTabs from './components/HistoryTabs.vue'

const router = useRouter()
const route = useRoute()
const store = useHistoryStore()

// 路由变化时自动记录到历史标签
watch(
  () => route.fullPath,
  (path) => {
    const title = route.meta?.title || path
    store.pushTab(path, title)
  },
  { immediate: true }
)
</script>

<style scoped>
.app-layout {
  display: flex;
  height: 100vh;
}

.main-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.content {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
}

/* 页面切换动画 */
.page-enter-active,
.page-leave-active {
  transition: opacity 0.18s ease, transform 0.18s ease;
}
.page-enter-from {
  opacity: 0;
  transform: translateY(6px);
}
.page-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
</style>
