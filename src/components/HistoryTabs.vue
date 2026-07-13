<template>
  <div class="history-bar" v-if="store.tabs.length > 0">
    <div class="tabs-scroll">
      <div
        v-for="tab in store.tabs"
        :key="tab.id"
        class="tab-chip"
        :class="{ current: tab.path === currentPath }"
        @click="navigateTo(tab.path)"
      >
        <span class="tab-title">{{ tab.title }}</span>
        <button class="tab-close" @click.stop="store.removeTab(tab.id)" title="关闭">×</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { useRouter, useRoute } from 'vue-router'
import { useHistoryStore } from '../stores/history.js'

const store = useHistoryStore()
const router = useRouter()
const route = useRoute()

const currentPath = route.path

function navigateTo(path) {
  router.push(path)
}
</script>

<style scoped>
.history-bar {
  height: 42px;
  min-height: 42px;
  background: var(--bg-sidebar);
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  padding: 0 12px;
}

.tabs-scroll {
  display: flex;
  gap: 6px;
  overflow-x: auto;
  flex: 1;
  padding: 4px 0;
}

.tab-chip {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 5px 10px;
  border-radius: 6px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  cursor: pointer;
  white-space: nowrap;
  font-size: 0.82rem;
  color: var(--text-secondary);
  transition: all 0.2s ease;
  flex-shrink: 0;
}

.tab-chip:hover {
  border-color: #555;
  color: var(--text-primary);
}

.tab-chip.current {
  border-color: var(--accent);
  color: #fff;
  background: rgba(91, 141, 239, 0.1);
}

.tab-close {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  border: none;
  background: transparent;
  color: var(--text-muted);
  cursor: pointer;
  font-size: 1rem;
  line-height: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.15s ease;
}
.tab-close:hover {
  background: rgba(224, 85, 85, 0.25);
  color: var(--danger);
}
</style>
