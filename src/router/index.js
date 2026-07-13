import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'home',
    meta: { title: '首页' },
    component: () => import('../views/Home.vue'),
  },
  {
    path: '/timer',
    name: 'timer',
    meta: { title: '计时器' },
    component: () => import('../views/Timer.vue'),
  },
  {
    path: '/vehicles',
    name: 'vehicles',
    meta: { title: '车辆列表' },
    component: () => import('../views/VehicleList.vue'),
  },
  {
    path: '/system',
    name: 'system',
    meta: { title: '系统管理' },
    component: () => import('../views/SystemManage.vue'),
  },
  {
    path: '/map',
    name: 'map',
    meta: { title: '地图' },
    component: () => import('../views/MapView.vue'),
  },
  {
    path: '/monitor',
    name: 'monitor',
    meta: { title: '车辆管控' },
    component: () => import('../views/DeviceMonitor.vue'),
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router
