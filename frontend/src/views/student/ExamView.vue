<template>
  <div class="exam-view">
    <!-- 考试设置界面 -->
    <div v-if="!examActive" class="setup-card card">
      <div class="setup-header">
        <div class="exam-icon">📋</div>
        <h2>模拟考试</h2>
        <p>云南省高中信息技术学业水平考试全真模拟</p>
      </div>

      <el-form :model="examForm" label-width="120px" class="setup-form">
        <el-form-item label="题目数量">
          <el-radio-group v-model="examForm.total_questions">
            <el-radio :value="15">15题（快速）</el-radio>
            <el-radio :value="25">25题（标准）</el-radio>
            <el-radio :value="50">50题（全真）</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="考试时间">
          <el-radio-group v-model="examForm.time_limit_minutes">
            <el-radio :value="30">30分钟</el-radio>
            <el-radio :value="45">45分钟</el-radio>
            <el-radio :value="60">60分钟</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item>
          <el-button type="danger" size="large" :loading="loading" @click="startExam">
            🎯 开始考试
          </el-button>
          <el-button size="large" @click="$router.push('/student/exam/history')">
            📊 历史成绩
          </el-button>
        </el-form-item>
      </el-form>

      <div class="exam-tips">
        <h4>📝 考试须知</h4>
        <ul>
          <li>题目从题库中随机抽取，涵盖10大考点</li>
          <li>考试时间到后将自动提交</li>
          <li>每题均为单选题，答对得分，答错不扣分</li>
          <li>提交后可查看详细解析和班级排名</li>
        </ul>
      </div>
    </div>

    <!-- 考试进行中 -->
    <div v-else class="exam-area">
      <!-- 顶部状态栏 -->
      <div class="exam-status-bar">
        <div class="status-left">
          <span class="exam-title">📋 {{ examTitle }}</span>
          <el-tag type="danger" size="large">考试进行中</el-tag>
        </div>
        <div class="status-right">
          <div class="timer" :class="{ 'timer-warning': remainMinutes < 5 }">
            ⏱ {{ formatTime(remainSeconds) }}
          </div>
          <el-progress :percentage="progressPct" :stroke-width="6" style="width: 200px" />
          <span class="progress-text">{{ answeredCount }}/{{ questions.length }}</span>
        </div>
      </div>

      <!-- 题目导航 -->
      <div class="question-nav">
        <div
          v-for="(q, idx) in questions"
          :key="q.id"
          class="nav-dot"
          :class="{
            current: idx === currentIndex,
            answered: answers[q.id],
          }"
          @click="currentIndex = idx"
        >
          {{ idx + 1 }}
        </div>
      </div>

      <!-- 题目内容 -->
      <div class="question-content card" v-if="currentQuestion">
        <div class="q-header">
          <el-tag>{{ currentQuestion.q_type === 'single' ? '单选题' : '选择题' }}</el-tag>
          <el-rate :model-value="currentQuestion.difficulty" disabled size="small" />
          <span class="q-index">第 {{ currentIndex + 1 }} 题 / 共 {{ questions.length }} 题</span>
        </div>

        <div class="q-stem">{{ currentQuestion.stem }}</div>

        <div class="q-options">
          <div
            v-for="(opt, key) in currentQuestion.options"
            :key="key"
            class="option-item"
            :class="{ selected: answers[currentQuestion.id] === getOptionKey(opt, key) }"
            @click="selectAnswer(currentQuestion.id, getOptionKey(opt, key))"
          >
            <span class="option-key">{{ getOptionKey(opt, key) }}</span>
            <span class="option-text">{{ getOptionText(opt) }}</span>
          </div>
        </div>

        <div class="q-actions">
          <el-button :disabled="currentIndex === 0" @click="currentIndex--">上一题</el-button>
          <el-button
            v-if="currentIndex < questions.length - 1"
            type="primary"
            @click="currentIndex++"
          >下一题</el-button>
          <el-button
            type="danger"
            @click="confirmSubmit"
          >交卷</el-button>
        </div>
      </div>
    </div>

    <!-- 考试结果对话框 -->
    <el-dialog v-model="showResult" title="📊 考试成绩" width="500px" :close-on-click-modal="false">
      <div class="result-content" v-if="examResult">
        <div class="result-score" :class="scoreLevel">
          {{ examResult.score }}
        </div>
        <div class="result-label">分</div>

        <div class="result-stats">
          <div class="stat-item">
            <span class="stat-val">✅ {{ examResult.correct_count }}</span>
            <span class="stat-lab">答对</span>
          </div>
          <div class="stat-item">
            <span class="stat-val">❌ {{ examResult.total_count - examResult.correct_count }}</span>
            <span class="stat-lab">答错</span>
          </div>
          <div class="stat-item">
            <span class="stat-val">🏆 第 {{ examResult.rank }}</span>
            <span class="stat-lab">班级排名</span>
          </div>
          <div class="stat-item">
            <span class="stat-val">👥 {{ examResult.total_examinees }}</span>
            <span class="stat-lab">参考人数</span>
          </div>
        </div>

        <div class="result-msg">{{ resultMessage }}</div>
      </div>

      <template #footer>
        <el-button @click="showResult = false; examActive = false">返回</el-button>
        <el-button type="primary" @click="viewAnalysis">查看解析</el-button>
        <el-button type="success" @click="startExam">再考一次</el-button>
      </template>
    </el-dialog>

    <!-- 解析对话框 -->
    <el-dialog v-model="showAnalysis" title="📝 详细解析" width="700px">
      <div class="analysis-list">
        <div v-for="(r, idx) in examResult?.results || []" :key="r.question_id" class="analysis-item">
          <div class="analysis-header" :class="r.is_correct ? 'correct' : 'wrong'">
            <span>第 {{ idx + 1 }} 题</span>
            <span>{{ r.is_correct ? '✅ 正确' : '❌ 错误' }}</span>
          </div>
          <div class="analysis-detail">
            <p>你的答案：<strong>{{ r.student_answer }}</strong></p>
            <p v-if="!r.is_correct">正确答案：<strong class="correct-answer">{{ r.correct_answer }}</strong></p>
            <div class="analysis-text" v-if="r.analysis">{{ r.analysis }}</div>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { learningApi } from '@/api/index'

