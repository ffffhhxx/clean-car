<template>
  <div class="home">
    <h1 class="home-title">首页</h1>
    <p class="home-sub">欢迎使用 Demo 管理系统</p>
  </div>
</template>

<style scoped>
.home {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 60vh;
  gap: 12px;
}
.home-title {
  font-size: 2.4rem;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: 4px;
}
.home-sub {
  color: var(--text-muted);
  font-size: 1rem;
}
</style>
