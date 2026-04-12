<template>
  <div class="wrong-questions-view">
    <div class="page-header">
      <div>
        <h2>📕 错题本</h2>
        <p>自动收集做错的题目，针对性复习</p>
      </div>
      <div class="header-actions">
        <el-select v-model="selectedChapter" placeholder="筛选考点" clearable style="width: 200px" @change="loadQuestions">
          <el-option v-for="i in 10" :key="i" :label="`考点${i} - ${chapterNames[i]}`" :value="i" />
        </el-select>
        <el-button type="primary" @click="retryMode = true; retryIndex = 0" :disabled="questions.length === 0">
          🔄 重练错题
        </el-button>
      </div>
    </div>

    <!-- 错题统计 -->
    <div class="stats-row">
      <div class="stat-chip" v-for="s in chapterStats" :key="s.chapter" :class="{ 'has-wrong': s.count > 0 }">
        <span class="chip-label">考点{{ s.chapter }}</span>
        <span class="chip-count">{{ s.count }}题</span>
      </div>
      <div class="stat-total">
        共 <strong>{{ totalWrong }}</strong> 道错题
      </div>
    </div>

    <!-- 重练模式 -->
    <div v-if="retryMode && currentRetryQuestion" class="retry-mode card">
      <div class="retry-header">
        <span>🔄 重练模式 — 第 {{ retryIndex + 1 }} / {{ questions.length }} 题</span>
        <el-button text @click="retryMode = false">退出重练</el-button>
      </div>

      <div class="q-stem">{{ currentRetryQuestion.stem }}</div>
      <div class="q-options">
        <div
          v-for="(opt, key) in currentRetryQuestion.options"
          :key="key"
          class="option-item"
          :class="getOptionClass(key, currentRetryQuestion)"
          @click="retryAnswer = getOptKey(opt, key)"
        >
          <span class="option-key">{{ getOptKey(opt, key) }}</span>
          <span class="option-text">{{ getOptText(opt) }}</span>
        </div>
      </div>

      <div v-if="retrySubmitted" class="retry-result" :class="retryAnswer === currentRetryQuestion.correct_answer ? 'correct' : 'wrong'">
        {{ retryAnswer === currentRetryQuestion.correct_answer ? '✅ 这次答对了！' : `❌ 正确答案是 ${currentRetryQuestion.correct_answer}` }}
        <div class="analysis-text" v-if="currentRetryQuestion.analysis">{{ currentRetryQuestion.analysis }}</div>
      </div>

      <div class="retry-actions">
        <el-button v-if="!retrySubmitted" type="primary" :disabled="!retryAnswer" @click="retrySubmitted = true">确认答案</el-button>
        <el-button v-if="retrySubmitted && retryIndex < questions.length - 1" type="primary" @click="nextRetry">下一题 →</el-button>
        <el-button v-if="retrySubmitted && retryIndex >= questions.length - 1" type="success" @click="retryMode = false">完成重练 🎉</el-button>
      </div>
    </div>

    <!-- 错题列表 -->
    <div v-else class="questions-list">
      <div v-if="questions.length === 0" class="empty-state">
        <div class="empty-icon">🎉</div>
        <p>暂无错题，继续保持！</p>
      </div>

      <div v-for="(q, idx) in questions" :key="q.answer_id" class="wrong-item card">
        <div class="wrong-header">
          <div class="wrong-meta">
            <el-tag size="small">考点{{ q.chapter }}</el-tag>
            <el-rate :model-value="q.difficulty" disabled size="small" />
          </div>
          <div class="wrong-answers">
            <span class="my-answer wrong">我的答案: {{ q.my_answer }}</span>
            <span class="correct-answer">正确答案: {{ q.correct_answer }}</span>
          </div>
        </div>

        <div class="wrong-stem">{{ q.stem }}</div>

        <el-collapse>
          <el-collapse-item title="查看解析">
            <div class="wrong-options" v-if="q.options">
              <div v-for="(opt, key) in q.options" :key="key" class="option-row"
                :class="{
                  'is-correct': getOptKey(opt, key) === q.correct_answer,
                  'is-wrong': getOptKey(opt, key) === q.my_answer && q.my_answer !== q.correct_answer,
                }">
                <span class="opt-key">{{ getOptKey(opt, key) }}</span>
                <span class="opt-text">{{ getOptText(opt) }}</span>
                <el-icon v-if="getOptKey(opt, key) === q.correct_answer"><Check /></el-icon>
                <el-icon v-if="getOptKey(opt, key) === q.my_answer && q.my_answer !== q.correct_answer"><Close /></el-icon>
              </div>
            </div>
            <div class="analysis-text" v-if="q.analysis">{{ q.analysis }}</div>
          </el-collapse-item>
        </el-collapse>
      </div>

      <div class="pagination" v-if="total > pageSize">
        <el-pagination
          v-model:current-page="currentPage"
          :page-size="pageSize"
          :total="total"
          layout="prev, pager, next"
          @current-change="loadQuestions"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { learningApi } from '@/api/index'

const chapterNames: Record<number, string> = {
  1: '数据、信息与知识', 2: '数据采集编码分析', 3: '人工智能及应用',
  4: '信息社会', 5: '信息系统组成', 6: '传感与物联网',
  7: '信息系统安全', 8: '算法与问题解决', 9: 'Python基础',
  10: 'Python第三方库',
}

const questions = ref<any[]>([])
const chapterStats = ref<any[]>([])
const totalWrong = ref(0)
const selectedChapter = ref<number>()
const currentPage = ref(1)
const pageSize = 20
const total = ref(0)

