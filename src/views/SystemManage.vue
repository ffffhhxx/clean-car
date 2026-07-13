<template>
  <div class="system-page">
    <!-- 子模块标签切换 -->
    <div class="sub-tabs">
      <button
        v-for="tab in subTabs"
        :key="tab.key"
        class="sub-tab"
        :class="{ active: activeTab === tab.key }"
        @click="activeTab = tab.key"
      >
        {{ tab.icon }} {{ tab.label }}
      </button>
    </div>

    <!-- 账号管理 -->
    <div class="tab-content" v-if="activeTab === 'account'">
      <div class="toolbar">
        <button class="btn-primary" @click="openAccountDialog()">+ 新增账号</button>
        <div class="search-box">
          <input v-model="accountSearch" placeholder="搜索账号..." class="search-input" />
        </div>
      </div>
      <table class="data-table">
        <thead>
          <tr>
            <th>账号</th>
            <th>姓名</th>
            <th>角色</th>
            <th>状态</th>
            <th>创建时间</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="a in filteredAccounts" :key="a.id">
            <td>{{ a.username }}</td>
            <td>{{ a.name }}</td>
            <td><span class="badge">{{ a.role }}</span></td>
            <td><span class="status-dot" :class="a.status"></span> {{ a.status === 'active' ? '启用' : '禁用' }}</td>
            <td>{{ a.createdAt }}</td>
            <td>
              <button class="btn-link" @click="openAccountDialog(a)">编辑</button>
              <button class="btn-link danger" @click="deleteAccount(a.id)">删除</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 角色管理 -->
    <div class="tab-content" v-if="activeTab === 'role'">
      <div class="toolbar">
        <button class="btn-primary" @click="openRoleDialog()">+ 新增角色</button>
      </div>
      <table class="data-table">
        <thead>
          <tr>
            <th>角色名称</th>
            <th>描述</th>
            <th>权限数</th>
            <th>创建时间</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in roles" :key="r.id">
            <td><span class="badge role-badge">{{ r.name }}</span></td>
            <td>{{ r.desc }}</td>
            <td>{{ r.permissionCount }}</td>
            <td>{{ r.createdAt }}</td>
            <td>
              <button class="btn-link" @click="openRoleDialog(r)">编辑</button>
              <button class="btn-link danger" @click="deleteRole(r.id)">删除</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 导航管理 -->
    <div class="tab-content" v-if="activeTab === 'nav'">
      <div class="toolbar">
        <button class="btn-primary" @click="openNavDialog()">+ 新增导航</button>
      </div>
      <div class="nav-tree">
        <div v-for="nav in navItems" :key="nav.id" class="nav-tree-item" :style="{ paddingLeft: (nav.level * 24 + 12) + 'px' }">
          <span class="nav-tree-icon">{{ nav.children ? '📁' : '📄' }}</span>
          <span class="nav-tree-label">{{ nav.label }}</span>
          <span class="nav-tree-path">{{ nav.path }}</span>
          <span class="nav-tree-icon-text">{{ nav.icon }}</span>
          <div class="nav-tree-actions">
            <button class="btn-link" @click="openNavDialog(nav)">编辑</button>
            <button class="btn-link danger" @click="deleteNav(nav.id)">删除</button>
          </div>
          <!-- 子级 -->
          <template v-if="nav.children">
            <div v-for="child in nav.children" :key="child.id" class="nav-tree-item" :style="{ paddingLeft: ((nav.level + 2) * 24 + 12) + 'px' }">
              <span class="nav-tree-icon">📄</span>
              <span class="nav-tree-label">{{ child.label }}</span>
              <span class="nav-tree-path">{{ child.path }}</span>
              <span class="nav-tree-icon-text">{{ child.icon }}</span>
              <div class="nav-tree-actions">
                <button class="btn-link" @click="openNavDialog(child)">编辑</button>
                <button class="btn-link danger" @click="deleteNav(child.id)">删除</button>
              </div>
            </div>
          </template>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

const activeTab = ref('account')

const subTabs = [
  { key: 'account', label: '账号管理', icon: '👤' },
  { key: 'role', label: '角色管理', icon: '🛡' },
  { key: 'nav', label: '导航管理', icon: '🧭' },
]

// ===== 模拟数据 =====
const accounts = ref([
  { id: 1, username: 'admin', name: '系统管理员', role: '超级管理员', status: 'active', createdAt: '2025-01-10' },
  { id: 2, username: 'zhangsan', name: '张三', role: '运营人员', status: 'active', createdAt: '2025-03-15' },
  { id: 3, username: 'lisi', name: '李四', role: '普通用户', status: 'active', createdAt: '2025-06-20' },
  { id: 4, username: 'wangwu', name: '王五', role: '普通用户', status: 'disabled', createdAt: '2025-09-01' },
])

const roles = ref([
  { id: 1, name: '超级管理员', desc: '拥有所有权限', permissionCount: 48, createdAt: '2025-01-01' },
  { id: 2, name: '运营人员', desc: '查看和编辑车辆数据', permissionCount: 26, createdAt: '2025-01-01' },
  { id: 3, name: '普通用户', desc: '仅查看权限', permissionCount: 12, createdAt: '2025-01-01' },
])

