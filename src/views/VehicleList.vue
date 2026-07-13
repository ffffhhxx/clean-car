<template>
  <div class="vehicle-page">
    <!-- 左列：公司列表 -->
    <div class="panel company-panel">
      <div class="panel-header">
        <h3>🏢 公司列表</h3>
        <span class="count">{{ filteredGroups.length }} 家</span>
      </div>
      <div class="search-box">
        <input v-model="companySearch" placeholder="搜索公司..." class="search-input" />
      </div>
      <div class="loading" v-if="loading">加载中...</div>
      <ul class="list" v-else>
        <li
          v-for="g in filteredGroups"
          :key="g.groupId"
          class="list-item"
          :class="{ selected: selectedGroup?.groupId === g.groupId }"
          @click="selectGroup(g)"
        >
          <span class="item-name">{{ g.name }}</span>
          <span class="item-sub">{{ g.devices.length }} 台设备</span>
        </li>
      </ul>
      <div class="empty" v-if="!loading && filteredGroups.length === 0">无匹配公司</div>
    </div>

    <!-- 中列：车辆列表 -->
    <div class="panel vehicle-panel">
      <div class="panel-header">
        <h3>🚛 车辆列表</h3>
        <span class="count" v-if="selectedGroup">{{ filteredVehicles.length }} 辆</span>
      </div>
      <div class="search-box">
        <input v-model="vehicleSearch" placeholder="搜索设备号..." class="search-input" />
      </div>
      <ul class="list" v-if="selectedGroup">
        <li
          v-for="v in filteredVehicles"
          :key="v.deviceId"
          class="list-item"
          :class="{ selected: selectedVehicle?.deviceId === v.deviceId }"
          @click="focusVehicle(v)"
        >
          <div class="vehicle-info">
            <span class="plate">{{ v.deviceNo }}</span>
            <span class="model">{{ v.deviceModel }}</span>
          </div>
          <span class="status-tag" :class="v.useState === 1 ? 'online' : 'offline'">
            {{ v.useState === 1 ? '在用' : '停用' }}
          </span>
        </li>
      </ul>
      <div class="empty" v-if="!selectedGroup">← 请先选择公司</div>
      <div class="empty" v-if="selectedGroup && filteredVehicles.length === 0">无匹配车辆</div>
    </div>

    <!-- 右列：地图 + 轨迹 -->
    <div class="panel map-panel">
      <!-- 工具栏 -->
      <div class="map-toolbar" v-if="selectedVehicle">
        <span class="toolbar-title">{{ selectedVehicle.deviceNo }}</span>
        <span class="toolbar-divider">|</span>
        <span>{{ selectedVehicle.groupName }}</span>
        <span class="toolbar-divider">|</span>
        <button class="btn btn-primary btn-sm" @click="goMonitor">车辆管控</button>
      </div>
      <div class="map-toolbar muted" v-else-if="selectedGroup">
        {{ selectedGroup.name }} — 共 {{ locateList.length }} 辆车已加载到地图
      </div>
      <div class="map-toolbar muted" v-else>
        选择公司后自动加载车辆到地图
      </div>

      <!-- 轨迹查询栏 -->
      <div class="traj-bar" v-if="selectedVehicle">
        <input type="datetime-local" v-model="tStartTime" class="time-input" />
        <span>至</span>
        <input type="datetime-local" v-model="tEndTime" class="time-input" />
        <button class="btn btn-primary btn-sm" @click="fetchTrajectory" :disabled="tLoading">
          {{ tLoading ? '查询中...' : '查询轨迹' }}
        </button>
        <button class="btn btn-sm" @click="clearTrajectory" v-if="trajectory.length">清除</button>
        <span class="toolbar-divider" v-if="trajectory.length">|</span>
        <span class="toolbar-info" v-if="trajectory.length">
          {{ totalMileage.toFixed(1) }} km | {{ trajectory.length }} 点 | 停车 {{ parkPoints.length }} 次
        </span>
      </div>

      <!-- 地图主体 -->
      <div class="map-body">
        <div id="vehicle-map" class="map-box"></div>

        <!-- 轨迹控制面板 -->
        <div class="traj-panel" v-if="trajectory.length">
          <div class="speedo">
            <svg viewBox="0 0 160 100" class="speedo-svg">
              <path d="M20 90 A70 70 0 0 1 140 90" fill="none" stroke="#333" stroke-width="14" stroke-linecap="round"/>
              <path d="M20 90 A70 70 0 0 1 140 90" fill="none" stroke="#48c78e" stroke-width="10" stroke-linecap="round"
                :stroke-dasharray="`${animSpeed / 2}, 360`" />
              <text x="80" y="75" text-anchor="middle" fill="#fff" font-size="32" font-weight="bold">{{ animSpeed }}</text>
              <text x="80" y="95" text-anchor="middle" fill="#888" font-size="12">km/h</text>
            </svg>
          </div>

          <div class="info-lines">
            <div class="info-line"><span>里程</span><span>{{ currentPoint.mileage?.toFixed(1) || '-' }} km</span></div>
            <div class="info-line"><span>时刻</span><span>{{ currentTimeStr }}</span></div>
            <div class="info-line"><span>进度</span><span>{{ progressPercent }}%</span></div>
          </div>

          <div class="play-controls">
            <button class="ctrl-btn" @click="slowDown" title="减速">-</button>
            <button class="ctrl-btn play-btn" @click="togglePlay">{{ playing ? '⏸' : '▶' }}</button>
            <button class="ctrl-btn" @click="speedUp" title="加速">+</button>
          </div>
          <div class="speed-label">{{ frameInterval }}ms / 帧</div>

          <input type="range" min="0" max="1000" :value="animProgress" @input="seekTo" class="progress-bar" />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()

