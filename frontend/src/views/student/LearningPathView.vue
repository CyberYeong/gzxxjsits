<template>
  <div class="path-view">
    <div class="page-header">
      <h2>🗺️ 学习地图</h2>
      <p>曲靖农校综合高中信息技术 · 10大考点学习路径</p>
    </div>

    <div v-if="loading" class="loading">
      <el-skeleton :rows="5" animated />
    </div>

    <template v-else>
      <!-- 总览卡片 -->
      <div class="overview-cards">
        <div class="ov-card ov-mastered">
          <div class="ov-num">{{ mapData.mastered_count }}</div>
          <div class="ov-label">已掌握</div>
        </div>
        <div class="ov-card ov-learning">
          <div class="ov-num">{{ mapData.learning_count }}</div>
          <div class="ov-label">学习中</div>
        </div>
        <div class="ov-card ov-weak">
          <div class="ov-num">{{ mapData.weak_count }}</div>
          <div class="ov-label">待加强</div>
        </div>
        <div class="ov-card ov-total">
          <div class="ov-num">{{ mapData.overall_score }}</div>
          <div class="ov-label">综合得分</div>
        </div>
      </div>

      <!-- 学习路径图 -->
      <div class="learning-map">
        <div
          v-for="(ch, idx) in mapData.chapters"
          :key="ch.chapter"
          class="map-node"
          :class="ch.status"
          @click="goToChapter(ch)"
        >
          <!-- 连接线 -->
          <div v-if="idx > 0" class="connector" :class="{ active: idx <= currentNodeIdx }"></div>

          <!-- 节点 -->
          <div class="node-card">
            <div class="node-header">
              <div class="node-badge" :class="ch.status">
                <span v-if="ch.status === 'mastered'">✓</span>
                <span v-else-if="ch.status === 'weak'">!</span>
                <span v-else-if="ch.status === 'learning'">◆</span>
                <span v-else>{{ ch.chapter }}</span>
              </div>
              <span class="node-chapter">考点 {{ ch.chapter }}</span>
              <el-tag v-if="ch.status === 'mastered'" type="success" size="small" effect="dark">已掌握</el-tag>
              <el-tag v-else-if="ch.status === 'weak'" type="danger" size="small" effect="dark">待加强</el-tag>
              <el-tag v-else-if="ch.status === 'learning'" type="primary" size="small" effect="dark">学习中</el-tag>
              <el-tag v-else type="info" size="small">未开始</el-tag>
            </div>
            <div class="node-title">{{ ch.name }}</div>
            <div class="node-stats">
              <div class="stat-item">
                <el-icon><Document /></el-icon>
                <span>{{ ch.question_count }} 题</span>
              </div>
              <div class="stat-item">
                <el-icon><EditPen /></el-icon>
                <span>{{ ch.practice_count }} 次练习</span>
              </div>
              <div class="stat-item" v-if="ch.practice_count > 0">
                <el-icon><TrendCharts /></el-icon>
                <span>{{ ch.avg_score }}%</span>
              </div>
              <div class="stat-item" v-if="ch.correct_rate > 0">
                <el-icon><Select /></el-icon>
                <span>{{ ch.correct_rate }}%</span>
              </div>
            </div>
            <!-- 进度条 -->
            <div class="node-progress" v-if="ch.practice_count > 0">
              <el-progress
                :percentage="ch.avg_score || 0"
                :color="getProgressColor(ch)"
                :stroke-width="6"
                :show-text="false"
              />
            </div>
            <!-- 操作按钮 -->
            <div class="node-actions">
              <el-button size="small" @click.stop="goPractice(ch.chapter)">
                <el-icon><EditPen /></el-icon> 练习
              </el-button>
              <el-button size="small" type="primary" plain @click.stop="goChat(ch)">
                <el-icon><ChatDotRound /></el-icon> AI讲解
              </el-button>
            </div>
          </div>
        </div>
      </div>

      <!-- AI生成路径提示 -->
      <div class="tip-card card" v-if="mapData.learning_count + mapData.mastered_count === 0">
        <el-icon color="#409EFF" size="20"><InfoFilled /></el-icon>
        <span>学习路径由AI根据你的练习数据自动生成。开始做题后，系统会智能规划你的学习路线。</span>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { learningApi } from '@/api/index'

