<template>
  <div class="layout">
    <!-- 侧边栏 -->
    <aside class="sidebar" :class="{ collapsed }">
      <div class="sidebar-header">
        <div class="logo" v-if="!collapsed">
          <span class="logo-icon">🤖</span>
          <div class="logo-text">
            <div class="logo-title">智能辅导系统</div>
            <div class="logo-sub">学生学习中心</div>
          </div>
        </div>
        <span v-else class="logo-icon-small">🤖</span>
      </div>

      <nav class="nav-menu">
        <router-link
          v-for="item in menuItems"
          :key="item.path"
          :to="item.path"
          class="nav-item"
          :class="{ active: isActive(item.path) }"
        >
          <el-icon><component :is="item.icon" /></el-icon>
          <span v-if="!collapsed" class="nav-label">{{ item.label }}</span>
        </router-link>
      </nav>

      <div class="sidebar-footer">
        <div class="user-info" v-if="!collapsed">
          <el-avatar :size="32" class="user-avatar">{{ user?.real_name?.[0] }}</el-avatar>
          <div class="user-detail">
            <div class="user-name">{{ user?.real_name }}</div>
            <div class="user-role">学生</div>
          </div>
        </div>
        <el-button
          text
          class="logout-btn"
          @click="handleLogout"
          title="退出登录"
        >
          <el-icon><SwitchButton /></el-icon>
        </el-button>
      </div>
    </aside>

    <!-- 折叠按钮 -->
    <button class="collapse-btn" @click="collapsed = !collapsed">
      <el-icon><ArrowLeft v-if="!collapsed" /><ArrowRight v-else /></el-icon>
    </button>

    <!-- 主内容区 -->
    <main class="main-content">
      <div class="content-wrapper">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { ElMessageBox } from 'element-plus'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const user = authStore.user
const collapsed = ref(false)

const menuItems = [
  { path: '/student/dashboard', label: '学习总览', icon: 'HomeFilled' },
  { path: '/student/chat', label: 'AI助学对话', icon: 'ChatDotRound' },
  { path: '/student/chapters', label: '知识考点', icon: 'Collection' },
  { path: '/student/practice', label: '练习刷题', icon: 'EditPen' },
  { path: '/student/exam', label: '模拟考试', icon: 'Tickets' },
  { path: '/student/wrong', label: '错题本', icon: 'Notebook' },
  { path: '/student/codelab', label: 'Python编程', icon: 'Monitor' },
  { path: '/student/path', label: '学习地图', icon: 'Guide' },
  { path: '/student/progress', label: '学习进度', icon: 'TrendCharts' },
  { path: '/student/assignments', label: '我的作业', icon: 'Document' },
  { path: '/student/classes', label: '我的班级', icon: 'School' },
]

function isActive(path: string) {
  return route.path.startsWith(path)
}

async function handleLogout() {
  await ElMessageBox.confirm('确定要退出登录吗？', '提示', { type: 'warning' })
  authStore.logout()
  router.push('/login')
}
</script>

<style scoped>
.layout {
  display: flex;
  height: 100vh;
  overflow: hidden;
  background: var(--bg);
}

.sidebar {
  width: 220px;
  background: var(--sidebar-bg);
  display: flex;
  flex-direction: column;
  transition: width 0.3s ease;
  flex-shrink: 0;
  position: relative;
  z-index: 100;
}

.sidebar.collapsed { width: 64px; }

.sidebar-header {
  padding: 20px 16px;
  border-bottom: 1px solid rgba(255,255,255,0.05);
  display: flex;
  align-items: center;
  min-height: 72px;
}

.logo {
  display: flex;
  align-items: center;
  gap: 10px;
}

.logo-icon { font-size: 32px; }
.logo-icon-small { font-size: 32px; }

.logo-title {
  font-size: 16px;
  font-weight: 700;
  color: white;
}

.logo-sub {
  font-size: 11px;
  color: rgba(255,255,255,0.4);
  margin-top: 2px;
}

.nav-menu {
  flex: 1;
  padding: 12px 8px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  overflow-y: auto;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  border-radius: 8px;
  color: var(--sidebar-text);
  text-decoration: none;
  font-size: 14px;
  transition: all 0.2s;
  white-space: nowrap;
  overflow: hidden;
}

.nav-item:hover {
  background: rgba(255,255,255,0.08);
  color: white;
}

.nav-item.active {
  background: var(--primary);
  color: white;
  font-weight: 500;
}

.nav-item .el-icon { font-size: 18px; flex-shrink: 0; }

.sidebar-footer {
  padding: 12px 8px 16px;
  border-top: 1px solid rgba(255,255,255,0.05);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.user-avatar {
  background: var(--primary);
  color: white;
  font-size: 14px;
  flex-shrink: 0;
}

.user-name {
  font-size: 13px;
  color: white;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.user-role {
  font-size: 11px;
  color: rgba(255,255,255,0.4);
}

.logout-btn { color: rgba(255,255,255,0.4) !important; }
.logout-btn:hover { color: white !important; }

.collapse-btn {
  position: fixed;
  left: 220px;
  top: 50%;
  transform: translateY(-50%);
  width: 20px;
  height: 40px;
  background: var(--sidebar-bg);
  border: none;
  border-radius: 0 6px 6px 0;
  color: rgba(255,255,255,0.5);
  cursor: pointer;
  transition: left 0.3s ease;
  z-index: 101;
  display: flex;
  align-items: center;
  justify-content: center;
}

.sidebar.collapsed ~ .collapse-btn { left: 64px; }

.main-content {
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;
}

.content-wrapper {
  max-width: 1400px;
  padding: 24px;
  min-height: 100%;
}

.fade-enter-active,
.fade-leave-active { transition: opacity 0.2s ease; }
.fade-enter-from,
.fade-leave-to { opacity: 0; }
</style>
