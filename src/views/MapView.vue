<template>
  <div class="map-page">
    <!-- 顶部工具栏 -->
    <div class="map-toolbar">
      <div class="toolbar-row">
        <span class="toolbar-title">📍 车辆定位</span>
        <input v-model="deviceNo" placeholder="设备号" class="dev-input" />
        <button class="btn" @click="fetchLocate">定位</button>
        <span class="toolbar-divider">|</span>
        <span v-if="locateData" class="toolbar-info">
          {{ locateData.deviceNo }} | 速度 {{ locateData.speed }} km/h | 里程 {{ locateData.mileage }} km
        </span>
        <span v-else class="toolbar-muted">点击定位查看车辆当前位置</span>
      </div>
      <div class="toolbar-row">
        <span class="toolbar-title">📐 历史轨迹</span>
        <input type="datetime-local" v-model="startTime" class="time-input" />
        <span>至</span>
        <input type="datetime-local" v-model="endTime" class="time-input" />
        <button class="btn btn-primary" @click="fetchTrajectory" :disabled="tLoading">
          {{ tLoading ? '查询中...' : '查询轨迹' }}
        </button>
        <button class="btn" @click="clearAll" v-if="trajectory.length">清除</button>
        <span class="toolbar-divider" v-if="trajectory.length">|</span>
        <span class="toolbar-info" v-if="trajectory.length">
          里程 {{ totalMileage.toFixed(1) }} km | 点 {{ trajectory.length }} | 停车 {{ parkPoints.length }} 次
        </span>
      </div>
    </div>

    <div class="map-body">
      <!-- 地图 -->
      <div id="amap-container" class="map-container"></div>

      <!-- 右侧控制面板 -->
      <div class="side-panel" v-if="trajectory.length">
        <!-- 迈速表 -->
        <div class="speedo">
          <svg viewBox="0 0 160 100" class="speedo-svg">
            <path d="M20 90 A70 70 0 0 1 140 90" fill="none" stroke="#333" stroke-width="14" stroke-linecap="round"/>
            <path d="M20 90 A70 70 0 0 1 140 90" fill="none" stroke="#48c78e" stroke-width="10" stroke-linecap="round"
              :stroke-dasharray="`${animSpeed / 2}, 360`" />
            <text x="80" y="75" text-anchor="middle" fill="#fff" font-size="32" font-weight="bold">{{ animSpeed }}</text>
            <text x="80" y="95" text-anchor="middle" fill="#888" font-size="12">km/h</text>
          </svg>
        </div>

        <!-- 当前信息 -->
        <div class="info-lines">
          <div class="info-line"><span>里程</span><span>{{ currentPoint.mileage?.toFixed(1) || '-' }} km</span></div>
          <div class="info-line"><span>时刻</span><span>{{ currentTimeStr }}</span></div>
          <div class="info-line"><span>进度</span><span>{{ progressPercent }}%</span></div>
        </div>

        <!-- 播放控制 -->
        <div class="play-controls">
          <button class="ctrl-btn" @click="slowDown" title="减速">⏪</button>
          <button class="ctrl-btn play-btn" @click="togglePlay">
            {{ playing ? '⏸' : '▶' }}
          </button>
          <button class="ctrl-btn" @click="speedUp" title="加速">⏩</button>
        </div>
        <div class="speed-label">{{ frameInterval }}ms / 帧</div>

        <!-- 进度条 -->
        <input type="range" min="0" max="1000" :value="animProgress" @input="seekTo"
          class="progress-bar" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick, onBeforeUnmount } from 'vue'

const API_BASE = 'http://localhost:8080'
const deviceNo = ref('14166230436')

// ===== 定位 =====
const locateData = ref(null)

// ===== 轨迹 =====
const startTime = ref('2026-07-10T00:00')
const endTime = ref('2026-07-10T23:59')
const trajectory = ref([])
const parkPoints = ref([])
const totalMileage = ref(0)
const tLoading = ref(false)

// ===== 动画 =====
const playing = ref(false)
const speedMultiplier = ref(1)
const frameInterval = ref(300)
const animIndex = ref(0)
let animTimer = null
const animProgress = computed(() => trajectory.value.length ? Math.round(animIndex.value / trajectory.value.length * 1000) : 0)
const progressPercent = computed(() => trajectory.value.length ? Math.round(animIndex.value / trajectory.value.length * 100) : 0)
const currentPoint = computed(() => trajectory.value[animIndex.value] || {})
const currentTimeStr = computed(() => {
  const p = currentPoint.value
  if (!p.gpsTime) return '-'
  return new Date(p.gpsTime).toLocaleTimeString()
})
const animSpeed = computed(() => {
  const s = currentPoint.value.speed
  return s != null ? Math.round(s) : 0
})

