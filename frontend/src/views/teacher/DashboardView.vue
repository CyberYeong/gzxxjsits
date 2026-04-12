<template>
  <div class="teacher-dashboard">
    <div class="page-header">
      <div>
        <h1 class="page-title">教学总览</h1>
        <p class="page-subtitle">{{ greeting }}，{{ user?.real_name }} 老师</p>
      </div>
      <el-button type="primary" @click="$router.push('/teacher/chat')">
        <el-icon><ChatDotRound /></el-icon>
        AI教学助手
      </el-button>
    </div>

    <!-- 统计卡片 -->
    <div class="stats-grid">
      <div v-for="stat in stats" :key="stat.label" class="stat-card" :style="{ '--card-color': stat.color }">
        <div class="stat-icon">{{ stat.icon }}</div>
        <div class="stat-content">
          <div class="stat-value">{{ stat.value }}</div>
          <div class="stat-label">{{ stat.label }}</div>
        </div>
        <div class="stat-trend" :class="stat.trendUp ? 'up' : 'down'">
          {{ stat.trend }}
        </div>
      </div>
    </div>

    <div class="content-grid">
      <!-- 班级列表 -->
      <div class="card">
        <div class="section-header">
          <h3>我的班级</h3>
          <el-button size="small" @click="$router.push('/teacher/classes')">管理班级</el-button>
        </div>
        <div v-if="classes.length === 0" class="empty-hint">
          <el-empty description="暂无班级，点击管理班级创建" :image-size="60" />
        </div>
        <div v-else class="class-list">
          <div
            v-for="cls in classes"
            :key="cls.id"
            class="class-item"
            @click="$router.push('/teacher/analytics')"
          >
            <div class="class-icon">📚</div>
            <div class="class-info">
              <div class="class-name">{{ cls.name }}</div>
              <div class="class-meta">{{ cls.member_count }} 名学生</div>
            </div>
            <el-tag type="success" size="small">活跃</el-tag>
          </div>
        </div>
      </div>

      <!-- 快捷操作 -->
      <div class="card">
        <div class="section-header">
          <h3>快捷操作</h3>
        </div>
        <div class="quick-actions">
          <div
            v-for="action in quickActions"
            :key="action.label"
            class="action-card"
            :style="{ background: action.bg }"
            @click="$router.push(action.path)"
          >
            <div class="action-icon">{{ action.icon }}</div>
            <div class="action-label">{{ action.label }}</div>
          </div>
        </div>
      </div>

      <!-- AI教学建议 -->
      <div class="card ai-tips">
        <div class="section-header">
          <h3>🤖 AI教学建议</h3>
          <el-tag type="warning" size="small">今日更新</el-tag>
        </div>
        <div class="tips-list">
          <div v-for="tip in aiTips" :key="tip.id" class="tip-item">
            <div class="tip-icon">{{ tip.icon }}</div>
            <div class="tip-text">{{ tip.text }}</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { teachingApi } from '@/api/index'

const authStore = useAuthStore()
const user = authStore.user

const classes = ref<any[]>([])

const greeting = computed(() => {
  const h = new Date().getHours()
  if (h < 12) return '上午好'
  if (h < 18) return '下午好'
  return '晚上好'
})

const stats = ref([
  { label: '班级总数', value: '0', icon: '🏫', color: '#409EFF', trend: '管理中', trendUp: true },
  { label: '学生总数', value: '0', icon: '🎓', color: '#67C23A', trend: '活跃', trendUp: true },
  { label: '作业完成率', value: '-- %', icon: '📝', color: '#E6A23C', trend: '本周', trendUp: true },
  { label: 'AI对话次数', value: '0', icon: '💬', color: '#F56C6C', trend: '今日', trendUp: false },
])

const quickActions = [
  { icon: '📊', label: '学情分析', path: '/teacher/analytics', bg: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)' },
  { icon: '📋', label: '布置作业', path: '/teacher/assignments', bg: 'linear-gradient(135deg, #f093fb 0%, #f5576c 100%)' },
  { icon: '🏫', label: '班级管理', path: '/teacher/classes', bg: 'linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)' },
  { icon: '🤖', label: 'AI助手', path: '/teacher/chat', bg: 'linear-gradient(135deg, #43e97b 0%, #38f9d7 100%)' },
]