const API_BASE = 'http://localhost:8080'

// ===== 状态 =====
const devices = ref([])
const loading = ref(true)
const companySearch = ref('')
const vehicleSearch = ref('')
const selectedGroup = ref(null)
const selectedVehicle = ref(null)
const locateList = ref([])

// ===== 轨迹 =====
const today = () => new Date().toISOString().split('T')[0]
const tStartTime = ref(today() + 'T00:00')
const tEndTime = ref(today() + 'T23:59')
const trajectory = ref([])
const parkPoints = ref([])
const totalMileage = ref(0)
const tLoading = ref(false)

// ===== 动画 =====
const playing = ref(false)
const frameInterval = ref(300)
const animIndex = ref(0)
let animTimer = null
const animProgress = computed(() => trajectory.value.length ? Math.round(animIndex.value / trajectory.value.length * 1000) : 0)
const progressPercent = computed(() => trajectory.value.length ? Math.round(animIndex.value / trajectory.value.length * 100) : 0)
const currentPoint = computed(() => trajectory.value[animIndex.value] || {})
const currentTimeStr = computed(() => {
  const p = currentPoint.value
  return p.gpsTime ? new Date(p.gpsTime).toLocaleTimeString() : '-'
})
const animSpeed = computed(() => Math.round(currentPoint.value.speed || 0))

let map = null
let markers = [], markerMap = new Map(), infoWindow = null, mapReady = false
let polyline = null, startMarker = null, endMarker = null, parkMarkers = []
let carMarker = null, growingPolyline = null

// ===== 图标 =====
const carIconSvg = 'data:image/svg+xml,' + encodeURIComponent(
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 24" width="36" height="22">' +
  '<defs><filter id="s"><feDropShadow dx="0" dy="1" stdDeviation="1" flood-opacity="0.25"/></filter></defs>' +
  '<rect x="4" y="5" width="32" height="14" rx="5" ry="5" fill="#5b8def" stroke="#fff" stroke-width="1.5" filter="url(#s)"/>' +
  '<path d="M4,9 L0,7 L0,17 L4,15 Z" fill="#5b8def" stroke="#fff" stroke-width="1.5"/>' +
  '<rect x="26" y="7" width="6" height="10" rx="2" fill="rgba(255,255,255,0.3)"/>' +
  '<rect x="8" y="7" width="5" height="10" rx="2" fill="rgba(255,255,255,0.2)"/>' +
  '<rect x="16" y="3" width="3" height="2" rx="1" fill="#fff" opacity="0.7"/>' +
  '<rect x="16" y="19" width="3" height="2" rx="1" fill="#fff" opacity="0.7"/>' +
  '<rect x="15" y="8" width="10" height="8" rx="3" fill="rgba(255,255,255,0.15)"/>' +
  '</svg>')

