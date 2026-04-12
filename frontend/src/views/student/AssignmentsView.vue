<template>
  <div class="homework-view">
    <div class="page-header">
      <h2>📝 我的作业</h2>
      <p>查看教师布置的作业并提交</p>
    </div>

    <div v-if="loading" class="loading">
      <el-skeleton :rows="5" animated />
    </div>

    <div v-else-if="assignments.length === 0" class="empty-card card" style="text-align: center; padding: 60px;">
      <el-empty description="暂无作业">
        <p style="color: var(--text-secondary); font-size: 13px;">教师布置作业后会在这里显示</p>
      </el-empty>
    </div>

    <div v-else class="assignment-list">
      <div
        v-for="a in assignments"
        :key="a.id"
        class="assignment-card card"
        :class="{ completed: a.status === 'graded' }"
        @click="openAssignment(a)"
      >
        <div class="a-header">
          <div class="a-title">
            <span class="a-type-badge" :class="a.assign_type">
              {{ a.assign_type === 'exam' ? '考试' : a.assign_type === 'quiz' ? '测验' : '作业' }}
            </span>
            <span class="a-name">{{ a.title }}</span>
          </div>
          <div class="a-status">
            <el-tag v-if="a.status === 'graded'" type="success">已批改 {{ a.score !== null ? a.score + '分' : '' }}</el-tag>
            <el-tag v-else-if="a.status === 'submitted'" type="warning">待批改</el-tag>
            <el-tag v-else type="info">待提交</el-tag>
          </div>
        </div>
        <div class="a-meta">
          <span><el-icon><User /></el-icon> {{ a.teacher_name }}</span>
          <span v-if="a.end_time"><el-icon><Clock /></el-icon> 截止: {{ formatTime(a.end_time) }}</span>
          <span><el-icon><Document /></el-icon> {{ a.question_count }} 题</span>
          <span v-if="a.submitted"><el-icon><Check /></el-icon> 已提交 {{ formatTime(a.submitted_at) }}</span>
        </div>
        <div class="a-desc" v-if="a.description">{{ a.description }}</div>
      </div>
    </div>

    <!-- 作业详情弹窗 -->
    <el-dialog v-model="showDetail" :title="currentAssignment?.title || '作业详情'" width="800px" top="5vh">
      <div v-if="currentAssignment" class="assignment-detail">
        <!-- 作业信息 -->
        <div class="ad-info">
          <div class="ad-meta-row">
            <el-tag>{{ currentAssignment.assign_type === 'exam' ? '考试' : '作业' }}</el-tag>
            <span>{{ currentAssignment.teacher_name }}</span>
            <span v-if="currentAssignment.end_time">截止: {{ formatTime(currentAssignment.end_time) }}</span>
            <span>{{ currentAssignment.questions?.length || 0 }} 题</span>
          </div>
          <div v-if="currentAssignment.description" class="ad-desc">{{ currentAssignment.description }}</div>
        </div>

        <!-- 已提交状态 -->
        <div v-if="currentAssignment.submission && !editMode" class="submitted-info">
          <el-result icon="success" title="已提交" :sub-title="`得分：${currentAssignment.submission.score ?? '待批改'}`">
            <template #extra>
              <div v-if="currentAssignment.submission.ai_feedback" class="feedback-box">
                <h4>AI评语</h4>
                <p>{{ currentAssignment.submission.ai_feedback }}</p>
              </div>
              <el-button v-if="currentAssignment.submission.status === 'returned'" type="primary" @click="editMode = true">
                重新提交
              </el-button>
            </template>
          </el-result>
        </div>

        <!-- 答题区域 -->
        <div v-else class="questions-area">
          <div v-for="(q, idx) in currentAssignment.questions" :key="q.id" class="q-item">
            <div class="q-header">
              <span class="q-num">{{ idx + 1 }}</span>
              <span class="q-type-tag">{{ q.type === 'single' ? '单选' : q.type === 'multiple' ? '多选' : q.type === 'fill' ? '填空' : '综合' }}</span>
            </div>
            <div class="q-stem">{{ q.stem }}</div>
            <div v-if="q.options && q.options.length > 0" class="q-options">
              <div
                v-for="opt in q.options"
                :key="opt"
                class="q-option"
                :class="{ selected: answers[String(q.id)] === opt[0] }"
                @click="selectAnswer(q.id, opt[0])"
              >
                <span class="opt-letter">{{ opt[0] }}</span>
                <span class="opt-text">{{ opt.substring(opt.indexOf('.') + 1) || opt }}</span>
              </div>
            </div>
            <div v-else class="q-input">
              <el-input
                v-model="answers[String(q.id)]"
                :placeholder="q.type === 'fill' ? '请输入答案' : '请输入答案'"
                clearable
              />
            </div>
          </div>

          <div class="submit-area">
            <el-button type="primary" size="large" :loading="submitting" @click="submitHomework">
              提交作业
            </el-button>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { learningApi } from '@/api/index'
import { ElMessage } from 'element-plus'

const loading = ref(true)
const submitting = ref(false)
const editMode = ref(false)
const assignments = ref<any[]>([])
const showDetail = ref(false)
const currentAssignment = ref<any>(null)
const answers = ref<Record<string, string>>({})

function formatTime(t: string | null) {
  if (!t) return ''
  return new Date(t).toLocaleString('zh-CN', {
    month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit'
  })
}

