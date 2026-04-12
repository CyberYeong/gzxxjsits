<template>
  <div class="analytics-view">
    <div class="page-header">
      <h1 class="page-title">学情分析</h1>
      <div class="header-actions">
        <el-select v-model="selectedClass" placeholder="选择班级" @change="loadAnalytics" style="width: 180px">
          <el-option v-for="cls in classes" :key="cls.id" :label="cls.name" :value="cls.id" />
        </el-select>
        <el-button type="primary" :loading="generating" @click="generateAIReport">
          🤖 AI生成报告
        </el-button>
      </div>
    </div>

    <div v-if="!selectedClass" class="empty-hint">
      <el-empty description="请先选择班级查看学情数据" :image-size="80" />
    </div>

    <template v-else-if="analytics">
      <!-- 概览统计 -->
      <div class="overview-grid">
        <div class="ov-card" style="--c: #409EFF">
          <div class="ov-val">{{ analytics.student_count }}</div>
          <div class="ov-lab">班级人数</div>
        </div>
        <div class="ov-card" style="--c: #67C23A">
          <div class="ov-val">{{ analytics.avg_score?.toFixed(1) }}</div>
          <div class="ov-lab">平均分</div>
        </div>
        <div class="ov-card" style="--c: #E6A23C">
          <div class="ov-val">{{ analytics.max_score?.toFixed(1) }}</div>
          <div class="ov-lab">最高分</div>
        </div>
        <div class="ov-card" style="--c: #F56C6C">
          <div class="ov-val">{{ analytics.min_score?.toFixed(1) }}</div>
          <div class="ov-lab">最低分</div>
        </div>
      </div>

      <div class="analysis-grid">
        <!-- 成绩分布 -->
        <div class="card">
          <h3 class="card-title">成绩分布</h3>
          <div class="score-bars">
            <div v-for="(count, range) in analytics.score_distribution" :key="range" class="score-bar-row">
              <div class="score-range">{{ range }}</div>
              <div class="score-bar-wrap">
                <div
                  class="score-bar-fill"
                  :style="{ width: getBarWidth(count, analytics.student_count) + '%', background: getBarColor(range) }"
                ></div>
              </div>
              <div class="score-count">{{ count }}人</div>
            </div>
          </div>
        </div>

        <!-- 薄弱考点 -->
        <div class="card">
          <h3 class="card-title">班级薄弱考点 TOP5</h3>
          <div v-if="!analytics.weak_chapters?.length" class="no-data">暂无薄弱考点数据</div>
          <div v-else class="weak-list">
            <div v-for="(item, i) in analytics.weak_chapters" :key="i" class="weak-item">
              <div class="weak-rank" :class="'rank-' + (i+1)">{{ i + 1 }}</div>
              <div class="weak-name">{{ item.chapter }}</div>
              <div class="weak-count">{{ item.count }} 人薄弱</div>
              <el-progress
                :percentage="Math.round((item.count / analytics.student_count) * 100)"
                :color="getWeakColor(item.count / analytics.student_count)"
                :show-text="false"
                style="width: 80px"
              />
            </div>
          </div>
        </div>

        <!-- AI 报告 -->
        <div class="card ai-report" v-if="aiReport">
          <h3 class="card-title">🤖 AI学情分析报告</h3>
          <div class="ai-content" v-html="renderMarkdown(aiReport)"></div>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { marked } from 'marked'
import { teachingApi, chatApi } from '@/api/index'

const route = useRoute()
const classes = ref<any[]>([])
const selectedClass = ref<number | null>(null)
const analytics = ref<any>(null)
const aiReport = ref('')
const generating = ref(false)

function renderMarkdown(text: string) {
  return marked(text) as string
}

function getBarWidth(count: number, total: number) {
  if (!total) return 0
  return Math.round((count / total) * 100)
}

function getBarColor(range: string) {
  if (range === '90-100') return '#67C23A'
  if (range === '80-89') return '#409EFF'
  if (range === '70-79') return '#E6A23C'
  if (range === '60-69') return '#F56C6C'
  return '#909399'
}

function getWeakColor(ratio: number) {
  if (ratio > 0.5) return '#F56C6C'
  if (ratio > 0.3) return '#E6A23C'
  return '#67C23A'
}