const startSvg = 'data:image/svg+xml,' + encodeURIComponent(
  '<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 28 28">' +
  '<circle cx="14" cy="14" r="12" fill="#48c78e" stroke="#fff" stroke-width="2.5"/>' +
  '<polygon points="11,9 11,19 19,14" fill="#fff"/></svg>')
const startIcon = new AMap.Icon({ size: new AMap.Size(28,28), image: startSvg, imageSize: new AMap.Size(28,28), anchor: 'center' })

const endSvg = 'data:image/svg+xml,' + encodeURIComponent(
  '<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 28 28">' +
  '<circle cx="14" cy="14" r="12" fill="#e05555" stroke="#fff" stroke-width="2.5"/>' +
  '<rect x="9" y="9" width="10" height="10" rx="1.5" fill="#fff"/></svg>')
const endIcon = new AMap.Icon({ size: new AMap.Size(28,28), image: endSvg, imageSize: new AMap.Size(28,28), anchor: 'center' })

const parkSvg = 'data:image/svg+xml,' + encodeURIComponent(
  '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">' +
  '<circle cx="12" cy="12" r="10" fill="#f0a040" stroke="#fff" stroke-width="2"/>' +
  '<text x="12" y="16" text-anchor="middle" font-size="13" font-weight="bold" fill="#fff">P</text></svg>')
const parkIcon = new AMap.Icon({ size: new AMap.Size(24,24), image: parkSvg, imageSize: new AMap.Size(24,24), anchor: 'center' })

// ===== 初始化 =====
onMounted(async () => {
  try {
    const res = await fetch(`${API_BASE}/api/getDeviceList`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ pageNumber: 1, pageSize: 50 }),
    })
    const json = await res.json()
    if (json.code === 200) devices.value = json.data.dataList || []
  } catch (e) { console.error('获取设备列表失败:', e) }
  finally { loading.value = false }

  await nextTick()
  if (window.AMap && document.getElementById('vehicle-map')) {
    map = new AMap.Map('vehicle-map', { zoom: 6, center: [106.91, 39.88], mapStyle: 'amap://styles/dark' })
    mapReady = true
  }
})

onBeforeUnmount(() => { stopAnim() })

// ===== 分组 =====
const groups = computed(() => {
  const m = {}
  devices.value.forEach(d => {
    const name = d.groupName || '未分组'
    if (!m[name]) m[name] = { name, groupId: d.groupId, devices: [] }
    m[name].devices.push(d)
  })
  return Object.values(m)
})
const filteredGroups = computed(() => {
  const kw = companySearch.value.toLowerCase()
  return kw ? groups.value.filter(g => g.name.toLowerCase().includes(kw)) : groups.value
})
const filteredVehicles = computed(() => {
  if (!selectedGroup.value) return []
  const kw = vehicleSearch.value.toLowerCase()
  return selectedGroup.value.devices.filter(d =>
    d.deviceNo.toLowerCase().includes(kw) || (d.deviceModel && d.deviceModel.toLowerCase().includes(kw)))
})

// ===== 选公司 =====
async function selectGroup(g) {
  selectedGroup.value = g; selectedVehicle.value = null
  if (!mapReady) return
  clearAllMarkers(); locateList.value = []
  const ids = g.devices.map(d => d.deviceNo)
  try {
    const res = await fetch(`${API_BASE}/api/getLocate`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ carNoList: [], deviceNoList: ids, returnCoord: 'GCJ-02' }),
    })
    const json = await res.json()
    if (json.code === 200 && json.data) { locateList.value = json.data; addAllMarkers(json.data) }
  } catch (e) { console.error(e) }
}

