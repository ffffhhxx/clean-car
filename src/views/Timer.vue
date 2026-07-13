<template>
  <div class="timer-page">
    <!-- 时间显示 -->
    <div class="time-display" :class="{ active: isHolding }">
      <span class="time-text">{{ formattedTime }}</span>
      <span class="time-ms">{{ milliseconds }}</span>
    </div>

    <!-- 按住计时按钮 -->
    <div class="button-wrapper">
      <div class="glow-ring" :class="{ spinning: isHolding }"></div>
      <div class="particles" v-if="isHolding">
        <span v-for="i in 12" :key="i" class="particle" :style="particleStyle(i)"></span>
      </div>
      <button
        class="hold-btn"
        :class="{ holding: isHolding }"
        @mousedown.prevent="startHold"
        @mouseup.prevent="endHold"
        @mouseleave.prevent="endHold"
        @touchstart.prevent="startHold"
        @touchend.prevent="endHold"
      >
        <span class="btn-icon">{{ isHolding ? '⏸' : '▶' }}</span>
        <span class="btn-label">{{ isHolding ? '计时中...' : '按住计时' }}</span>
      </button>
    </div>

    <!-- 操作按钮 -->
    <div class="actions">
      <button class="action-btn reset" @click="resetTimer" :disabled="elapsed === 0 && records.length === 0">
        ↺ 重置全部
      </button>
      <button class="action-btn clear" @click="clearRecords" :disabled="records.length === 0">
        🗑 清除记录
      </button>
    </div>

    <!-- 计时记录 -->
    <div class="records" v-if="records.length > 0">
      <h2 class="records-title">📋 计时记录（共 {{ records.length }} 条）</h2>
      <TransitionGroup name="record" tag="ul" class="record-list">
        <li v-for="(rec, idx) in records" :key="rec.id" class="record-item">
          <span class="record-index">#{{ idx + 1 }}</span>
          <span class="record-duration">{{ formatDuration(rec.duration) }}</span>
          <span class="record-time">{{ rec.time }}</span>
          <button class="record-del" @click="removeRecord(rec.id)">×</button>
        </li>
      </TransitionGroup>
    </div>

    <div class="empty-hint" v-else>
      <p>👆 按住上方按钮开始计时，松开后自动记录</p>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onBeforeUnmount } from 'vue'

const isHolding = ref(false)
const elapsed = ref(0)
const records = ref([])
let startTime = 0
let beforeHold = 0
let timer = null
let recordIdCounter = 0

const totalSeconds = computed(() => Math.floor(elapsed.value / 1000))
const minutes = computed(() => Math.floor(totalSeconds.value / 60))
const seconds = computed(() => totalSeconds.value % 60)
const formattedTime = computed(() => {
  const m = String(minutes.value).padStart(2, '0')
  const s = String(seconds.value).padStart(2, '0')
  return `${m}:${s}`
})
const milliseconds = computed(() => {
  return `.${String(Math.floor((elapsed.value % 1000) / 10)).padStart(2, '0')}`
})