// 重练模式
const retryMode = ref(false)
const retryIndex = ref(0)
const retryAnswer = ref('')
const retrySubmitted = ref(false)

const currentRetryQuestion = computed(() => {
  if (!retryMode.value || retryIndex.value >= questions.value.length) return null
  return questions.value[retryIndex.value]
})

function getOptKey(opt: any, idx: number): string {
  if (typeof opt === 'object' && opt.key) return opt.key
  return String.fromCharCode(65 + idx)
}

function getOptText(opt: any): string {
  if (typeof opt === 'object' && opt.text) return opt.text
  return String(opt)
}

function getOptionClass(key: string, q: any) {
  if (!retrySubmitted.value) return retryAnswer.value === key ? 'selected' : ''
  if (key === q.correct_answer) return 'correct'
  if (key === retryAnswer.value && key !== q.correct_answer) return 'wrong'
  return ''
}

function nextRetry() {
  retryIndex.value++
  retryAnswer.value = ''
  retrySubmitted.value = false
}

async function loadQuestions() {
  try {
    const params: any = { page: currentPage.value, page_size: pageSize }
    if (selectedChapter.value) params.chapter = selectedChapter.value
    const res = await learningApi.getWrongQuestions(params) as any
    questions.value = res.questions || []
    total.value = res.total || 0
  } catch {}
}

async function loadStats() {
  try {
    const res = await learningApi.getWrongQuestionStats() as any
    chapterStats.value = res.stats || []
    totalWrong.value = res.total_wrong || 0
  } catch {}
}

onMounted(() => {
  loadQuestions()
  loadStats()
})
</script>

<style scoped>
.wrong-questions-view {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.page-header h2 { font-size: 22px; font-weight: 700; }
.page-header p { color: var(--text-secondary); font-size: 13px; margin-top: 4px; }

.header-actions { display: flex; gap: 10px; }

.stats-row {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  align-items: center;
}

.stat-chip {
  padding: 6px 12px;
  border-radius: 16px;
  background: #f4f4f5;
  font-size: 12px;
  color: var(--text-secondary);
}

.stat-chip.has-wrong { background: #fff0f0; color: #F56C6C; }
.chip-label { margin-right: 4px; }
.chip-count { font-weight: 600; }

.stat-total {
  margin-left: auto;
  font-size: 13px;
  color: var(--text-secondary);
}

.card { background: white; border-radius: 12px; box-shadow: var(--shadow); }

/* 重练模式 */
.retry-mode { padding: 24px; }
.retry-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  font-weight: 600;
}

.q-stem {
  font-size: 16px;
  line-height: 1.8;
  color: var(--text-primary);
  margin-bottom: 20px;
  white-space: pre-wrap;
}

.q-options { display: flex; flex-direction: column; gap: 10px; margin-bottom: 20px; }

.option-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  border: 2px solid var(--border);
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s;
}

.option-item:hover { border-color: var(--primary); background: #f0f7ff; }
.option-item.selected { border-color: var(--primary); background: #ecf5ff; }
.option-item.correct { border-color: #67C23A; background: #f0fdf4; }
.option-item.wrong { border-color: #F56C6C; background: #fff0f0; }

.option-key {
  width: 28px;
  height: 28px;
  background: #f4f4f5;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
  font-size: 13px;
  flex-shrink: 0;
}

.option-item.correct .option-key { background: #67C23A; color: white; }
.option-item.wrong .option-key { background: #F56C6C; color: white; }

.option-text { font-size: 14px; }

.retry-result {
  padding: 16px;
  border-radius: 10px;
  margin-bottom: 16px;
  font-weight: 600;
}

.retry-result.correct { background: #f0fdf4; color: #67C23A; }
.retry-result.wrong { background: #fff0f0; color: #F56C6C; }

.analysis-text {
  margin-top: 8px;
  padding: 10px;
  background: rgba(0,0,0,0.03);
  border-radius: 6px;
  font-size: 13px;
  font-weight: normal;
  color: var(--text-secondary);
  line-height: 1.6;
}

.retry-actions { display: flex; gap: 10px; }

/* 错题列表 */
.empty-state {
  text-align: center;
  padding: 60px 20px;
  color: var(--text-secondary);
}

.empty-icon { font-size: 48px; margin-bottom: 12px; }

.wrong-item { padding: 20px; margin-bottom: 12px; }

.wrong-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.wrong-meta { display: flex; align-items: center; gap: 8px; }

.wrong-answers {
  display: flex;
  gap: 12px;
  font-size: 13px;
}

.my-answer.wrong { color: #F56C6C; font-weight: 600; }
.correct-answer { color: #67C23A; font-weight: 600; }

.wrong-stem {
  font-size: 15px;
  line-height: 1.7;
  color: var(--text-primary);
  margin-bottom: 12px;
  white-space: pre-wrap;
}

.wrong-options { margin-bottom: 12px; }

.option-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-radius: 6px;
  margin-bottom: 4px;
}

.option-row.is-correct { background: #f0fdf4; }
.option-row.is-wrong { background: #fff0f0; }

.opt-key {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
  background: #f4f4f5;
  flex-shrink: 0;
}

.option-row.is-correct .opt-key { background: #67C23A; color: white; }
.option-row.is-wrong .opt-key { background: #F56C6C; color: white; }

.opt-text { font-size: 13px; flex: 1; }

.pagination { display: flex; justify-content: center; margin-top: 16px; }
</style>