async function loadAssignments() {
  try {
    const res = await learningApi.getAssignments() as any
    assignments.value = res.assignments || []
  } finally {
    loading.value = false
  }
}

async function openAssignment(a: any) {
  editMode.value = false
  try {
    const res = await learningApi.getAssignmentDetail(a.id) as any
    currentAssignment.value = res.assignment
    // 恢复已保存的答案
    if (res.submission?.answers) {
      answers.value = { ...res.submission.answers }
    } else {
      answers.value = {}
      // 初始化空答案
      if (currentAssignment.value.questions) {
        for (const q of currentAssignment.value.questions) {
          answers.value[String(q.id)] = ''
        }
      }
    }
    showDetail.value = true
  } catch {
    ElMessage.error('加载作业详情失败')
  }
}

function selectAnswer(qId: number, letter: string) {
  answers.value[String(qId)] = letter
}

async function submitHomework() {
  if (!currentAssignment.value) return
  // 过滤空答案
  const filtered = Object.fromEntries(
    Object.entries(answers.value).filter(([, v]) => v && v.trim())
  )
  if (Object.keys(filtered).length === 0) {
    ElMessage.warning('请至少作答一道题')
    return
  }

  submitting.value = true
  try {
    const res = await learningApi.submitAssignment({
      assignment_id: currentAssignment.value.id,
      answers: filtered,
    }) as any
    ElMessage.success(res.message || '提交成功')
    showDetail.value = false
    loadAssignments()
  } catch {
    ElMessage.error('提交失败')
  } finally {
    submitting.value = false
  }
}

onMounted(loadAssignments)
</script>

<style scoped>
.homework-view {}

.page-header { margin-bottom: 24px; }
.page-header h2 { font-size: 22px; font-weight: 700; }
.page-header p { color: var(--text-secondary); font-size: 13px; margin-top: 4px; }

.assignment-list { display: flex; flex-direction: column; gap: 12px; }

.assignment-card {
  padding: 20px;
  cursor: pointer;
  transition: var(--transition);
  border: 2px solid transparent;
}

.assignment-card:hover {
  border-color: var(--primary);
  transform: translateY(-2px);
}

.assignment-card.completed { border-color: #b3e19d; }

.a-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.a-title { display: flex; align-items: center; gap: 10px; }

.a-type-badge {
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 11px;
  font-weight: 600;
  background: #ecf5ff;
  color: #409EFF;
}

.a-type-badge.exam { background: #fef0f0; color: #F56C6C; }
.a-type-badge.quiz { background: #fdf6ec; color: #E6A23C; }

.a-name { font-size: 16px; font-weight: 600; }

.a-meta {
  display: flex;
  gap: 20px;
  flex-wrap: wrap;
  font-size: 13px;
  color: var(--text-secondary);
}

.a-meta span { display: flex; align-items: center; gap: 4px; }

.a-desc {
  margin-top: 10px;
  font-size: 13px;
  color: var(--text-secondary);
  padding-top: 10px;
  border-top: 1px solid var(--border);
}

/* 作业详情 */
.ad-info { margin-bottom: 20px; }
.ad-meta-row { display: flex; gap: 12px; align-items: center; font-size: 13px; color: var(--text-secondary); }
.ad-desc { margin-top: 10px; font-size: 14px; color: var(--text-primary); line-height: 1.6; }

.feedback-box {
  background: #f0f9eb;
  padding: 16px;
  border-radius: 8px;
  margin-top: 12px;
  text-align: left;
  max-width: 400px;
}

.feedback-box h4 { font-size: 14px; color: #67C23A; margin-bottom: 8px; }
.feedback-box p { font-size: 13px; color: var(--text-primary); line-height: 1.6; }

.questions-area { max-height: 60vh; overflow-y: auto; }

.q-item {
  padding: 16px;
  border: 1px solid var(--border);
  border-radius: 8px;
  margin-bottom: 12px;
}

.q-header { display: flex; align-items: center; gap: 8px; margin-bottom: 10px; }
.q-num {
  width: 24px; height: 24px; border-radius: 50%;
  background: #409EFF; color: white;
  display: flex; align-items: center; justify-content: center;
  font-size: 12px; font-weight: 700;
}
.q-type-tag { font-size: 11px; color: var(--text-secondary); }

.q-stem { font-size: 14px; line-height: 1.7; margin-bottom: 12px; color: var(--text-primary); }

.q-options { display: flex; flex-direction: column; gap: 8px; }

.q-option {
  display: flex; align-items: center; gap: 10px;
  padding: 10px 14px; border: 2px solid var(--border);
  border-radius: 8px; cursor: pointer; transition: all 0.2s;
}

.q-option:hover { border-color: #a0cfff; }
.q-option.selected { border-color: #409EFF; background: #ecf5ff; }

.opt-letter {
  width: 28px; height: 28px; border-radius: 50%;
  background: #f4f4f5; display: flex; align-items: center; justify-content: center;
  font-weight: 700; font-size: 13px; flex-shrink: 0;
}

.q-option.selected .opt-letter { background: #409EFF; color: white; }

.opt-text { font-size: 13px; }

.q-input { margin-top: 8px; }

.submit-area {
  text-align: center;
  padding: 20px 0;
  border-top: 1px solid var(--border);
  margin-top: 12px;
}
</style>