const examForm = ref({
  total_questions: 25,
  time_limit_minutes: 45,
})

const loading = ref(false)
const examActive = ref(false)
const examTitle = ref('模拟考试')
const sessionId = ref<number>()
const questions = ref<any[]>([])
const answers = ref<Record<number, string>>({})
const currentIndex = ref(0)
const remainSeconds = ref(0)
const showResult = ref(false)
const showAnalysis = ref(false)
const examResult = ref<any>(null)
let timer: ReturnType<typeof setInterval> | null = null

const currentQuestion = computed(() => questions.value[currentIndex.value])
const answeredCount = computed(() => Object.keys(answers.value).length)
const progressPct = computed(() => Math.round((answeredCount.value / questions.value.length) * 100))
const remainMinutes = computed(() => Math.floor(remainSeconds.value / 60))
const scoreLevel = computed(() => {
  if (!examResult.value) return ''
  const s = examResult.value.score
  if (s >= 90) return 'excellent'
  if (s >= 70) return 'good'
  if (s >= 60) return 'pass'
  return 'fail'
})
const resultMessage = computed(() => {
  if (!examResult.value) return ''
  const s = examResult.value.score
  if (s >= 90) return '🎉 优秀！你已具备通过考试的实力！'
  if (s >= 70) return '👍 良好！再加把劲就能拿高分了！'
  if (s >= 60) return '😊 及格了，但还需要加强薄弱知识点。'
  return '💪 还需努力！建议重点复习错题涉及的知识点。'
})

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60)
  const s = seconds % 60
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
}

function getOptionKey(opt: any, idx: number): string {
  if (typeof opt === 'object' && opt.key) return opt.key
  return String.fromCharCode(65 + idx)  // A, B, C, D
}

function getOptionText(opt: any): string {
  if (typeof opt === 'object' && opt.text) return opt.text
  return String(opt)
}

function selectAnswer(questionId: number, answer: string) {
  answers.value[questionId] = answer
}

async function startExam() {
  loading.value = true
  showResult.value = false
  showAnalysis.value = false
  try {
    const res = await learningApi.startExam(examForm.value) as any
    sessionId.value = res.session_id
    examTitle.value = res.title
    questions.value = res.questions
    answers.value = {}
    currentIndex.value = 0
    remainSeconds.value = res.time_limit_minutes * 60
    examActive.value = true

    // 启动倒计时
    if (timer) clearInterval(timer)
    timer = setInterval(() => {
      remainSeconds.value--
      if (remainSeconds.value <= 0) {
        clearInterval(timer!)
        timer = null
        submitExam()
      }
    }, 1000)
  } catch {
    ElMessage.error('无法开始考试，请确保题库有足够题目')
  } finally {
    loading.value = false
  }
}

async function confirmSubmit() {
  const unanswered = questions.value.length - answeredCount.value
  if (unanswered > 0) {
    await ElMessageBox.confirm(
      `还有 ${unanswered} 题未作答，确定要交卷吗？`,
      '交卷确认',
      { type: 'warning', confirmButtonText: '确定交卷', cancelButtonText: '继续答题' }
    )
  } else {
    await ElMessageBox.confirm('确定提交考试吗？', '交卷确认', { type: 'info' })
  }
  await submitExam()
}

async function submitExam() {
  if (timer) {
    clearInterval(timer)
    timer = null
  }
  loading.value = true
  try {
    const res = await learningApi.submitExam({
      session_id: sessionId.value!,
      answers: answers.value,
    }) as any
    examResult.value = res
    showResult.value = true
    examActive.value = false
  } catch {
    ElMessage.error('提交失败，请重试')
  } finally {
    loading.value = false
  }
}

function viewAnalysis() {
  showResult.value = false
  showAnalysis.value = true
}

onUnmounted(() => {
  if (timer) {
    clearInterval(timer)
    timer = null
  }
})
</script>