const aiTips = ref([
  { id: 1, icon: '💡', text: '正在获取AI教学建议...' },
])

onMounted(async () => {
  try {
    const res = await teachingApi.getClasses()
    classes.value = res.classes || []
    stats.value[0].value = String(classes.value.length)
    const totalStudents = classes.value.reduce((sum: number, c: any) => sum + (c.member_count || 0), 0)
    stats.value[1].value = String(totalStudents)
  } catch {}

  // 尝试通过 AI 获取动态教学建议（非阻塞，失败时保留默认）
  try {
    const tipRes = await chatApi.send({
      content: '请用3条简短的中文建议帮我分析高中信息技术教学当前应关注的重点，每条20字以内，格式：图标+建议',
    }) as any
    if (tipRes.response) {
      const lines = tipRes.response.split('\n').filter((l: string) => l.trim())
      const icons = ['💡', '📈', '🎯']
      aiTips.value = lines.slice(0, 3).map((line: string, i: number) => ({
        id: i + 1,
        icon: icons[i] || '💡',
        text: line.replace(/^[\d\.\-\*\s]+/, '').trim().slice(0, 60),
      }))
    }
  } catch {
    // AI 不可用时使用默认建议
    aiTips.value = [
      { id: 1, icon: '💡', text: '建议重点复习"算法与问题解决"考点，该考点是近年学业水平考试的高频考点。' },
      { id: 2, icon: '📈', text: 'Python第三方库的练习题数量相对较少，可以通过AI生成更多练习题来丰富题库。' },
      { id: 3, icon: '🎯', text: '定期为学生生成个性化学习路径，可以有效提高学习效率和备考针对性。' },
    ]
  }
})
</script>

<style scoped>
.teacher-dashboard { max-width: 1200px; }

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 24px;
}

.page-title { font-size: 22px; font-weight: 700; color: var(--text-primary); margin-bottom: 4px; }
.page-subtitle { font-size: 13px; color: var(--text-secondary); }

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 24px;
}

.stat-card {
  background: white;
  border-radius: var(--radius);
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 14px;
  box-shadow: var(--shadow);
  border-left: 4px solid var(--card-color);
}

.stat-icon { font-size: 32px; }
.stat-content { flex: 1; }
.stat-value { font-size: 24px; font-weight: 700; color: var(--text-primary); }
.stat-label { font-size: 12px; color: var(--text-secondary); margin-top: 2px; }
.stat-trend { font-size: 12px; color: var(--text-secondary); }

.content-grid {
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

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.section-header h3 { font-size: 15px; font-weight: 600; color: var(--text-primary); }

.class-list { display: flex; flex-direction: column; gap: 10px; }

.class-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  border-radius: 8px;
  background: #f8f9fa;
  cursor: pointer;
  transition: all 0.2s;
}

.class-item:hover { background: #e8f4ff; }
.class-icon { font-size: 24px; }
.class-name { font-size: 14px; font-weight: 500; color: var(--text-primary); }
.class-meta { font-size: 12px; color: var(--text-secondary); }

.empty-hint { display: flex; justify-content: center; padding: 16px 0; }

.quick-actions {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.action-card {
  padding: 20px 16px;
  border-radius: 10px;
  cursor: pointer;
  text-align: center;
  transition: all 0.2s;
  color: white;
}

.action-card:hover { transform: translateY(-2px); box-shadow: 0 6px 20px rgba(0,0,0,0.15); }
.action-icon { font-size: 28px; margin-bottom: 8px; }
.action-label { font-size: 13px; font-weight: 500; }

.ai-tips { grid-column: span 2; }
.tips-list { display: flex; flex-direction: column; gap: 12px; }

.tip-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 12px;
  background: #fffbf0;
  border-radius: 8px;
  border-left: 3px solid #E6A23C;
}

.tip-icon { font-size: 18px; flex-shrink: 0; }
.tip-text { font-size: 13px; color: var(--text-primary); line-height: 1.6; }

@media (max-width: 1024px) {
  .stats-grid { grid-template-columns: repeat(2, 1fr); }
  .content-grid { grid-template-columns: 1fr; }
  .ai-tips { grid-column: span 1; }
}
</style>
