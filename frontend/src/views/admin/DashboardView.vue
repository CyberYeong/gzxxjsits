<template>
  <div class="admin-dashboard">
    <div class="page-header">
      <div>
        <h1 class="page-title">系统概览</h1>
        <p class="page-subtitle">高中信息技术智能辅导系统 · 管理后台</p>
      </div>
      <el-tag type="success" size="large">系统运行正常</el-tag>
    </div>

    <!-- 统计卡片 -->
    <div class="stats-grid">
      <div v-for="stat in stats" :key="stat.label" class="stat-card" :style="{ '--c': stat.color }">
        <div class="stat-icon">{{ stat.icon }}</div>
        <div class="stat-info">
          <div class="stat-val">{{ stat.value }}</div>
          <div class="stat-lab">{{ stat.label }}</div>
        </div>
      </div>
    </div>

    <div class="dash-grid">
      <!-- 用户分布 -->
      <div class="card">
        <h3 class="card-title">用户角色分布</h3>
        <div class="role-bars">
          <div class="role-bar-row" v-for="role in roleDistribution" :key="role.label">
            <div class="role-label">{{ role.icon }} {{ role.label }}</div>
            <div class="bar-wrap">
              <div class="bar-fill" :style="{ width: role.pct + '%', background: role.color }"></div>
            </div>
            <div class="bar-num">{{ role.count }}</div>
          </div>
        </div>
      </div>

      <!-- 快捷管理 -->
      <div class="card">
        <h3 class="card-title">快捷管理</h3>
        <div class="quick-grid">
          <div
            v-for="action in quickActions"
            :key="action.label"
            class="quick-card"
            :style="{ background: action.bg }"
            @click="$router.push(action.path)"
          >
            <div class="quick-icon">{{ action.icon }}</div>
            <div class="quick-label">{{ action.label }}</div>
          </div>
        </div>
      </div>

      <!-- 智能体状态 -->
      <div class="card agents-card">
        <h3 class="card-title">🤖 智能体运行状态</h3>
        <div class="agents-list">
          <div v-for="agent in agents" :key="agent.name" class="agent-row">
            <div class="agent-dot" :class="agent.status"></div>
            <div class="agent-name">{{ agent.label }}</div>
            <el-tag :type="agent.status === 'active' ? 'success' : 'info'" size="small">
              {{ agent.status === 'active' ? '运行中' : '待机' }}
            </el-tag>
            <div class="agent-model">{{ agent.model }}</div>
          </div>
        </div>
      </div>

      <!-- 最近日志 -->
      <div class="card logs-card">
        <h3 class="card-title">最近系统日志</h3>
        <div class="log-list">
          <div v-for="log in recentLogs" :key="log.id" class="log-item">
            <el-tag :type="log.status === 'success' ? 'success' : 'danger'" size="small">
              {{ log.status }}
            </el-tag>
            <span class="log-action">{{ log.action }}</span>
            <span class="log-time">{{ log.created_at?.slice(5, 16) }}</span>
          </div>
          <div v-if="recentLogs.length === 0" class="log-empty">暂无日志</div>
        </div>
        <el-button text size="small" @click="$router.push('/admin/logs')">查看全部</el-button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { adminApi } from '@/api/index'

const stats = ref([
  { label: '总用户数', value: '0', icon: '👥', color: '#409EFF' },
  { label: '学生人数', value: '0', icon: '🎓', color: '#67C23A' },
  { label: '教师人数', value: '0', icon: '👨‍🏫', color: '#E6A23C' },
  { label: '题库总题数', value: '0', icon: '📝', color: '#F56C6C' },
  { label: 'AI对话总数', value: '0', icon: '💬', color: '#9B59B6' },
  { label: '教学资源数', value: '0', icon: '📚', color: '#1ABC9C' },
])

const roleDistribution = ref([
  { label: '学生', icon: '🎓', count: 0, pct: 0, color: '#67C23A' },
  { label: '教师', icon: '👨‍🏫', count: 0, pct: 0, color: '#E6A23C' },
  { label: '管理员', icon: '⚙️', count: 0, pct: 0, color: '#F56C6C' },
])

const agents = ref([
  { name: 'dispatch', label: '🔀 调度智能体', status: 'active', model: '加载中...' },
  { name: 'learning', label: '📚 学习智能体', status: 'active', model: '加载中...' },
  { name: 'teaching', label: '👨‍🏫 教学智能体', status: 'active', model: '加载中...' },
  { name: 'system', label: '⚙️ 系统智能体', status: 'active', model: '加载中...' },
])

const recentLogs = ref<any[]>([])

const quickActions = [
  { icon: '👥', label: '用户管理', path: '/admin/users', bg: 'linear-gradient(135deg, #667eea, #764ba2)' },
  { icon: '📚', label: '知识库', path: '/admin/knowledge', bg: 'linear-gradient(135deg, #4facfe, #00f2fe)' },
  { icon: '🤖', label: '智能体', path: '/admin/agents', bg: 'linear-gradient(135deg, #43e97b, #38f9d7)' },
  { icon: '📋', label: '系统日志', path: '/admin/logs', bg: 'linear-gradient(135deg, #fa709a, #fee140)' },
]