function addAllMarkers(list) {
  const icon = new AMap.Icon({ size: new AMap.Size(36,36), image: carIconSvg, imageSize: new AMap.Size(36,36), anchor: 'center' })
  list.forEach(d => {
    const pos = [d.x, d.y]
    const m = new AMap.Marker({ position: pos, map, icon, title: d.deviceNo, angle: d.directionDegree || 0 })
    m.on('click', () => { selectedVehicle.value = d; showInfoWin(m, d) })
    markers.push(m); markerMap.set(d.deviceNo, m)
  })
  if (markers.length === 1) { map.setCenter(markers[0].getPosition()); map.setZoom(15) }
  else if (markers.length > 1) { map.setFitView(markers, false, [60,40,60,40]) }
}

function showInfoWin(mObj, d) {
  if (infoWindow) infoWindow.close()
  const acc = d.accStatus === 1 ? '开' : '关'
  const st = { 1:'行驶',2:'停车',3:'离线',4:'静止' }[d.deviceStatus] || '未知'
  infoWindow = new AMap.InfoWindow({
    content: `<div style="padding:4px 8px;font-size:13px;line-height:1.8;min-width:200px;">
      <b style="font-size:15px;">${d.deviceNo}</b> <span style="color:#888;">| ${d.groupName||''}</span>
      <hr style="border-color:#444;margin:4px 0;">
      速度：${d.speed} km/h | 里程：${d.mileage} km<br>
      电量：${d.electricity}% | ACC：${acc} | 状态：${st}<br>
      定位：${new Date(d.gpsTime).toLocaleString()}</div>`,
    offset: new AMap.Pixel(0, -35),
  })
  infoWindow.open(map, mObj.getPosition())
}

function clearAllMarkers() {
  markers.forEach(m => map.remove(m)); markers = []; markerMap.clear()
  if (infoWindow) { infoWindow.close(); infoWindow = null }
}

function focusVehicle(v) {
  // 优先取定位数据（含 speed、mileage 等），设备列表数据没有这些字段
  const full = locateList.value.find(d => d.deviceNo === v.deviceNo) || v
  selectedVehicle.value = full
  const m = markerMap.get(v.deviceNo)
  if (m) { map.setCenter(m.getPosition()); map.setZoom(15); showInfoWin(m, full) }
  else { fetchSingleAndShow(v) }
}

async function fetchSingleAndShow(v) {
  try {
    const res = await fetch(`${API_BASE}/api/getLocate`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ carNoList:[], deviceNoList:[v.deviceNo], returnCoord:'GCJ-02' }),
    })
    const json = await res.json()
    if (json.code === 200 && json.data?.length > 0) {
      const d = json.data[0], pos = [d.x, d.y]
      const icon = new AMap.Icon({ size: new AMap.Size(36,36), image: carIconSvg, imageSize: new AMap.Size(36,36), anchor: 'center' })
      const m = new AMap.Marker({ position: pos, map, icon, title: d.deviceNo, angle: d.directionDegree || 0 })
      m.on('click', () => { selectedVehicle.value = d; showInfoWin(m, d) })
      markers.push(m); markerMap.set(d.deviceNo, m)
      map.setCenter(pos); map.setZoom(15); showInfoWin(m, d)
    }
  } catch (e) { console.error(e) }
}

