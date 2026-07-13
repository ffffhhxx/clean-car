<template>
  <div class="monitor-page">
    <!-- 顶部栏 -->
    <div class="top-bar">
      <label class="top-label">选择设备：</label>
      <select v-model="selectedNo" class="dev-select" @change="onDeviceChange">
        <option value="">-- 请选择 --</option>
        <option v-for="d in deviceList" :key="d.deviceId" :value="d.deviceNo">
          {{ d.deviceNo }} — {{ d.groupName }}
        </option>
      </select>
      <span class="bar-divider">|</span>
      <input type="datetime-local" v-model="tStartTime" class="time-input" />
      <span>至</span>
      <input type="datetime-local" v-model="tEndTime" class="time-input" />
      <button class="btn btn-primary" @click="fetchTrajectory" :disabled="tLoading || !selectedNo">
        {{ tLoading ? '查询中...' : '查询轨迹' }}
      </button>
      <button class="btn" @click="clearTrajectory" v-if="trajectory.length">清除</button>
      <span v-if="trajectory.length" class="bar-info">
        {{ totalMileage.toFixed(1) }} km | {{ trajectory.length }} 点 | 停车 {{ parkPoints.length }} 次
      </span>
    </div>

    <div class="monitor-body">
      <!-- 左侧：地图 + 状态 -->
      <div class="left-col">
        <div class="card map-card">
          <div class="card-header">📍 实时位置</div>
          <div class="map-wrap">
            <div id="monitor-map" class="map-box"></div>
            <!-- 轨迹回放面板 -->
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
                <button class="ctrl-btn" @click="slowDown">-</button>
                <button class="ctrl-btn play-btn" @click="togglePlay">{{ playing ? '⏸' : '▶' }}</button>
                <button class="ctrl-btn" @click="speedUp">+</button>
              </div>
              <div class="speed-label">{{ frameInterval }}ms / 帧</div>
              <input type="range" min="0" max="1000" :value="animProgress" @input="seekTo" class="progress-bar" />
            </div>
          </div>
        </div>
        <div class="card status-card">
          <div class="card-header">📊 实时状态</div>
          <div class="status-placeholder">压力、流量等数据 — 待接口对接</div>
        </div>
      </div>

      <!-- 右侧：空白卡片 -->
      <div class="right-col">
        <div class="card right-card">
          <div class="card-header">📋 待定</div>
          <div class="card-empty">空白区域，待填充</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick, onBeforeUnmount } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const API_BASE = 'http://localhost:8080'
const deviceList = ref([])
const selectedNo = ref('')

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
const currentTimeStr = computed(() => { const p = currentPoint.value; return p.gpsTime ? new Date(p.gpsTime).toLocaleTimeString() : '-' })
const animSpeed = computed(() => Math.round(currentPoint.value.speed || 0))

let map = null, marker = null, infoWin = null
let polyline = null, startMarker = null, endMarker = null, parkMarkers = []
let carMarker = null, growingPolyline = null

// ==== 图标 ====
const startSvg = 'data:image/svg+xml,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 28 28"><circle cx="14" cy="14" r="12" fill="#48c78e" stroke="#fff" stroke-width="2.5"/><polygon points="11,9 11,19 19,14" fill="#fff"/></svg>')
const startIcon = new AMap.Icon({ size: new AMap.Size(28,28), image: startSvg, imageSize: new AMap.Size(28,28), anchor: 'center' })
const endSvg = 'data:image/svg+xml,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 28 28"><circle cx="14" cy="14" r="12" fill="#e05555" stroke="#fff" stroke-width="2.5"/><rect x="9" y="9" width="10" height="10" rx="1.5" fill="#fff"/></svg>')
const endIcon = new AMap.Icon({ size: new AMap.Size(28,28), image: endSvg, imageSize: new AMap.Size(28,28), anchor: 'center' })
const parkSvg = 'data:image/svg+xml,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10" fill="#f0a040" stroke="#fff" stroke-width="2"/><text x="12" y="16" text-anchor="middle" font-size="13" font-weight="bold" fill="#fff">P</text></svg>')
const parkIcon = new AMap.Icon({ size: new AMap.Size(24,24), image: parkSvg, imageSize: new AMap.Size(24,24), anchor: 'center' })

