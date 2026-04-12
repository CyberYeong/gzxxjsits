<template>
  <div class="progress-view">
    <h2 class="page-title">📊 学习进度</h2>
    <div v-if="loading"><el-skeleton :rows="5" animated /></div>
    <div v-else class="grid">
      <div class="card">
        <h3>各考点练习情况</h3>
        <div class="chapter-list">
          <div v-for="ch in progressData.chapter_stats" :key="ch.chapter" class="chapter-row">
            <div class="ch-info">
              <span class="ch-tag">考点{{ ch.chapter }}</span>
              <span class="ch-name">{{ chapterNames[ch.chapter] }}</span>
            </div>
            <div class="ch-bar">
              <el-progress
                :percentage="ch.avg_score || 0"
                :color="getColor(ch.avg_score)"
                :stroke-width="10"
              />
            </div>
            <div class="ch-badges">
              <el-tag v-if="ch.is_mastered" type="success" size="small">已掌握</el-tag>
              <el-tag v-else-if="ch.is_weak" type="danger" size="small">待加强</el-tag>
              <el-tag v-else-if="ch.practice_count > 0" type="info" size="small">学习中</el-tag>
              <el-tag v-else size="small">未开始</el-tag>
              <span class="practice-count">{{ ch.practice_count }} 次练习</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { learningApi } from '@/api/index'

const loading = ref(true)
const progressData = ref<any>({ chapter_stats: [], overall_score: 0, total_study_time: 0 })

const chapterNames: Record<number, string> = {
  1: '数据、信息与知识', 2: '数据采集编码分析', 3: '人工智能及应用',
  4: '信息社会', 5: '信息系统组成', 6: '传感与物联网',
  7: '信息系统安全', 8: '算法与问题解决', 9: 'Python基础',
  10: 'Python第三方库',
}

function getColor(score: number) {
  if (!score) return '#909399'
  if (score >= 80) return '#67C23A'
  if (score >= 60) return '#E6A23C'
  return '#F56C6C'
}

onMounted(async () => {
  try { progressData.value = await learningApi.getProgress() as any }
  finally { loading.value = false }
})
</script>

<style scoped>
.progress-view {}
.grid { display: flex; flex-direction: column; gap: 16px; }
.chapter-list { display: flex; flex-direction: column; gap: 14px; margin-top: 16px; }
.chapter-row {
  display: grid;
  grid-template-columns: 200px 1fr 160px;
  align-items: center;
  gap: 16px;
  padding: 12px;
  background: #fafafa;
  border-radius: 8px;
}
.ch-info { display: flex; align-items: center; gap: 8px; }
.ch-tag { background: #ecf5ff; color: var(--primary); padding: 2px 8px; border-radius: 4px; font-size: 12px; }
.ch-name { font-size: 13px; color: var(--text-primary); }
.ch-badges { display: flex; align-items: center; gap: 6px; justify-content: flex-end; }
.practice-count { font-size: 11px; color: var(--text-secondary); }
</style>