function formatDuration(ms) {
  const m = Math.floor(ms / 60000)
  const s = Math.floor((ms % 60000) / 1000)
  const ds = Math.floor((ms % 1000) / 10)
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}.${String(ds).padStart(2, '0')}`
}

function startHold() {
  if (isHolding.value) return
  isHolding.value = true
  beforeHold = elapsed.value
  startTime = performance.now()
  tick()
}

function endHold() {
  if (!isHolding.value) return
  isHolding.value = false
  cancelAnimationFrame(timer)
  const duration = elapsed.value - beforeHold
  if (duration >= 100) {
    records.value.unshift({
      id: ++recordIdCounter,
      duration,
      time: new Date().toLocaleTimeString('zh-CN', { hour12: false }),
    })
  }
}

function tick() {
  const now = performance.now()
  elapsed.value = beforeHold + (now - startTime)
  timer = requestAnimationFrame(tick)
}

function resetTimer() {
  isHolding.value = false
  cancelAnimationFrame(timer)
  elapsed.value = 0
  beforeHold = 0
}

function clearRecords() {
  records.value = []
}

function removeRecord(id) {
  records.value = records.value.filter(r => r.id !== id)
}

onBeforeUnmount(() => {
  cancelAnimationFrame(timer)
})

function particleStyle(i) {
  const angle = (i / 12) * 360 + (elapsed.value / 10) % 360
  const distance = 80 + Math.sin(elapsed.value / 500 + i) * 15
  return {
    '--angle': `${angle}deg`,
    '--dist': `${distance}px`,
    '--delay': `${i * 0.05}s`,
    '--size': `${4 + Math.random() * 4}px`,
  }
}
</script>

<style scoped>
.timer-page {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 20px;
  padding-top: 20px;
}

.time-display {
  display: flex;
  align-items: baseline;
  gap: 2px;
  padding: 16px 36px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 16px;
  transition: all 0.35s ease;
}
.time-display.active {
  border-color: rgba(91, 141, 239, 0.4);
  box-shadow: 0 0 30px rgba(91, 141, 239, 0.12), inset 0 0 30px rgba(91, 141, 239, 0.04);
}
.time-text {
  font-size: 3.6rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  letter-spacing: 4px;
}
.time-ms {
  font-size: 1.8rem;
  font-weight: 400;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}

.button-wrapper {
  position: relative;
  width: 200px;
  height: 200px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 8px 0;
}

.glow-ring {
  position: absolute;
  inset: -12px;
  border-radius: 50%;
  background: conic-gradient(
    from 0deg,
    transparent,
    rgba(91, 141, 239, 0.08),
    rgba(120, 80, 220, 0.15),
    rgba(80, 180, 255, 0.08),
    transparent
  );
  mask: radial-gradient(circle, transparent 58%, black 62%, black 68%, transparent 72%);
  -webkit-mask: radial-gradient(circle, transparent 58%, black 62%, black 68%, transparent 72%);
  transition: opacity 0.3s ease;
  opacity: 0;
}
.glow-ring.spinning {
  opacity: 1;
  animation: spin 2s linear infinite;
}
@keyframes spin {
  to { transform: rotate(360deg); }
}

.particles {
  position: absolute;
  inset: 0;
  pointer-events: none;
}
.particle {
  position: absolute;
  top: 50%;
  left: 50%;
  width: var(--size);
  height: var(--size);
  border-radius: 50%;
  background: radial-gradient(circle, rgba(120, 180, 255, 0.9), rgba(140, 100, 255, 0.3));
  box-shadow: 0 0 6px rgba(120, 160, 255, 0.7);
  animation: particle-fly 0.8s ease-out infinite;
  animation-delay: var(--delay);
  opacity: 0;
}
@keyframes particle-fly {
  0% {
    transform: translate(-50%, -50%) rotate(var(--angle)) translateY(0);
    opacity: 0.9;
  }
  100% {
    transform: translate(-50%, -50%) rotate(var(--angle)) translateY(calc(var(--dist) * -1));
    opacity: 0;
  }
}

.hold-btn {
  position: relative;
  z-index: 2;
  width: 140px;
  height: 140px;
  border-radius: 50%;
  border: 3px solid rgba(255, 255, 255, 0.12);
  background: radial-gradient(circle at 40% 35%, #1e1e30, #12121e);
  color: var(--text-primary);
  cursor: pointer;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  user-select: none;
  -webkit-user-select: none;
  transition: transform 0.15s ease, border-color 0.4s ease, box-shadow 0.4s ease, background 0.4s ease;
}
.hold-btn:hover {
  border-color: rgba(255, 255, 255, 0.2);
}
.hold-btn.holding {
  transform: scale(1.06);
  border-color: rgba(91, 141, 239, 0.6);
  box-shadow:
    0 0 25px rgba(91, 141, 239, 0.35),
    0 0 60px rgba(100, 80, 220, 0.25),
    0 0 100px rgba(80, 180, 255, 0.15),
    inset 0 0 30px rgba(91, 141, 239, 0.08);
  animation: pulse-glow 1.2s ease-in-out infinite;
}
.btn-icon { font-size: 2rem; transition: transform 0.2s ease; }
.hold-btn.holding .btn-icon { transform: scale(1.1); }
.btn-label {
  font-size: 0.85rem;
  font-weight: 500;
  letter-spacing: 1px;
  color: var(--text-muted);
  transition: color 0.3s ease;
}
.hold-btn.holding .btn-label { color: #90b8ff; }

@keyframes pulse-glow {
  0%, 100% {
    box-shadow:
      0 0 25px rgba(91, 141, 239, 0.35),
      0 0 60px rgba(100, 80, 220, 0.25),
      0 0 100px rgba(80, 180, 255, 0.15),
      inset 0 0 30px rgba(91, 141, 239, 0.08);
  }
  50% {
    box-shadow:
      0 0 40px rgba(91, 141, 239, 0.5),
      0 0 80px rgba(100, 80, 220, 0.38),
      0 0 130px rgba(80, 180, 255, 0.25),
      inset 0 0 45px rgba(91, 141, 239, 0.13);
  }
}

.actions {
  display: flex;
  gap: 16px;
}
.action-btn {
  padding: 10px 22px;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--bg-card);
  color: var(--text-secondary);
  cursor: pointer;
  font-size: 0.9rem;
  transition: all 0.25s ease;
}
.action-btn:hover:not(:disabled) {
  background: var(--bg-hover);
  border-color: #555;
}
.action-btn:disabled {
  opacity: 0.3;
  cursor: not-allowed;
}

.records {
  width: 100%;
  max-width: 420px;
}
.records-title {
  font-size: 0.95rem;
  font-weight: 500;
  color: var(--text-muted);
  margin-bottom: 10px;
}
.record-list {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.record-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 14px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 8px;
  transition: all 0.3s ease;
}
.record-item:hover { background: var(--bg-hover); }
.record-index {
  color: var(--text-muted);
  font-size: 0.78rem;
  min-width: 24px;
}
.record-duration {
  flex: 1;
  font-size: 1.1rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.record-time {
  color: var(--text-muted);
  font-size: 0.8rem;
}
.record-del {
  width: 24px;
  height: 24px;
  border: none;
  border-radius: 50%;
  background: transparent;
  color: var(--text-muted);
  cursor: pointer;
  font-size: 1rem;
  transition: all 0.2s ease;
}
.record-del:hover {
  background: rgba(224, 85, 85, 0.2);
  color: var(--danger);
}

.record-enter-active { transition: all 0.4s ease; }
.record-enter-from { opacity: 0; transform: translateY(-12px) scale(0.95); }
.record-leave-active { transition: all 0.3s ease; }
.record-leave-to { opacity: 0; transform: translateX(30px); }

.empty-hint {
  color: var(--text-muted);
  text-align: center;
  margin-top: 8px;
  font-size: 0.95rem;
}
</style>