onMounted(async () => {
  try {
    const res = await fetch(`${API_BASE}/api/getDeviceList`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ pageNumber: 1, pageSize: 50 }) })
    const json = await res.json()
    if (json.code === 200) deviceList.value = json.data.dataList || []
  } catch (e) { console.error(e) }

  await nextTick()
  if (window.AMap && document.getElementById('monitor-map')) {
    map = new AMap.Map('monitor-map', { zoom: 13, center: [106.91, 39.88], mapStyle: 'amap://styles/dark' })
  }
  if (route.query.deviceNo) { selectedNo.value = route.query.deviceNo; onDeviceChange() }
})

onBeforeUnmount(() => { stopAnim() })

// ===== 定位 =====
async function onDeviceChange() {
  if (!selectedNo.value || !map) return
  try {
    const res = await fetch(`${API_BASE}/api/getLocate`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ carNoList: [], deviceNoList: [selectedNo.value], returnCoord: 'GCJ-02' }) })
    const json = await res.json()
    if (json.code === 200 && json.data?.length > 0) updateMarker(json.data[0])
  } catch (e) { console.error(e) }
}

function updateMarker(d) {
  if (marker) map.remove(marker)
  if (infoWin) infoWin.close()
  const pos = [d.x, d.y]
  marker = new AMap.Marker({ position: pos, map, title: d.deviceNo })
  infoWin = new AMap.InfoWindow({ content: `<div style="padding:4px 8px;font-size:13px;line-height:1.8;"><b>${d.deviceNo}</b> | ${d.groupName}<br>速度：${d.speed} km/h | 里程：${d.mileage} km | 电量：${d.electricity}%</div>`, offset: new AMap.Pixel(0, -35) })
  marker.on('click', () => infoWin.open(map, marker.getPosition()))
  infoWin.open(map, pos)
  map.setCenter(pos); map.setZoom(15)
}

// ===== 轨迹 =====
async function fetchTrajectory() {
  clearTrajectory()
  if (!selectedNo.value || !tStartTime.value || !tEndTime.value) return
  tLoading.value = true
  try {
    const st = new Date(tStartTime.value).getTime(), et = new Date(tEndTime.value).getTime()
    const res = await fetch(`${API_BASE}/api/getPlyLocus`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ startTime: st, endTime: et, carNo: null, deviceNo: selectedNo.value, returnCoord: 'GCJ-02' }) })
    const json = await res.json()
    if (json.code !== 200 || !json.data?.length) { alert('该时间段无轨迹数据'); return }
    const pts = json.data; trajectory.value = pts
    const first = pts[0], last = pts[pts.length - 1]
    totalMileage.value = Math.max(0, (last.mileage || 0) - (first.mileage || 0))
    const near = (a, b) => Math.abs(a.x - b.x) < 0.0001 && Math.abs(a.y - b.y) < 0.0001
    parkPoints.value = pts.filter(p => (p.parkDuration > 0 || (p.deviceStatus === 4 && p.speed === 0)) && !near(p, first) && !near(p, last))

    polyline = new AMap.Polyline({ path: pts.map(p => [p.x, p.y]), map, strokeColor: '#5b8def', strokeWeight: 12, strokeOpacity: 0.8, lineJoin: 'round', lineCap: 'round', showDir: true })
    startMarker = new AMap.Marker({ position: [first.x, first.y], map, icon: startIcon })
    startMarker.on('click', () => new AMap.InfoWindow({ content: `<div style="padding:4px 8px;font-size:13px;"><b>起点</b><br>${new Date(first.gpsTime).toLocaleString()}</div>`, offset: new AMap.Pixel(0, -30) }).open(map, startMarker.getPosition()))
    endMarker = new AMap.Marker({ position: [last.x, last.y], map, icon: endIcon })
    endMarker.on('click', () => new AMap.InfoWindow({ content: `<div style="padding:4px 8px;font-size:13px;"><b>终点</b><br>${new Date(last.gpsTime).toLocaleString()}</div>`, offset: new AMap.Pixel(0, -30) }).open(map, endMarker.getPosition()))
    parkMarkers = parkPoints.value.map(p => {
      const m = new AMap.Marker({ position: [p.x, p.y], map, icon: parkIcon })
      const dur = p.parkDuration || 0, ds = dur >= 3600 ? `${(dur / 3600).toFixed(1)}h` : dur >= 60 ? `${Math.floor(dur / 60)}min` : `${dur}s`
      m.on('click', () => new AMap.InfoWindow({ content: `<div style="padding:2px 8px;font-size:13px;">停车 ${ds}<br>${new Date(p.gpsTime).toLocaleString()}</div>`, offset: new AMap.Pixel(0, -26) }).open(map, m.getPosition()))
      return m
    })
    map.setFitView([polyline], false, [60, 40, 60, 220])
    animIndex.value = 0
  } catch (e) { console.error(e); alert('查询失败') }
  finally { tLoading.value = false }
}