let map = null
let locateMarker = null
let locateInfo = null
let polyline = null
let startMarker = null
let endMarker = null
let parkMarkers = []
let carMarker = null
let growingPolyline = null
let carIcon = null

// ===== 图标 =====
const startSvg = 'data:image/svg+xml,' + encodeURIComponent(
  '<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 28 28">' +
  '<circle cx="14" cy="14" r="12" fill="#48c78e" stroke="#fff" stroke-width="2.5"/>' +
  '<polygon points="11,9 11,19 19,14" fill="#fff"/>' +
  '</svg>')
const startIcon = new AMap.Icon({ size: new AMap.Size(28,28), image: startSvg, imageSize: new AMap.Size(28,28), anchor: 'center' })

const endSvg = 'data:image/svg+xml,' + encodeURIComponent(
  '<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 28 28">' +
  '<circle cx="14" cy="14" r="12" fill="#e05555" stroke="#fff" stroke-width="2.5"/>' +
  '<rect x="9" y="9" width="10" height="10" rx="1.5" fill="#fff"/>' +
  '</svg>')
const endIcon = new AMap.Icon({ size: new AMap.Size(28,28), image: endSvg, imageSize: new AMap.Size(28,28), anchor: 'center' })

const parkSvg = 'data:image/svg+xml,' + encodeURIComponent(
  '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">' +
  '<circle cx="12" cy="12" r="10" fill="#f0a040" stroke="#fff" stroke-width="2"/>' +
  '<text x="12" y="16" text-anchor="middle" font-size="13" font-weight="bold" fill="#fff">P</text>' +
  '</svg>')
const parkIcon = new AMap.Icon({ size: new AMap.Size(24,24), image: parkSvg, imageSize: new AMap.Size(24,24), anchor: 'center' })

onMounted(async () => {
  await nextTick()
  if (!window.AMap) return
  map = new AMap.Map('amap-container', {
    zoom: 13, center: [106.91, 39.88], mapStyle: 'amap://styles/dark',
  })
  fetchLocate()
})

onBeforeUnmount(() => { stopAnim() })

// ===== 定位 =====
async function fetchLocate() {
  if (!deviceNo.value.trim()) return
  try {
    const res = await fetch(`${API_BASE}/api/getLocate`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ carNoList: [], deviceNoList: [deviceNo.value.trim()], returnCoord: 'GCJ-02' }),
    })
    const json = await res.json()
    if (json.code === 200 && json.data?.length > 0) {
      locateData.value = json.data[0]
      updateLocateMarker(json.data[0])
    }
  } catch (e) { console.error('定位失败:', e) }
}

function updateLocateMarker(d) {
  if (locateMarker) map.remove(locateMarker)
  if (locateInfo) locateInfo.close()
  const pos = [d.x, d.y]
  locateMarker = new AMap.Marker({ position: pos, map, title: d.deviceNo })
  locateInfo = new AMap.InfoWindow({
    content: `<div style="padding:4px 8px;font-size:13px;line-height:1.8;">
      <b>${d.deviceNo}</b> | ${d.groupName}<br>速度：${d.speed} km/h<br>里程：${d.mileage} km<br>
      定位时间：${new Date(d.gpsTime).toLocaleString()}</div>`,
    offset: new AMap.Pixel(0, -35),
  })
  locateMarker.on('click', () => locateInfo.open(map, locateMarker.getPosition()))
  locateInfo.open(map, pos)
  map.setCenter(pos)
  map.setZoom(15)
}