const navItems = ref([
  { id: 1, label: '首页', path: '/', icon: '🏠', level: 0 },
  { id: 2, label: '计时器', path: '/timer', icon: '⏱', level: 0 },
  { id: 3, label: '车辆管理', path: '', icon: '', level: 0, children: [
    { id: 31, label: '车辆列表', path: '/vehicles', icon: '🚗', level: 1 },
    { id: 32, label: '车辆详情', path: '/vehicles/detail', icon: '📋', level: 1 },
  ]},
  { id: 4, label: '系统管理', path: '', icon: '', level: 0, children: [
    { id: 41, label: '账号管理', path: '/system', icon: '👤', level: 1 },
    { id: 42, label: '角色管理', path: '/system', icon: '🛡', level: 1 },
    { id: 43, label: '导航管理', path: '/system', icon: '🧭', level: 1 },
  ]},
])

const accountSearch = ref('')
const filteredAccounts = computed(() => {
  const kw = accountSearch.value.toLowerCase()
  return accounts.value.filter(a =>
    a.username.toLowerCase().includes(kw) || a.name.includes(kw)
  )
})

// ===== 占位方法 =====
function openAccountDialog(record) { alert(record ? `编辑账号：${record.username}` : '新增账号（功能待实现）') }
function deleteAccount(id) { if (confirm('确定删除该账号？')) { accounts.value = accounts.value.filter(a => a.id !== id) } }
function openRoleDialog(record) { alert(record ? `编辑角色：${record.name}` : '新增角色（功能待实现）') }
function deleteRole(id) { if (confirm('确定删除该角色？')) { roles.value = roles.value.filter(r => r.id !== id) } }
function openNavDialog(record) { alert(record ? `编辑导航：${record.label}` : '新增导航（功能待实现）') }
function deleteNav(id) {
  if (confirm('确定删除该导航？')) {
    // 简单删除逻辑：同时清除子级引用
    navItems.value = navItems.value.filter(n => n.id !== id)
    navItems.value.forEach(n => {
      if (n.children) n.children = n.children.filter(c => c.id !== id)
    })
  }
}
</script>

<style scoped>
.system-page {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.sub-tabs {
  display: flex;
  gap: 6px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border);
}
.sub-tab {
  padding: 8px 20px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: transparent;
  color: var(--text-secondary);
  cursor: pointer;
  font-size: 0.9rem;
  transition: all 0.2s ease;
}
.sub-tab:hover {
  background: var(--bg-hover);
  color: var(--text-primary);
}
.sub-tab.active {
  background: rgba(91, 141, 239, 0.12);
  border-color: var(--accent);
  color: #fff;
}

.toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}
.btn-primary {
  padding: 8px 18px;
  border: none;
  border-radius: 6px;
  background: var(--accent);
  color: #fff;
  cursor: pointer;
  font-size: 0.85rem;
  transition: all 0.2s ease;
}
.btn-primary:hover { filter: brightness(1.15); }

.search-box { flex: 1; max-width: 240px; }
.search-input {
  width: 100%;
  padding: 8px 12px;
  border: 1px solid var(--border);
  border-radius: 6px;
  background: var(--bg-card);
  color: var(--text-primary);
  font-size: 0.85rem;
  outline: none;
}
.search-input:focus { border-color: var(--accent); }
.search-input::placeholder { color: var(--text-muted); }

/* 表格 */
.data-table {
  width: 100%;
  border-collapse: collapse;
}
.data-table th {
  text-align: left;
  padding: 10px 14px;
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.5px;
  border-bottom: 1px solid var(--border);
}
.data-table td {
  padding: 12px 14px;
  font-size: 0.9rem;
  border-bottom: 1px solid var(--border);
}
.data-table tbody tr:hover { background: var(--bg-hover); }

.badge {
  padding: 2px 10px;
  border-radius: 10px;
  font-size: 0.78rem;
  background: rgba(91, 141, 239, 0.15);
  color: var(--accent);
}
.role-badge {
  background: rgba(200, 150, 80, 0.15);
  color: #c89650;
}
.status-dot {
  display: inline-block;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  margin-right: 6px;
}
.status-dot.active { background: #48c78e; box-shadow: 0 0 5px rgba(72, 199, 142, 0.5); }
.status-dot.disabled { background: #666; }

.btn-link {
  border: none;
  background: none;
  color: var(--accent);
  cursor: pointer;
  font-size: 0.82rem;
  padding: 2px 8px;
  border-radius: 4px;
  transition: all 0.15s ease;
}
.btn-link:hover { background: rgba(91, 141, 239, 0.1); }
.btn-link.danger { color: var(--danger); }
.btn-link.danger:hover { background: rgba(224, 85, 85, 0.1); }

/* 导航树 */
.nav-tree {
  display: flex;
  flex-direction: column;
}
.nav-tree-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  border-radius: 6px;
  transition: background 0.15s ease;
}
.nav-tree-item:hover { background: var(--bg-hover); }
.nav-tree-label { font-weight: 500; }
.nav-tree-path { color: var(--text-muted); font-size: 0.82rem; font-family: monospace; }
.nav-tree-icon-text { font-size: 0.9rem; }
.nav-tree-actions { margin-left: auto; display: flex; gap: 4px; }
</style>
