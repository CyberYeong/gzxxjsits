<template>
  <div class="practice-view">
    <div class="page-header flex justify-between items-center">
      <div>
        <h2>✏️ 智能练习刷题</h2>
        <p>基于AI的个性化题目推荐与即时反馈</p>
      </div>
    </div>

    <!-- 设置区 -->
    <div v-if="!sessionActive" class="setup-card card">
      <h3>选择练习范围</h3>
      <el-form :model="practiceForm" label-width="100px" style="max-width: 500px; margin-top: 16px;">
        <el-form-item label="考点选择">
          <el-select v-model="practiceForm.chapter" placeholder="选择考点">
            <el-option
              v-for="i in 10"
              :key="i"
              :label="`考点${i} - ${chapterNames[i]}`"
              :value="i"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="难度等级">
          <el-radio-group v-model="practiceForm.difficulty">
            <el-radio :value="1">⭐ 基础</el-radio>
            <el-radio :value="3">⭐⭐⭐ 中等</el-radio>
            <el-radio :value="5">⭐⭐⭐⭐⭐ 难度</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="题目数量">
          <el-slider v-model="practiceForm.question_count" :min="5" :max="20" :step="5" show-stops />
          <span style="margin-left: 10px">{{ practiceForm.question_count }} 题</span>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" size="large" :loading="loading" @click="startPractice">
            🚀 开始练习
          </el-button>
          <el-button size="large" @click="$router.push('/student/chat')">
            🤖 让AI出题
          </el-button>
        </el-form-item>
      </el-form>
    </div>

    <!-- 练习区 -->
    <div v-else class="practice-area">
      <!-- 进度条 -->
      <div class="progress-bar-card card">
        <div class="progress-info">
          <span>第 {{ currentIndex + 1 }} 题 / 共 {{ questions.length }} 题</span>
          <span>✅ 正确: {{ correctCount }} &nbsp; ❌ 错误: {{ wrongCount }}</span>
          <span class="score-pct">得分率: {{ scorePercent }}%</span>
        </div>
        <el-progress :percentage="progressPercent" :stroke-width="8" />
      </div>

      <!-- 题目卡片 -->
      <div class="question-card card" v-if="currentQuestion">
        <div class="q-meta">
          <el-tag>{{ currentQuestion.type === 'single' ? '单选题' : '填空题' }}</el-tag>
          <el-rate :model-value="currentQuestion.difficulty" disabled size="small" />
        </div>
        <div class="q-stem">{{ currentQuestion.stem }}</div>

        <!-- 选项 -->
        <div class="options" v-if="currentQuestion.options">
          <div
            v-for="(text, key) in currentQuestion.options"
            :key="key"
            class="option-item"
            :class="getOptionClass(key)"
            @click="selectOption(key)"
          >
            <span class="option-key">{{ key }}</span>
            <span class="option-text">{{ text }}</span>
            <el-icon v-if="answered && key === currentQuestion.answer" class="icon-correct"><Check /></el-icon>
            <el-icon v-if="answered && key === selectedAnswer && key !== currentQuestion.answer" class="icon-wrong"><Close /></el-icon>
          </div>
        </div>

        <!-- 解析 -->
        <transition name="fade">
          <div v-if="answered" class="analysis-box" :class="{ correct: isCorrect, wrong: !isCorrect }">
            <div class="analysis-title">
              {{ isCorrect ? '✅ 回答正确！' : `❌ 正确答案是 ${currentQuestion.answer}` }}
            </div>
            <div class="analysis-text">{{ currentQuestion.analysis }}</div>
          </div>
        </transition>

        <!-- 操作按钮 -->
        <div class="q-actions">
          <el-button
            v-if="!answered"
            type="primary"
            :disabled="!selectedAnswer"
            @click="submitAnswer"
          >
            提交答案
          </el-button>
          <el-button
            v-if="answered && currentIndex < questions.length - 1"
            type="primary"
            @click="nextQuestion"
          >
            下一题 →
          </el-button>
          <el-button
            v-if="answered && currentIndex === questions.length - 1"
            type="success"
            @click="finishPractice"
          >
            完成练习 🎉
          </el-button>
        </div>
      </div>
    </div>

    <!-- 完成对话框 -->
    <el-dialog v-model="showResult" title="练习完成" width="400px" :close-on-click-modal="false">
      <div class="result-content">
        <div class="result-score">{{ scorePercent }}%</div>
        <div class="result-detail">{{ correctCount }} 题正确 / {{ questions.length }} 题总数</div>
        <el-progress
          :percentage="scorePercent"
          :color="scorePercent >= 80 ? '#67C23A' : scorePercent >= 60 ? '#E6A23C' : '#F56C6C'"
          style="margin: 16px 0"
        />
        <div class="result-msg">{{ resultMessage }}</div>
      </div>
      <template #footer>
        <el-button @click="resetPractice">再练一次</el-button>
        <el-button type="primary" @click="$router.push('/student/chat')">AI分析</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { learningApi } from '@/api/index'

const route = useRoute()

const chapterNames: Record<number, string> = {
  1: '数据、信息与知识', 2: '数据采集编码分析', 3: '人工智能及应用',
  4: '信息社会', 5: '信息系统组成', 6: '传感与物联网',
  7: '信息系统安全', 8: '算法与问题解决', 9: 'Python基础',
  10: 'Python第三方库',
}