// ===== 轨迹查询 =====
async function fetchTrajectory() {
  if (!deviceNo.value.trim() || !startTime.value || !endTime.value) return
  tLoading.value = true
  clearAll()

  try {
    const st = new Date(startTime.value).getTime()
    const et = new Date(endTime.value).getTime()
    const res = await fetch(`${API_BASE}/api/getPlyLocus`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ startTime: st, endTime: et, carNo: null, deviceNo: deviceNo.value.trim(), returnCoord: 'GCJ-02' }),
    })
    const json = await res.json()
    if (json.code !== 200 || !json.data?.length) { alert('该时间段无轨迹数据'); return }

    const pts = json.data
    trajectory.value = pts
    const first = pts[0], last = pts[pts.length - 1]
    totalMileage.value = Math.max(0, (last.mileage || 0) - (first.mileage || 0))

    const near = (a, b) => Math.abs(a.x - b.x) < 0.0001 && Math.abs(a.y - b.y) < 0.0001
    parkPoints.value = pts.filter(p =>
      (p.parkDuration > 0 || (p.deviceStatus === 4 && p.speed === 0)) && !near(p, first) && !near(p, last))

    // 轨迹线
    polyline = new AMap.Polyline({
      path: pts.map(p => [p.x, p.y]), map,
      strokeColor: '#5b8def', strokeWeight: 12, strokeOpacity: 0.8,
      lineJoin: 'round', lineCap: 'round', showDir: true,
    })

    // 起点
    startMarker = new AMap.Marker({ position: [first.x, first.y], map, icon: startIcon })
    startMarker.on('click', () => new AMap.InfoWindow({
      content: `<div style="padding:4px 8px;font-size:13px;"><b>起点</b><br>出发时间：${new Date(first.gpsTime).toLocaleString()}</div>`,
      offset: new AMap.Pixel(0, -30),
    }).open(map, startMarker.getPosition()))

    // 终点
    endMarker = new AMap.Marker({ position: [last.x, last.y], map, icon: endIcon })
    endMarker.on('click', () => new AMap.InfoWindow({
      content: `<div style="padding:4px 8px;font-size:13px;"><b>终点</b><br>到达时间：${new Date(last.gpsTime).toLocaleString()}</div>`,
      offset: new AMap.Pixel(0, -30),
    }).open(map, endMarker.getPosition()))

    // 停车点
    parkMarkers = parkPoints.value.map(p => {
      const m = new AMap.Marker({ position: [p.x, p.y], map, icon: parkIcon })
      const dur = p.parkDuration || 0
      const durStr = dur >= 3600 ? `${(dur/3600).toFixed(1)}h` : dur >= 60 ? `${Math.floor(dur/60)}min` : `${dur}s`
      m.on('click', () => new AMap.InfoWindow({
        content: `<div style="padding:2px 8px;font-size:13px;">停车 ${durStr}<br>${new Date(p.gpsTime).toLocaleString()}</div>`,
        offset: new AMap.Pixel(0, -26),
      }).open(map, m.getPosition()))
      return m
    })

    map.setFitView([polyline], false, [60, 40, 60, 40])
    animIndex.value = 0
  } catch (e) { console.error('轨迹查询失败:', e); alert('查询失败') }
  finally { tLoading.value = false }
}

// ===== 动画 =====
function togglePlay() {
  if (playing.value) { stopAnim() } else { startAnim() }
}

function startAnim() {
  if (trajectory.value.length === 0) return
  playing.value = true
  // 隐藏完整轨迹线，准备逐段渲染
  if (polyline) polyline.hide()
  if (!growingPolyline) {
    growingPolyline = new AMap.Polyline({
      path: [], map,
      strokeColor: '#ff6600', strokeWeight: 12, strokeOpacity: 0.9,
      lineJoin: 'round', lineCap: 'round',
    })
  }
  runFrame()
}

function stopAnim() {
  playing.value = false
  if (animTimer) { clearTimeout(animTimer); animTimer = null }
  // 恢复显示完整轨迹
  if (polyline) polyline.show()
  if (growingPolyline) { map.remove(growingPolyline); growingPolyline = null }
}

function runFrame() {
  if (!playing.value) return
  const step = Math.max(1, Math.round(speedMultiplier.value))
  animIndex.value = Math.min(animIndex.value + step, trajectory.value.length - 1)
  moveCar()

  if (animIndex.value >= trajectory.value.length - 1) {
    stopAnim()
    return
  }
  animTimer = setTimeout(runFrame, frameInterval.value)
}

function moveCar() {
  const p = trajectory.value[animIndex.value]
  const pos = [p.x, p.y]
  if (!carMarker) {
    carIcon = new AMap.Icon({
      size: new AMap.Size(32, 32),
      image: 'data:image/svg+xml,' + encodeURIComponent(
        '<svg xmlns="http://www.w3.org/2000/svg" width="36" height="36" viewBox="0 0 36 36">' +
        '<circle cx="18" cy="18" r="15" fill="#ff6600" stroke="#fff" stroke-width="2.5"/>' +
        '<polygon points="18,8 16,12 20,12" fill="#fff"/>' +
        '</svg>'),
      imageSize: new AMap.Size(36, 36),
      anchor: 'center',
    })
    carMarker = new AMap.Marker({ position: pos, map, icon: carIcon, zIndex: 200, angle: p.directionDegree || 0 })
  } else {
    carMarker.setPosition(pos)
    carMarker.setAngle(p.directionDegree || 0)
  }
  // 逐段渲染已走过的轨迹
  if (growingPolyline) {
    const traveled = trajectory.value.slice(0, animIndex.value + 1).map(pt => [pt.x, pt.y])
    growingPolyline.setPath(traveled)
  }
}

function seekTo(e) {
  const ratio = Number(e.target.value) / 1000
  animIndex.value = Math.floor(ratio * (trajectory.value.length - 1))
  moveCar()
}

function speedUp() {
  frameInterval.value = Math.max(100, frameInterval.value - 100)
}

function slowDown() {
  frameInterval.value = Math.min(2000, frameInterval.value + 100)
}