onMounted(async () => {
  try {
    const res = await teachingApi.getClasses()
    classes.value = res.classes || []
    // 支持从 URL 参数传入 classId
    if (route.query.classId) {
      selectedClass.value = Number(route.query.classId)
      await loadAnalytics()
    }
  } catch {}
})

async function loadAnalytics() {
  if (!selectedClass.value) return
  try {
    analytics.value = await teachingApi.getClassAnalytics(selectedClass.value)
    aiReport.value = ''
  } catch {}
}

async function generateAIReport() {
  if (!selectedClass.value || !analytics.value) {
    ElMessage.warning('请先选择班级')
    return
  }
  generating.value = true
  aiReport.value = ''
  try {
    const cls = classes.value.find(c => c.id === selectedClass.value)
    const prompt = `请为"${cls?.name || '未知班级'}"生成一份学情分析报告。
班级数据：
- 学生人数：${analytics.value.student_count}
- 平均分：${analytics.value.avg_score?.toFixed(1)}
- 最高分：${analytics.value.max_score?.toFixed(1)}
- 最低分：${analytics.value.min_score?.toFixed(1)}
- 薄弱考点：${JSON.stringify(analytics.value.weak_chapters?.slice(0,3))}

请生成包含：总体概述、薄弱点分析、教学建议（3条）的分析报告。`

    const res = await chatApi.send({ content: prompt })
    aiReport.value = res.response || ''
    ElMessage.success('AI报告生成完成')
  } catch {
    ElMessage.error('AI报告生成失败')
  } finally {
    generating.value = false
  }
}
</script>

<style scoped>
.analytics-view { max-width: 1200px; }

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.page-title { font-size: 22px; font-weight: 700; }

.header-actions { display: flex; gap: 12px; align-items: center; }

.empty-hint { padding: 60px 0; display: flex; justify-content: center; }

.overview-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 24px;
}

.ov-card {
  background: white;
  border-radius: var(--radius);
  padding: 20px;
  box-shadow: var(--shadow);
  text-align: center;
  border-top: 4px solid var(--c);
}

.ov-val { font-size: 28px; font-weight: 700; color: var(--c); }
.ov-lab { font-size: 12px; color: var(--text-secondary); margin-top: 4px; }

.analysis-grid {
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

.score-bars { display: flex; flex-direction: column; gap: 10px; }
.score-bar-row { display: flex; align-items: center; gap: 10px; }
.score-range { width: 60px; font-size: 12px; color: var(--text-secondary); }
.score-bar-wrap { flex: 1; height: 8px; background: #f0f2f5; border-radius: 4px; overflow: hidden; }
.score-bar-fill { height: 100%; border-radius: 4px; transition: width 0.6s ease; }
.score-count { width: 30px; font-size: 12px; color: var(--text-secondary); text-align: right; }

.no-data { text-align: center; color: var(--text-secondary); padding: 20px; }

.weak-list { display: flex; flex-direction: column; gap: 10px; }
.weak-item { display: flex; align-items: center; gap: 10px; }

.weak-rank {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: #e4e7ed;
  color: var(--text-secondary);
  font-size: 12px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.rank-1 { background: #FFD700; color: white; }
.rank-2 { background: #C0C0C0; color: white; }
.rank-3 { background: #CD7F32; color: white; }

.weak-name { flex: 1; font-size: 13px; color: var(--text-primary); }
.weak-count { font-size: 12px; color: var(--text-secondary); width: 60px; text-align: right; }

.ai-report { grid-column: span 2; }

.ai-content {
  line-height: 1.8;
  color: var(--text-primary);
  font-size: 14px;
}

.ai-content :deep(h3) { font-size: 15px; font-weight: 600; margin: 12px 0 6px; }
.ai-content :deep(p) { margin-bottom: 8px; }
.ai-content :deep(ul), .ai-content :deep(ol) { padding-left: 20px; }
.ai-content :deep(li) { margin-bottom: 4px; }

@media (max-width: 768px) {
  .overview-grid { grid-template-columns: repeat(2, 1fr); }
  .analysis-grid { grid-template-columns: 1fr; }
  .ai-report { grid-column: span 1; }
}
</style>