const router = useRouter()
const loading = ref(true)
const mapData = ref<any>({
  chapters: [],
  overall_score: 0,
  mastered_count: 0,
  learning_count: 0,
  weak_count: 0,
})

const currentNodeIdx = computed(() => {
  const chapters = mapData.value.chapters
  for (let i = chapters.length - 1; i >= 0; i--) {
    if (chapters[i].status === 'learning' || chapters[i].status === 'mastered') {
      return i
    }
  }
  return 0
})

function getProgressColor(ch: any) {
  if (ch.status === 'mastered') return '#67C23A'
  if (ch.avg_score >= 80) return '#67C23A'
  if (ch.avg_score >= 60) return '#E6A23C'
  return '#F56C6C'
}

function goToChapter(ch: any) {
  router.push({ path: '/student/chapters', query: { chapter: ch.chapter } })
}

function goPractice(chapter: number) {
  router.push({ path: '/student/practice', query: { chapter } })
}

function goChat(ch: any) {
  router.push({ path: '/student/chat', query: { q: `请讲解考点${ch.chapter}：${ch.name}的核心知识点` } })
}

onMounted(async () => {
  try {
    const res = await learningApi.getMap() as any
    mapData.value = res
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.path-view {}

.page-header {
  margin-bottom: 24px;
}

.page-header h2 { font-size: 22px; font-weight: 700; }
.page-header p { color: var(--text-secondary); font-size: 13px; margin-top: 4px; }

/* 总览卡片 */
.overview-cards {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 24px;
}

.ov-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  text-align: center;
  box-shadow: var(--shadow);
  border-left: 4px solid;
}

.ov-mastered { border-color: #67C23A; }
.ov-learning { border-color: #409EFF; }
.ov-weak { border-color: #F56C6C; }
.ov-total { border-color: #E6A23C; }

.ov-num { font-size: 32px; font-weight: 700; margin-bottom: 4px; }
.ov-mastered .ov-num { color: #67C23A; }
.ov-learning .ov-num { color: #409EFF; }
.ov-weak .ov-num { color: #F56C6C; }
.ov-total .ov-num { color: #E6A23C; }

.ov-label { font-size: 13px; color: var(--text-secondary); }

/* 学习地图 */
.learning-map {
  display: flex;
  flex-direction: column;
  gap: 0;
}

.map-node {
  display: flex;
  align-items: stretch;
  gap: 16px;
  position: relative;
}

.connector {
  width: 3px;
  background: #e4e7ed;
  margin-left: 35px;
  flex-shrink: 0;
  min-height: 16px;
  transition: background 0.3s;
}

.connector.active { background: #409EFF; }

.node-card {
  flex: 1;
  background: white;
  border-radius: 12px;
  padding: 16px 20px;
  box-shadow: var(--shadow);
  border: 2px solid transparent;
  cursor: pointer;
  transition: all 0.3s ease;
  margin-bottom: 12px;
}

.node-card:hover {
  border-color: #409EFF;
  transform: translateX(4px);
  box-shadow: 0 4px 16px rgba(64,158,255,0.15);
}

.map-node.mastered .node-card { border-color: #b3e19d; }
.map-node.weak .node-card { border-color: #fab6b6; }
.map-node.learning .node-card { border-color: #a0cfff; }

.node-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}

.node-badge {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: 700;
  flex-shrink: 0;
  background: #f4f4f5;
  color: #909399;
  border: 2px solid #e4e7ed;
}

.mastered .node-badge { background: #f0f9eb; color: #67C23A; border-color: #67C23A; }
.weak .node-badge { background: #fef0f0; color: #F56C6C; border-color: #F56C6C; }
.learning .node-badge { background: #ecf5ff; color: #409EFF; border-color: #409EFF; }

.node-chapter {
  font-size: 12px;
  color: var(--text-secondary);
  font-weight: 500;
}

.node-title {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 10px;
}

.node-stats {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  margin-bottom: 10px;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--text-secondary);
}

.stat-item .el-icon { font-size: 14px; }

.node-progress {
  margin-bottom: 10px;
  max-width: 300px;
}

.node-actions {
  display: flex;
  gap: 8px;
}

.tip-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 18px;
  font-size: 13px;
  background: #ecf5ff;
  border-radius: 8px;
  color: #409EFF;
}

@media (max-width: 768px) {
  .overview-cards { grid-template-columns: repeat(2, 1fr); }
  .connector { display: none; }
}
</style>