function clearAll() {
  stopAnim()
  if (polyline) { map.remove(polyline); polyline = null }
  if (startMarker) { map.remove(startMarker); startMarker = null }
  if (endMarker) { map.remove(endMarker); endMarker = null }
  parkMarkers.forEach(m => map.remove(m))
  parkMarkers = []
  if (carMarker) { map.remove(carMarker); carMarker = null }
  if (growingPolyline) { map.remove(growingPolyline); growingPolyline = null }
  trajectory.value = []
  parkPoints.value = []
  totalMileage.value = 0
  animIndex.value = 0
}
</script>

<style scoped>
.map-page {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 42px - 48px - 24px);
}
.map-toolbar {
  padding: 8px 14px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 8px 8px 0 0;
  display: flex; flex-direction: column; gap: 8px;
  flex-shrink: 0;
}
.toolbar-row {
  display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 0.84rem;
}
.toolbar-title { font-weight: 600; white-space: nowrap; }
.toolbar-info { color: var(--text-secondary); }
.toolbar-muted { color: var(--text-muted); }
.toolbar-divider { color: var(--border); }
.dev-input {
  width: 130px; padding: 5px 10px;
  border: 1px solid var(--border); border-radius: 5px;
  background: var(--bg-primary); color: var(--text-primary);
  font-size: 0.84rem; outline: none;
}
.dev-input:focus { border-color: var(--accent); }
.time-input {
  width: 160px; padding: 5px 8px;
  border: 1px solid var(--border); border-radius: 5px;
  background: var(--bg-primary); color: var(--text-primary);
  font-size: 0.82rem; outline: none;
}
.time-input:focus { border-color: var(--accent); }
.btn {
  padding: 5px 14px; border: 1px solid var(--border); border-radius: 5px;
  background: var(--bg-hover); color: var(--text-primary);
  cursor: pointer; font-size: 0.82rem; transition: all 0.15s ease;
}
.btn:hover { background: #333; }
.btn-primary { background: var(--accent); border-color: var(--accent); color: #fff; }
.btn-primary:hover { filter: brightness(1.15); }
.btn:disabled { opacity: 0.5; cursor: not-allowed; }

/* ===== 地图+侧栏 ===== */
.map-body { flex: 1; display: flex; gap: 0; }
.map-container { flex: 1; border: 1px solid var(--border); border-top: none; border-radius: 0 0 0 8px; }

/* ===== 右侧控制面板 ===== */
.side-panel {
  width: 200px; min-width: 200px;
  background: var(--bg-card);
  border: 1px solid var(--border); border-left: none; border-top: none;
  border-radius: 0 0 8px 0;
  display: flex; flex-direction: column; align-items: center;
  padding: 16px 12px; gap: 14px;
}
/* 迈速表 */
.speedo { width: 160px; height: 100px; }
.speedo-svg { width: 100%; height: 100%; }
/* 信息行 */
.info-lines { width: 100%; display: flex; flex-direction: column; gap: 6px; }
.info-line {
  display: flex; justify-content: space-between;
  font-size: 0.8rem; color: var(--text-secondary);
  padding: 4px 8px; background: var(--bg-primary); border-radius: 4px;
}
.info-line span:last-child { color: #fff; font-weight: 500; }
/* 播放按钮 */
.play-controls { display: flex; align-items: center; gap: 10px; }
.ctrl-btn {
  width: 32px; height: 32px; border: 1px solid var(--border); border-radius: 50%;
  background: var(--bg-primary); color: #fff; cursor: pointer; font-size: 0.9rem;
  display: flex; align-items: center; justify-content: center;
  transition: all 0.15s ease;
}
.ctrl-btn:hover { background: #333; }
.play-btn { width: 44px; height: 44px; font-size: 1.2rem; background: var(--accent); border-color: var(--accent); }
.speed-label { font-size: 0.82rem; color: var(--accent); font-weight: 600; display: flex; align-items: center; gap: 4px; }
.interval-input {
  width: 60px; padding: 2px 6px;
  border: 1px solid var(--border); border-radius: 4px;
  background: var(--bg-primary); color: var(--text-primary);
  font-size: 0.8rem; text-align: center; outline: none;
}
.interval-input:focus { border-color: var(--accent); }
/* 进度条 */
.progress-bar {
  width: 100%; height: 6px;
  -webkit-appearance: none; appearance: none;
  background: #333; border-radius: 3px; outline: none;
  cursor: pointer;
}
.progress-bar::-webkit-slider-thumb {
  -webkit-appearance: none; appearance: none;
  width: 18px; height: 18px; border-radius: 50%;
  background: var(--accent); cursor: pointer; border: 2px solid #fff;
}
.progress-bar::-moz-range-thumb {
  width: 18px; height: 18px; border-radius: 50%;
  background: var(--accent); cursor: pointer; border: 2px solid #fff;
}
</style>