// ===== 轨迹查询 =====
async function fetchTrajectory() {
  clearTrajectory()
  const v = selectedVehicle.value
  if (!v || !tStartTime.value || !tEndTime.value) return
  tLoading.value = true
  try {
    const st = new Date(tStartTime.value).getTime(), et = new Date(tEndTime.value).getTime()
    const res = await fetch(`${API_BASE}/api/getPlyLocus`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ startTime:st, endTime:et, carNo:null, deviceNo:v.deviceNo, returnCoord:'GCJ-02' }),
    })
    const json = await res.json()
    if (json.code !== 200 || !json.data?.length) { alert('该时间段无轨迹数据'); return }
    const pts = json.data; trajectory.value = pts
    const first = pts[0], last = pts[pts.length-1]
    totalMileage.value = Math.max(0, (last.mileage||0) - (first.mileage||0))
    const near = (a,b) => Math.abs(a.x-b.x)<0.0001 && Math.abs(a.y-b.y)<0.0001
    parkPoints.value = pts.filter(p => (p.parkDuration>0||(p.deviceStatus===4&&p.speed===0)) && !near(p,first) && !near(p,last))

    polyline = new AMap.Polyline({
      path: pts.map(p => [p.x,p.y]), map,
      strokeColor:'#5b8def', strokeWeight:12, strokeOpacity:0.8,
      lineJoin:'round', lineCap:'round', showDir:true,
    })
    startMarker = new AMap.Marker({ position:[first.x,first.y], map, icon:startIcon })
    startMarker.on('click', () => new AMap.InfoWindow({
      content: `<div style="padding:4px 8px;font-size:13px;"><b>起点</b><br>${new Date(first.gpsTime).toLocaleString()}</div>`,
      offset: new AMap.Pixel(0,-30),
    }).open(map, startMarker.getPosition()))
    endMarker = new AMap.Marker({ position:[last.x,last.y], map, icon:endIcon })
    endMarker.on('click', () => new AMap.InfoWindow({
      content: `<div style="padding:4px 8px;font-size:13px;"><b>终点</b><br>${new Date(last.gpsTime).toLocaleString()}</div>`,
      offset: new AMap.Pixel(0,-30),
    }).open(map, endMarker.getPosition()))
    parkMarkers = parkPoints.value.map(p => {
      const m = new AMap.Marker({ position:[p.x,p.y], map, icon:parkIcon })
      const dur = p.parkDuration||0
      const ds = dur>=3600?`${(dur/3600).toFixed(1)}h`:dur>=60?`${Math.floor(dur/60)}min`:`${dur}s`
      m.on('click', () => new AMap.InfoWindow({
        content: `<div style="padding:2px 8px;font-size:13px;">停车 ${ds}<br>${new Date(p.gpsTime).toLocaleString()}</div>`,
        offset: new AMap.Pixel(0,-26),
      }).open(map, m.getPosition()))
      return m
    })
    map.setFitView([polyline], false, [60,40,60,180])
    animIndex.value = 0
  } catch(e){ console.error(e); alert('查询失败') }
  finally { tLoading.value = false }
}

function clearTrajectory() {
  stopAnim()
  if (polyline){map.remove(polyline);polyline=null}
  if (startMarker){map.remove(startMarker);startMarker=null}
  if (endMarker){map.remove(endMarker);endMarker=null}
  parkMarkers.forEach(m=>map.remove(m)); parkMarkers=[]
  if (carMarker){map.remove(carMarker);carMarker=null}
  if (growingPolyline){map.remove(growingPolyline);growingPolyline=null}
  trajectory.value=[]; parkPoints.value=[]; totalMileage.value=0; animIndex.value=0
}