const practiceForm = ref({
  chapter: route.query.chapter ? Number(route.query.chapter) : 1,
  difficulty: 3,
  question_count: 10,
})

const loading = ref(false)
const sessionActive = ref(false)
const sessionId = ref<number>()
const questions = ref<any[]>([])
const currentIndex = ref(0)
const selectedAnswer = ref('')
const answered = ref(false)
const isCorrect = ref(false)
const correctCount = ref(0)
const wrongCount = ref(0)
const showResult = ref(false)

const currentQuestion = computed(() => questions.value[currentIndex.value])
const progressPercent = computed(() => Math.round(((currentIndex.value + (answered.value ? 1 : 0)) / questions.value.length) * 100))
const scorePercent = computed(() => questions.value.length ? Math.round((correctCount.value / questions.value.length) * 100) : 0)
const resultMessage = computed(() => {
  if (scorePercent.value >= 90) return '🎉 太棒了！表现优秀！'
  if (scorePercent.value >= 70) return '👍 不错，继续努力！'
  if (scorePercent.value >= 60) return '😊 及格了，需要加强练习'
  return '💪 加油！多练习才能提高！'
})

async function startPractice() {
  loading.value = true
  try {
    const res = await learningApi.startPractice(practiceForm.value) as any
    sessionId.value = res.session_id
    questions.value = res.questions
    sessionActive.value = true
    currentIndex.value = 0
    correctCount.value = 0
    wrongCount.value = 0
    selectedAnswer.value = ''
    answered.value = false
  } catch {
    ElMessage.error('暂无题目，请先通过AI对话生成题目')
  } finally {
    loading.value = false
  }
}

function selectOption(key: string) {
  if (!answered.value) {
    selectedAnswer.value = key
  }
}

function getOptionClass(key: string) {
  if (!answered.value) {
    return selectedAnswer.value === key ? 'selected' : ''
  }
  if (key === currentQuestion.value.answer) return 'correct'
  if (key === selectedAnswer.value) return 'wrong'
  return ''
}

async function submitAnswer() {
  if (!selectedAnswer.value) return
  const correct = selectedAnswer.value === currentQuestion.value.answer
  isCorrect.value = correct
  answered.value = true
  if (correct) correctCount.value++
  else wrongCount.value++

  try {
    await learningApi.submitAnswer({
      session_id: sessionId.value!,
      question_id: currentQuestion.value.id,
      answer: selectedAnswer.value,
    })
  } catch {}
}

function nextQuestion() {
  currentIndex.value++
  selectedAnswer.value = ''
  answered.value = false
}

function finishPractice() {
  showResult.value = true
}

function resetPractice() {
  showResult.value = false
  sessionActive.value = false
  questions.value = []
  currentIndex.value = 0
}
</script>

<style scoped>
.practice-view { display: flex; flex-direction: column; gap: 20px; }

.page-header h2 { font-size: 22px; font-weight: 700; }
.page-header p { color: var(--text-secondary); font-size: 13px; margin-top: 4px; }

.setup-card h3 { font-size: 16px; font-weight: 600; margin-bottom: 4px; }

.progress-bar-card { margin-bottom: 0; }
.progress-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
  font-size: 13px;
  color: var(--text-secondary);
}
.score-pct { color: var(--primary); font-weight: 600; }

.q-meta { display: flex; align-items: center; gap: 10px; margin-bottom: 16px; }
.q-stem { font-size: 16px; line-height: 1.7; color: var(--text-primary); margin-bottom: 20px; white-space: pre-wrap; }

.options { display: flex; flex-direction: column; gap: 10px; margin-bottom: 20px; }

.option-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  border: 2px solid var(--border);
  border-radius: 10px;
  cursor: pointer;
  transition: var(--transition);
  position: relative;
}

.option-item:hover:not(.correct):not(.wrong) {
  border-color: var(--primary);
  background: #f0f7ff;
}

.option-item.selected { border-color: var(--primary); background: #ecf5ff; }
.option-item.correct { border-color: var(--success); background: #f0fdf4; }
.option-item.wrong { border-color: var(--danger); background: #fff0f0; }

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

.option-text { flex: 1; font-size: 14px; }

.icon-correct { color: var(--success); margin-left: auto; }
.icon-wrong { color: var(--danger); margin-left: auto; }

.analysis-box {
  padding: 16px;
  border-radius: 10px;
  margin-bottom: 16px;
  border-left: 4px solid;
}

.analysis-box.correct { background: #f0fdf4; border-color: var(--success); }
.analysis-box.wrong { background: #fff0f0; border-color: var(--danger); }

.analysis-title { font-weight: 600; margin-bottom: 6px; }
.analysis-text { font-size: 14px; line-height: 1.7; color: var(--text-secondary); }

.q-actions { display: flex; gap: 10px; }

.result-content { text-align: center; padding: 20px 0; }
.result-score { font-size: 56px; font-weight: 700; color: var(--primary); }
.result-detail { color: var(--text-secondary); margin-top: 8px; }
.result-msg { font-size: 15px; color: var(--text-primary); margin-top: 8px; }
</style>