function clearTrajectory() {
  stopAnim()
  if (polyline) { map.remove(polyline); polyline = null }
  if (startMarker) { map.remove(startMarker); startMarker = null }
  if (endMarker) { map.remove(endMarker); endMarker = null }
  parkMarkers.forEach(m => map.remove(m)); parkMarkers = []
  if (carMarker) { map.remove(carMarker); carMarker = null }
  if (growingPolyline) { map.remove(growingPolyline); growingPolyline = null }
  trajectory.value = []; parkPoints.value = []; totalMileage.value = 0; animIndex.value = 0
}

// ===== 动画 =====
function togglePlay() { playing.value ? stopAnim() : startAnim() }
function startAnim() {
  if (!trajectory.value.length) return
  playing.value = true
  if (polyline) polyline.hide()
  if (!growingPolyline) growingPolyline = new AMap.Polyline({ path: [], map, strokeColor: '#ff6600', strokeWeight: 12, strokeOpacity: 0.9, lineJoin: 'round', lineCap: 'round', showDir: true })
  runFrame()
}
function stopAnim() { playing.value = false; if (animTimer) { clearTimeout(animTimer); animTimer = null } }
function runFrame() {
  if (!playing.value) return
  animIndex.value = Math.min(animIndex.value + 1, trajectory.value.length - 1)
  moveCar()
  if (animIndex.value >= trajectory.value.length - 1) { stopAnim(); return }
  animTimer = setTimeout(runFrame, frameInterval.value)
}
function moveCar() {
  const p = trajectory.value[animIndex.value], pos = [p.x, p.y]
  if (!carMarker) {
    carMarker = new AMap.Marker({ position: pos, map,
      icon: new AMap.Icon({ size: new AMap.Size(40, 24),
        image: 'data:image/svg+xml,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 24" width="40" height="24"><defs><filter id="s"><feDropShadow dx="0" dy="1" stdDeviation="1" flood-opacity="0.3"/></filter></defs><rect x="4" y="5" width="32" height="14" rx="5" ry="5" fill="#ff6600" stroke="#fff" stroke-width="1.5" filter="url(#s)"/><path d="M4,9 L0,7 L0,17 L4,15 Z" fill="#ff6600" stroke="#fff" stroke-width="1.5"/><rect x="26" y="7" width="6" height="10" rx="2" fill="rgba(255,255,255,0.3)"/><rect x="8" y="7" width="5" height="10" rx="2" fill="rgba(255,255,255,0.2)"/><rect x="16" y="3" width="3" height="2" rx="1" fill="#fff" opacity="0.7"/><rect x="16" y="19" width="3" height="2" rx="1" fill="#fff" opacity="0.7"/><rect x="15" y="8" width="10" height="8" rx="3" fill="rgba(255,255,255,0.15)"/></svg>'),
        imageSize: new AMap.Size(40, 24), anchor: 'center' }),
      zIndex: 200, angle: p.directionDegree || 0 })
  } else { carMarker.setPosition(pos); carMarker.setAngle(p.directionDegree || 0) }
  if (growingPolyline) growingPolyline.setPath(trajectory.value.slice(0, animIndex.value + 1).map(pt => [pt.x, pt.y]))
}
function seekTo(e) { animIndex.value = Math.floor(Number(e.target.value) / 1000 * (trajectory.value.length - 1)); moveCar() }
function speedUp() { frameInterval.value = Math.max(100, frameInterval.value - 100) }
function slowDown() { frameInterval.value = Math.min(2000, frameInterval.value + 100) }
</script>

<style scoped>
.monitor-page { display: flex; flex-direction: column; height: calc(100vh - 42px - 48px - 24px); }