// ===== 动画 =====
function togglePlay(){ playing.value ? stopAnim() : startAnim() }
function startAnim(){
  if(!trajectory.value.length) return
  playing.value=true
  if(polyline) polyline.hide()
  if(!growingPolyline) growingPolyline = new AMap.Polyline({
    path:[], map, strokeColor:'#ff6600', strokeWeight:12, strokeOpacity:0.9,
    lineJoin:'round', lineCap:'round', showDir:true,
  })
  runFrame()
}
function stopAnim(){
  playing.value=false
  if(animTimer){clearTimeout(animTimer);animTimer=null}
}
function runFrame(){
  if(!playing.value) return
  animIndex.value = Math.min(animIndex.value+1, trajectory.value.length-1)
  moveCar()
  if(animIndex.value >= trajectory.value.length-1){ stopAnim(); return }
  animTimer = setTimeout(runFrame, frameInterval.value)
}
function moveCar(){
  const p = trajectory.value[animIndex.value], pos = [p.x, p.y]
  if(!carMarker){
    carMarker = new AMap.Marker({ position:pos, map,
      icon: new AMap.Icon({ size: new AMap.Size(40,24),
        image: 'data:image/svg+xml,' + encodeURIComponent(
          '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 24" width="40" height="24">' +
          '<defs><filter id="s"><feDropShadow dx="0" dy="1" stdDeviation="1" flood-opacity="0.3"/></filter></defs>' +
          '<rect x="4" y="5" width="32" height="14" rx="5" ry="5" fill="#ff6600" stroke="#fff" stroke-width="1.5" filter="url(#s)"/>' +
          '<path d="M4,9 L0,7 L0,17 L4,15 Z" fill="#ff6600" stroke="#fff" stroke-width="1.5"/>' +
          '<rect x="26" y="7" width="6" height="10" rx="2" fill="rgba(255,255,255,0.3)"/>' +
          '<rect x="8" y="7" width="5" height="10" rx="2" fill="rgba(255,255,255,0.2)"/>' +
          '<rect x="16" y="3" width="3" height="2" rx="1" fill="#fff" opacity="0.7"/>' +
          '<rect x="16" y="19" width="3" height="2" rx="1" fill="#fff" opacity="0.7"/>' +
          '<rect x="15" y="8" width="10" height="8" rx="3" fill="rgba(255,255,255,0.15)"/>' +
          '</svg>'),
        imageSize: new AMap.Size(40,24), anchor:'center',
      }),
      zIndex:200, angle: p.directionDegree||0,
    })
  } else { carMarker.setPosition(pos); carMarker.setAngle(p.directionDegree||0) }
  if(growingPolyline) growingPolyline.setPath(trajectory.value.slice(0, animIndex.value+1).map(pt=>[pt.x,pt.y]))
}
function seekTo(e){
  animIndex.value = Math.floor(Number(e.target.value)/1000 * (trajectory.value.length-1))
  moveCar()
}
function speedUp(){ frameInterval.value = Math.max(100, frameInterval.value - 100) }
function slowDown(){ frameInterval.value = Math.min(2000, frameInterval.value + 100) }

function goMonitor() {
  if (selectedVehicle.value) {
    router.push({ path: '/monitor', query: { deviceNo: selectedVehicle.value.deviceNo } })
  }
}
</script>

<style scoped>
.vehicle-page {
  display: flex; gap: 16px;
  height: calc(100vh - 42px - 48px - 24px); min-height: 500px;
}
.panel { display: flex; flex-direction: column; background: var(--bg-card); border: 1px solid var(--border); border-radius: 10px; overflow: hidden; }
.company-panel { flex: 1; min-width: 170px; max-width: 260px; }
.vehicle-panel { flex: 1.2; min-width: 180px; max-width: 300px; }
.map-panel { flex: 2.5; min-width: 360px; }