<style scoped>
.exam-view {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.setup-card {
  background: white;
  border-radius: 12px;
  padding: 32px;
  box-shadow: var(--shadow);
}

.setup-header {
  text-align: center;
  margin-bottom: 24px;
}

.exam-icon { font-size: 48px; margin-bottom: 12px; }
.setup-header h2 { font-size: 24px; font-weight: 700; color: var(--text-primary); }
.setup-header p { color: var(--text-secondary); margin-top: 6px; }

.setup-form { max-width: 500px; margin: 0 auto; }

.exam-tips {
  max-width: 500px;
  margin: 24px auto 0;
  padding: 16px;
  background: #fff8f0;
  border-radius: 10px;
  border-left: 4px solid #E6A23C;
}
.exam-tips h4 { font-size: 14px; margin-bottom: 8px; color: var(--text-primary); }
.exam-tips ul { padding-left: 20px; }
.exam-tips li { font-size: 13px; color: var(--text-secondary); line-height: 2; }

/* 考试进行中 */
.exam-status-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  background: white;
  border-radius: 12px;
  box-shadow: var(--shadow);
}

.status-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.exam-title { font-size: 16px; font-weight: 600; }

.status-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.timer {
  font-size: 24px;
  font-weight: 700;
  color: var(--text-primary);
  font-variant-numeric: tabular-nums;
}

.timer-warning {
  color: #F56C6C;
  animation: blink 1s infinite;
}

@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

.progress-text { font-size: 13px; color: var(--text-secondary); }

/* 题目导航 */
.question-nav {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding: 12px 16px;
  background: white;
  border-radius: 10px;
  box-shadow: var(--shadow);
}

.nav-dot {
  width: 32px;
  height: 32px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  background: #f4f4f5;
  color: var(--text-secondary);
  transition: all 0.2s;
}

.nav-dot:hover { background: #ecf5ff; color: var(--primary); }
.nav-dot.current { background: var(--primary); color: white; }
.nav-dot.answered { background: #e6f7ee; color: #67C23A; }
.nav-dot.answered.current { background: var(--primary); color: white; }

/* 题目内容 */
.question-content {
  background: white;
  border-radius: 12px;
  padding: 24px;
  box-shadow: var(--shadow);
}

.q-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 20px;
}

.q-index { font-size: 13px; color: var(--text-secondary); margin-left: auto; }

.q-stem {
  font-size: 16px;
  line-height: 1.8;
  color: var(--text-primary);
  margin-bottom: 24px;
  white-space: pre-wrap;
}

.q-options { display: flex; flex-direction: column; gap: 12px; margin-bottom: 24px; }

.option-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 18px;
  border: 2px solid var(--border);
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s;
}

.option-item:hover { border-color: var(--primary); background: #f0f7ff; }
.option-item.selected { border-color: var(--primary); background: #ecf5ff; }

.option-key {
  width: 30px;
  height: 30px;
  background: #f4f4f5;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
  font-size: 14px;
  flex-shrink: 0;
}

.option-item.selected .option-key {
  background: var(--primary);
  color: white;
}

.option-text { font-size: 14px; line-height: 1.6; }

.q-actions { display: flex; gap: 10px; justify-content: flex-end; }

/* 考试结果 */
.result-content { text-align: center; padding: 20px 0; }

.result-score {
  font-size: 72px;
  font-weight: 800;
  line-height: 1;
}

.result-score.excellent { color: #67C23A; }
.result-score.good { color: #409EFF; }
.result-score.pass { color: #E6A23C; }
.result-score.fail { color: #F56C6C; }

.result-label { font-size: 16px; color: var(--text-secondary); margin-top: 4px; }

.result-stats {
  display: flex;
  justify-content: center;
  gap: 24px;
  margin: 20px 0;
}

.stat-item { text-align: center; }
.stat-val { font-size: 18px; font-weight: 700; color: var(--text-primary); display: block; }
.stat-lab { font-size: 12px; color: var(--text-secondary); }

.result-msg { font-size: 15px; color: var(--text-primary); margin-top: 12px; }

/* 解析 */
.analysis-list { max-height: 500px; overflow-y: auto; }

.analysis-item {
  margin-bottom: 16px;
  border: 1px solid var(--border);
  border-radius: 10px;
  overflow: hidden;
}

.analysis-header {
  display: flex;
  justify-content: space-between;
  padding: 10px 16px;
  font-size: 14px;
  font-weight: 600;
}

.analysis-header.correct { background: #f0fdf4; color: #67C23A; }
.analysis-header.wrong { background: #fff0f0; color: #F56C6C; }

.analysis-detail { padding: 12px 16px; }
.analysis-detail p { font-size: 13px; margin: 4px 0; }
.correct-answer { color: #67C23A; }
.analysis-text {
  margin-top: 8px;
  padding: 10px;
  background: #f5f7fa;
  border-radius: 6px;
  font-size: 13px;
  color: var(--text-secondary);
  line-height: 1.6;
}

.card { background: white; border-radius: 12px; box-shadow: var(--shadow); }
</style>
