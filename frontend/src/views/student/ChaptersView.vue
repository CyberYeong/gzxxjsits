<template>
  <div class="chapters-view">
    <div class="page-header">
      <h2>📚 10大考点知识库</h2>
      <p>云南省2024-2025学年高中信息技术学业水平考试</p>
    </div>

    <div v-if="loading" class="loading">
      <el-skeleton :rows="3" animated />
    </div>

    <div v-else class="chapters-grid">
      <div
        v-for="ch in chapters"
        :key="ch.chapter"
        class="chapter-card"
        @click="selectChapter(ch)"
      >
        <div class="ch-number">考点{{ ch.chapter }}</div>
        <div class="ch-title">{{ ch.name }}</div>
        <div class="ch-meta">
          <el-tag size="small" type="info">{{ ch.knowledge_point_count }} 知识点</el-tag>
          <el-tag size="small" type="warning">{{ ch.question_count }} 题目</el-tag>
        </div>
        <el-button size="small" type="primary" plain style="margin-top: 10px; width: 100%">
          <el-icon><ArrowRight /></el-icon> 开始学习
        </el-button>
      </div>
    </div>

    <!-- 知识点详情对话框 -->
    <el-dialog v-model="showDetail" :title="selectedChapter?.name" width="700px">
      <div v-if="selectedKPs.length === 0" class="no-data">
        <el-empty description="暂无知识点，请管理员导入" />
      </div>
      <div v-else class="kp-list">
        <div v-for="kp in selectedKPs" :key="kp.id" class="kp-item">
          <div class="kp-header">
            <span class="kp-code">{{ kp.code }}</span>
            <span class="kp-name">{{ kp.name }}</span>
            <el-rate :model-value="kp.difficulty" disabled size="small" />
          </div>
          <div class="kp-desc">{{ kp.description }}</div>
          <div class="kp-actions">
            <el-button size="small" @click="practiceThis(kp)">
              <el-icon><EditPen /></el-icon> 练习
            </el-button>
            <el-button size="small" type="primary" @click="askAI(kp)">
              <el-icon><ChatDotRound /></el-icon> AI讲解
            </el-button>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { learningApi } from '@/api/index'

const router = useRouter()
const loading = ref(true)
const chapters = ref<any[]>([])
const showDetail = ref(false)
const selectedChapter = ref<any>(null)
const selectedKPs = ref<any[]>([])

async function loadChapters() {
  try {
    const res = await learningApi.getChapters() as any
    chapters.value = res.chapters || []
  } finally {
    loading.value = false
  }
}

async function selectChapter(ch: any) {
  selectedChapter.value = ch
  showDetail.value = true
  try {
    const res = await learningApi.getChapterDetail(ch.chapter) as any
    selectedKPs.value = res.knowledge_points || []
  } catch {
    selectedKPs.value = []
  }
}

function practiceThis(kp: any) {
  showDetail.value = false
  router.push({ path: '/student/practice', query: { chapter: kp.chapter } })
}

function askAI(kp: any) {
  showDetail.value = false
  router.push({ path: '/student/chat', query: { q: `请详细讲解知识点：${kp.name}` } })
}

onMounted(loadChapters)
</script>

<style scoped>
.chapters-view {}

.page-header {
  margin-bottom: 24px;
}

.page-header h2 { font-size: 22px; font-weight: 700; }
.page-header p { color: var(--text-secondary); font-size: 13px; margin-top: 4px; }

.chapters-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 16px;
}

.chapter-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  cursor: pointer;
  transition: var(--transition);
  box-shadow: var(--shadow);
  border: 2px solid transparent;
}

.chapter-card:hover {
  border-color: var(--primary);
  transform: translateY(-3px);
  box-shadow: 0 8px 24px rgba(64,158,255,0.15);
}

.ch-number {
  font-size: 12px;
  color: var(--text-secondary);
  margin-bottom: 6px;
}

.ch-title {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 12px;
  line-height: 1.4;
}

.ch-meta { display: flex; gap: 6px; flex-wrap: wrap; }

.kp-item {
  padding: 16px;
  border: 1px solid var(--border);
  border-radius: 8px;
  margin-bottom: 12px;
}

.kp-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.kp-code {
  font-size: 11px;
  background: #ecf5ff;
  color: var(--primary);
  padding: 2px 6px;
  border-radius: 4px;
}

.kp-name { font-weight: 600; flex: 1; }

.kp-desc {
  font-size: 13px;
  color: var(--text-secondary);
  line-height: 1.6;
  margin-bottom: 10px;
}

.kp-actions { display: flex; gap: 8px; }
</style>