.panel-header { display: flex; align-items: center; justify-content: space-between; padding: 8px 12px; border-bottom: 1px solid var(--border); }
.panel-header h3 { font-size: 0.9rem; font-weight: 600; }
.count { font-size: 0.75rem; color: var(--text-muted); }
.search-box { padding: 8px 10px; }
.search-input {
  width: 100%; padding: 6px 10px;
  border: 1px solid var(--border); border-radius: 5px;
  background: var(--bg-primary); color: var(--text-primary);
  font-size: 0.82rem; outline: none;
}
.search-input:focus { border-color: var(--accent); }
.search-input::placeholder { color: var(--text-muted); }
.loading { flex: 1; display: flex; align-items: center; justify-content: center; color: var(--text-muted); font-size: 0.85rem; }
.list { flex: 1; overflow-y: auto; list-style: none; padding: 0 6px 6px; }
.list-item {
  display: flex; align-items: center; justify-content: space-between;
  padding: 8px 10px; border-radius: 6px; cursor: pointer; transition: all 0.15s ease; margin-bottom: 1px;
}
.list-item:hover { background: var(--bg-hover); }
.list-item.selected { background: rgba(91,141,239,0.12); outline: 1px solid rgba(91,141,239,0.3); }
.item-name { font-weight: 500; font-size: 0.85rem; }
.item-sub { font-size: 0.73rem; color: var(--text-muted); }
.vehicle-info { display: flex; flex-direction: column; gap: 1px; }
.plate { font-weight: 600; font-size: 0.88rem; color: var(--text-primary); }
.model { font-size: 0.75rem; color: var(--text-muted); }
.status-tag { font-size: 0.7rem; padding: 1px 7px; border-radius: 8px; font-weight: 500; }
.status-tag.online { background: rgba(72,199,142,0.15); color: #48c78e; }
.status-tag.offline { background: rgba(136,136,160,0.12); color: var(--text-muted); }
.empty { flex: 1; display: flex; align-items: center; justify-content: center; color: var(--text-muted); font-size: 0.85rem; }

/* 地图 */
.map-toolbar {
  padding: 6px 12px; border-bottom: 1px solid var(--border);
  font-size: 0.8rem; display: flex; align-items: center; gap: 6px; flex-wrap: wrap; min-height: 32px;
}
.map-toolbar.muted { color: var(--text-muted); }
.toolbar-title { font-weight: 700; font-size: 0.9rem; }
.toolbar-divider { color: var(--border); }
.toolbar-info { color: var(--text-secondary); font-size: 0.78rem; }

/* 轨迹查询栏 */
.traj-bar {
  padding: 5px 10px; border-bottom: 1px solid var(--border);
  display: flex; align-items: center; gap: 6px; flex-wrap: wrap; font-size: 0.78rem;
}
.time-input {
  width: 148px; padding: 3px 6px;
  border: 1px solid var(--border); border-radius: 4px;
  background: var(--bg-primary); color: var(--text-primary); font-size: 0.78rem; outline: none;
}
.time-input:focus { border-color: var(--accent); }

.btn {
  padding: 4px 10px; border: 1px solid var(--border); border-radius: 4px;
  background: var(--bg-hover); color: var(--text-primary); cursor: pointer; font-size: 0.78rem; transition: all 0.15s ease;
}
.btn:hover { background: #333; }
.btn-primary { background: var(--accent); border-color: var(--accent); color: #fff; }
.btn-primary:hover { filter: brightness(1.15); }
.btn:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-sm { padding: 3px 8px; font-size: 0.75rem; }

/* 地图主体 */
.map-body { flex: 1; display: flex; }
.map-box { flex: 1; }

/* 轨迹控制面板 */
.traj-panel {
  width: 170px; min-width: 170px;
  background: var(--bg-card); border-left: 1px solid var(--border);
  display: flex; flex-direction: column; align-items: center;
  padding: 10px 8px; gap: 10px; overflow-y: auto;
}
.speedo { width: 140px; height: 88px; }
.speedo-svg { width: 100%; height: 100%; }
.info-lines { width: 100%; display: flex; flex-direction: column; gap: 4px; }
.info-line {
  display: flex; justify-content: space-between; font-size: 0.74rem; color: var(--text-secondary);
  padding: 3px 6px; background: var(--bg-primary); border-radius: 3px;
}
.info-line span:last-child { color: #fff; font-weight: 500; }
.play-controls { display: flex; align-items: center; gap: 8px; }
.ctrl-btn {
  width: 28px; height: 28px; border: 1px solid var(--border); border-radius: 50%;
  background: var(--bg-primary); color: #fff; cursor: pointer; font-size: 0.8rem;
  display: flex; align-items: center; justify-content: center; transition: all 0.15s ease;
}
.ctrl-btn:hover { background: #333; }
.play-btn { width: 38px; height: 38px; font-size: 1rem; background: var(--accent); border-color: var(--accent); }
.speed-label { font-size: 0.75rem; color: var(--accent); font-weight: 600; }
.progress-bar {
  width: 100%; height: 4px;
  -webkit-appearance: none; appearance: none;
  background: #333; border-radius: 2px; outline: none; cursor: pointer;
}
.progress-bar::-webkit-slider-thumb {
  -webkit-appearance: none; appearance: none;
  width: 14px; height: 14px; border-radius: 50%;
  background: var(--accent); cursor: pointer; border: 2px solid #fff;
}
.progress-bar::-moz-range-thumb {
  width: 14px; height: 14px; border-radius: 50%;
  background: var(--accent); cursor: pointer; border: 2px solid #fff;
}
</style>