.top-bar {
  display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
  padding: 8px 14px; background: var(--bg-card);
  border: 1px solid var(--border); border-radius: 8px 8px 0 0; flex-shrink: 0;
}
.top-label { font-weight: 600; font-size: 0.85rem; }
.bar-divider { color: var(--border); }
.bar-info { color: var(--text-secondary); font-size: 0.78rem; }
.dev-select {
  padding: 5px 10px; border: 1px solid var(--border); border-radius: 4px;
  background: var(--bg-primary); color: var(--text-primary);
  font-size: 0.82rem; outline: none; min-width: 220px;
}
.dev-select:focus { border-color: var(--accent); }
.time-input {
  width: 148px; padding: 4px 6px;
  border: 1px solid var(--border); border-radius: 4px;
  background: var(--bg-primary); color: var(--text-primary); font-size: 0.78rem; outline: none;
}
.time-input:focus { border-color: var(--accent); }
.btn {
  padding: 5px 12px; border: 1px solid var(--border); border-radius: 4px;
  background: var(--bg-hover); color: var(--text-primary); cursor: pointer;
  font-size: 0.8rem; transition: all 0.15s ease; white-space: nowrap;
}
.btn:hover { background: #333; }
.btn-primary { background: var(--accent); border-color: var(--accent); color: #fff; }
.btn-primary:hover { filter: brightness(1.15); }
.btn:disabled { opacity: 0.5; cursor: not-allowed; }

.monitor-body { flex: 1; display: flex; gap: 0; min-height: 0; }
.left-col {
  flex: 1.5; display: flex; flex-direction: column; gap: 0;
  border: 1px solid var(--border); border-top: none; border-right: none;
  border-radius: 0 0 0 8px; overflow: hidden;
}
.right-col {
  flex: 1; min-width: 260px;
  border: 1px solid var(--border); border-top: none; border-radius: 0 0 8px 0; overflow: hidden;
}

.card { display: flex; flex-direction: column; background: var(--bg-card); }
.card-header { padding: 8px 12px; border-bottom: 1px solid var(--border); font-weight: 600; font-size: 0.85rem; }
.map-card { flex: 2; }
.map-wrap { flex: 1; display: flex; }
.map-box { flex: 1; }
.status-card { flex: 1; border-top: 1px solid var(--border); }

.status-placeholder { flex: 1; display: flex; align-items: center; justify-content: center; color: var(--text-muted); font-size: 0.82rem; padding: 20px; }
.right-card { flex: 1; }
.card-empty { flex: 1; display: flex; align-items: center; justify-content: center; color: var(--text-muted); font-size: 0.82rem; }

/* 轨迹面板 */
.traj-panel {
  width: 160px; min-width: 160px;
  background: var(--bg-card); border-left: 1px solid var(--border);
  display: flex; flex-direction: column; align-items: center;
  padding: 8px 6px; gap: 8px; overflow-y: auto;
}
.speedo { width: 130px; height: 82px; }
.speedo-svg { width: 100%; height: 100%; }
.info-lines { width: 100%; display: flex; flex-direction: column; gap: 3px; }
.info-line { display: flex; justify-content: space-between; font-size: 0.72rem; color: var(--text-secondary); padding: 2px 5px; background: var(--bg-primary); border-radius: 3px; }
.info-line span:last-child { color: #fff; font-weight: 500; }
.play-controls { display: flex; align-items: center; gap: 6px; }
.ctrl-btn { width: 26px; height: 26px; border: 1px solid var(--border); border-radius: 50%; background: var(--bg-primary); color: #fff; cursor: pointer; font-size: 0.75rem; display: flex; align-items: center; justify-content: center; }
.ctrl-btn:hover { background: #333; }
.play-btn { width: 34px; height: 34px; font-size: 0.95rem; background: var(--accent); border-color: var(--accent); }
.speed-label { font-size: 0.72rem; color: var(--accent); font-weight: 600; }
.progress-bar { width: 100%; height: 4px; -webkit-appearance: none; appearance: none; background: #333; border-radius: 2px; outline: none; cursor: pointer; }
.progress-bar::-webkit-slider-thumb { -webkit-appearance: none; appearance: none; width: 14px; height: 14px; border-radius: 50%; background: var(--accent); cursor: pointer; border: 2px solid #fff; }
.progress-bar::-moz-range-thumb { width: 14px; height: 14px; border-radius: 50%; background: var(--accent); cursor: pointer; border: 2px solid #fff; }
</style>