onMounted(async () => {
  try {
    const res = await adminApi.getStats()
    const u = res.users
    const c = res.content
    stats.value[0].value = String(u.total)
    stats.value[1].value = String(u.students)
    stats.value[2].value = String(u.teachers)
    stats.value[3].value = String(c.questions)
    stats.value[4].value = String(c.chat_messages)
    stats.value[5].value = String(c.resources)

    roleDistribution.value[0].count = u.students
    roleDistribution.value[1].count = u.teachers
    roleDistribution.value[2].count = u.admins
    const total = u.total || 1
    roleDistribution.value[0].pct = Math.round((u.students / total) * 100)
    roleDistribution.value[1].pct = Math.round((u.teachers / total) * 100)
    roleDistribution.value[2].pct = Math.round((u.admins / total) * 100)
  } catch {}

  try {
    const logRes = await adminApi.getLogs({ limit: 10 })
    recentLogs.value = logRes.logs || []
  } catch {}

  // 动态加载智能体模型配置
  try {
    const configRes = await adminApi.getAgentConfigs() as any
    const configs = configRes.configs || []
    for (const cfg of configs) {
      const agent = agents.value.find(a => a.name === cfg.agent_name)
      if (agent) {
        agent.model = cfg.model_name || '未知模型'
        agent.status = cfg.is_enabled !== false ? 'active' : 'idle'
      }
    }
  } catch {}
})
</script>

<style scoped>
.admin-dashboard { max-width: 1400px; }

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 24px;
}

.page-title { font-size: 22px; font-weight: 700; color: var(--text-primary); }
.page-subtitle { font-size: 13px; color: var(--text-secondary); margin-top: 4px; }

.stats-grid {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 14px;
  margin-bottom: 24px;
}

.stat-card {
  background: white;
  border-radius: var(--radius);
  padding: 16px;
  display: flex;
  align-items: center;
  gap: 12px;
  box-shadow: var(--shadow);
  border-top: 3px solid var(--c);
}

.stat-icon { font-size: 28px; }
.stat-val { font-size: 22px; font-weight: 700; color: var(--text-primary); }
.stat-lab { font-size: 11px; color: var(--text-secondary); margin-top: 2px; }

.dash-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}

.card {
  background: white;
  border-radius: var(--radius);
  padding: 20px;
  box-shadow: var(--shadow);
  border: 1px solid var(--border);
}

.card-title { font-size: 15px; font-weight: 600; color: var(--text-primary); margin-bottom: 16px; }

.role-bars { display: flex; flex-direction: column; gap: 14px; }
.role-bar-row { display: flex; align-items: center; gap: 10px; }
.role-label { width: 65px; font-size: 13px; color: var(--text-primary); }
.bar-wrap { flex: 1; height: 10px; background: #f0f2f5; border-radius: 5px; overflow: hidden; }
.bar-fill { height: 100%; border-radius: 5px; transition: width 0.6s ease; }
.bar-num { width: 30px; text-align: right; font-size: 13px; font-weight: 500; }

.quick-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.quick-card {
  padding: 20px;
  border-radius: 10px;
  cursor: pointer;
  text-align: center;
  color: white;
  transition: all 0.2s;
}

.quick-card:hover { transform: translateY(-2px); box-shadow: 0 6px 20px rgba(0,0,0,0.15); }
.quick-icon { font-size: 28px; margin-bottom: 6px; }
.quick-label { font-size: 13px; font-weight: 500; }

.agents-card, .logs-card { grid-column: span 1; }

.agents-list { display: flex; flex-direction: column; gap: 12px; }
.agent-row { display: flex; align-items: center; gap: 10px; }

.agent-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}

.agent-dot.active { background: #67C23A; box-shadow: 0 0 6px #67C23A; }
.agent-dot.idle { background: #909399; }

.agent-name { flex: 1; font-size: 13px; color: var(--text-primary); }
.agent-model { font-size: 11px; color: var(--text-secondary); }

.log-list { display: flex; flex-direction: column; gap: 8px; margin-bottom: 12px; max-height: 200px; overflow-y: auto; }
.log-item { display: flex; align-items: center; gap: 8px; }
.log-action { flex: 1; font-size: 12px; color: var(--text-primary); }
.log-time { font-size: 11px; color: var(--text-secondary); }
.log-empty { color: var(--text-secondary); font-size: 13px; text-align: center; padding: 16px; }

@media (max-width: 1200px) {
  .stats-grid { grid-template-columns: repeat(3, 1fr); }
}

@media (max-width: 768px) {
  .stats-grid { grid-template-columns: repeat(2, 1fr); }
  .dash-grid { grid-template-columns: 1fr; }
}
</style>
