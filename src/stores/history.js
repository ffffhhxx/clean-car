import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useHistoryStore = defineStore('history', () => {
  const tabs = ref([])
  let idCounter = 0

  /** 打开一个页面时调用，记录到历史标签 */
  function pushTab(path, title) {
    // 移除已存在的同路径标签
    const existIdx = tabs.value.findIndex(t => t.path === path)
    if (existIdx !== -1) {
      tabs.value.splice(existIdx, 1)
    }
    // 插入到最前面
    tabs.value.unshift({ id: ++idCounter, path, title })
    // 最多保留 12 个
    if (tabs.value.length > 12) {
      tabs.value.pop()
    }
  }

  /** 关闭某个标签 */
  function removeTab(id) {
    tabs.value = tabs.value.filter(t => t.id !== id)
  }

  /** 关闭指定路径的标签（切换页面时可选） */
  function removeByPath(path) {
    tabs.value = tabs.value.filter(t => t.path !== path)
  }

  return { tabs, pushTab, removeTab, removeByPath }
})
