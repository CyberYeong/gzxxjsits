<template>
  <div class="dashboard">
    <div class="welcome-bar">
      <div>
        <h2 class="welcome-title">你好，{{ user?.real_name }} 👋</h2>
        <p class="welcome-sub">今天继续加油！云南省信息技术学业水平考试备考中...</p>
      </div>
      <el-button type="primary" @click="$router.push('/student/chat')">
        <el-icon><ChatDotRound /></el-icon>
        AI对话
      </el-button>
    </div>

    <!-- 统计卡片 -->
    <div class="stats-grid">
      <div class="stat-card" v-for="stat in statsCards" :key="stat.label">
        <div class="stat-icon" :style="{ background: stat.bg }">{{ stat.icon }}</div>
        <div class="stat-body">
          <div class="stat-value">{{ stat.value }}</div>
          <div class="stat-label">{{ stat.label }}</div>
        </div>
      </div>
    </div>

    <!-- 考点进度 -->
    <div class="section-card">
      <div class="section-header">
        <h3>📊 考点掌握情况</h3>
        <el-button text @click="$router.push('/student/progress')">查看详情 →</el-button>
      </div>
      <div class="chapters-grid">
        <div
          v-for="ch in chapterStats"
          :key="ch.chapter"
          class="chapter-chip"
          :class="getChapterClass(ch)"
          @click="$router.push('/student/practice')"
        >
          <div class="ch-num">考点{{ ch.chapter }}</div>
          <div class="ch-score">{{ ch.avg_score ? ch.avg_score + '分' : '未练习' }}</div>
          <div class="ch-status">
            <el-icon v-if="ch.is_mastered" color="#67C23A"><Check /></el-icon>
            <el-icon v-else-if="ch.is_weak" color="#F56C6C"><Warning /></el-icon>
            <el-icon v-else color="#909399"><QuestionFilled /></el-icon>
          </div>
        </div>
      </div>
    </div>

    <!-- 快速操作 -->
    <div class="actions-grid">
      <div class="action-card" v-for="action in quickActions" :key="action.path" @click="$router.push(action.path)">
        <div class="action-icon">{{ action.icon }}</div>
        <div class="action-label">{{ action.label }}</div>
        <div class="action-desc">{{ action.desc }}</div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { learningApi } from '@/api/index'

const authStore = useAuthStore()
const user = authStore.user

const progressData = ref<any>({ chapter_stats: [], overall_score: 0, total_study_time: 0 })

const statsCards = computed(() => [
  {
    icon: '🏆',
    label: '综合得分',
    value: progressData.value.overall_score ? progressData.value.overall_score.toFixed(1) : '--',
    bg: 'linear-gradient(135deg, #f093fb, #f5576c)',
  },
  {
    icon: '⏱️',
    label: '学习时长',
    value: progressData.value.total_study_time ? Math.floor(progressData.value.total_study_time / 60) + 'h' : '0h',
    bg: 'linear-gradient(135deg, #4facfe, #00f2fe)',
  },
  {
    icon: '📝',
    label: '已练习考点',
    value: chapterStats.value.filter((c: any) => c.practice_count > 0).length + '/10',
    bg: 'linear-gradient(135deg, #43e97b, #38f9d7)',
  },
  {
    icon: '⚡',
    label: '已掌握考点',
    value: chapterStats.value.filter((c: any) => c.is_mastered).length,
    bg: 'linear-gradient(135deg, #fa709a, #fee140)',
  },
])

const chapterStats = computed(() => progressData.value.chapter_stats || [])

const quickActions = [
  { icon: '🎯', label: 'AI出题练习', desc: '智能生成个性化题目', path: '/student/practice' },
  { icon: '📖', label: '知识点学习', desc: '10大考点系统梳理', path: '/student/chapters' },
  { icon: '🗺️', label: '学习路径', desc: '个性化学习规划', path: '/student/path' },
  { icon: '💬', label: 'AI答疑', desc: '随时提问智能解答', path: '/student/chat' },
]

function getChapterClass(ch: any) {
  if (ch.is_mastered) return 'mastered'
  if (ch.is_weak) return 'weak'
  if (ch.practice_count > 0) return 'practiced'
  return 'untouched'
}

onMounted(async () => {
  try {
    progressData.value = await learningApi.getProgress() as any
  } catch {}
})
</script>

<style scoped>
.dashboard { display: flex; flex-direction: column; gap: 20px; }

.welcome-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 24px;
  background: linear-gradient(135deg, #1d2b3f, #2d4a6e);
  border-radius: 16px;
  color: white;
}

.welcome-title { font-size: 22px; font-weight: 700; margin-bottom: 4px; }
.welcome-sub { font-size: 13px; opacity: 0.7; }

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 16px;
}

.stat-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  box-shadow: var(--shadow);
  transition: var(--transition);
}

.stat-card:hover { transform: translateY(-2px); box-shadow: 0 8px 24px rgba(0,0,0,0.12); }

.stat-icon {
  width: 50px;
  height: 50px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  flex-shrink: 0;
}

.stat-value { font-size: 24px; font-weight: 700; color: var(--text-primary); }
.stat-label { font-size: 12px; color: var(--text-secondary); margin-top: 2px; }

.section-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: var(--shadow);
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.section-header h3 { font-size: 16px; font-weight: 600; }

.chapters-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(90px, 1fr));
  gap: 10px;
}

.chapter-chip {
  padding: 12px 8px;
  border-radius: 10px;
  text-align: center;
  cursor: pointer;
  transition: var(--transition);
  border: 2px solid transparent;
}

.chapter-chip:hover { transform: scale(1.05); }
.chapter-chip.mastered { background: #f0fdf4; border-color: #67C23A; }
.chapter-chip.weak { background: #fff0f0; border-color: #F56C6C; }
.chapter-chip.practiced { background: #f0f7ff; border-color: #409EFF; }
.chapter-chip.untouched { background: #f4f4f5; border-color: #e4e7ed; }

.ch-num { font-size: 11px; color: var(--text-secondary); margin-bottom: 4px; }
.ch-score { font-size: 14px; font-weight: 600; color: var(--text-primary); }
.ch-status { margin-top: 4px; font-size: 16px; }

.actions-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
  gap: 16px;
}

.action-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  cursor: pointer;
  transition: var(--transition);
  box-shadow: var(--shadow);
  text-align: center;
}

.action-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 12px 30px rgba(0,0,0,0.12);
  background: linear-gradient(135deg, #f0f7ff, #e8f4ff);
}

.action-icon { font-size: 36px; margin-bottom: 10px; }
.action-label { font-size: 15px; font-weight: 600; color: var(--text-primary); margin-bottom: 4px; }
.action-desc { font-size: 12px; color: var(--text-secondary); }
</style>
