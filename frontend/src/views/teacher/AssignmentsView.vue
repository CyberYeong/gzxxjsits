<template>
  <div class="assignments-view">
    <div class="page-header">
      <h1 class="page-title">作业管理</h1>
      <el-button type="primary" @click="showCreateDialog = true">
        <el-icon><Plus /></el-icon>
        布置作业
      </el-button>
    </div>

    <!-- 作业列表 -->
    <div class="card">
      <el-table :data="assignments" v-loading="loading" empty-text="暂无作业，请点击布置作业">
        <el-table-column prop="title" label="作业标题" min-width="200">
          <template #default="{ row }">
            <div class="assignment-title">{{ row.title }}</div>
          </template>
        </el-table-column>
        <el-table-column prop="assign_type" label="类型" width="80">
          <template #default="{ row }">
            <el-tag :type="row.assign_type === 'exam' ? 'danger' : 'primary'" size="small">
              {{ { homework: '作业', exam: '考试', quiz: '测验' }[row.assign_type] || row.assign_type }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="题目数量" width="90">
          <template #default="{ row }">
            {{ row.question_count || '--' }} 题
          </template>
        </el-table-column>
        <el-table-column label="布置时间" width="120">
          <template #default="{ row }">
            {{ row.created_at?.slice(0, 10) || '--' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="viewSubmissions(row.id)">查看提交</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 布置作业对话框 -->
    <el-dialog v-model="showCreateDialog" title="布置作业" width="460px">
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <el-form-item label="作业标题" prop="title">
          <el-input v-model="form.title" placeholder="输入作业标题" clearable />
        </el-form-item>
        <el-form-item label="作业类型">
          <el-radio-group v-model="form.assign_type">
            <el-radio value="homework">课堂作业</el-radio>
            <el-radio value="exam">阶段考试</el-radio>
            <el-radio value="quiz">随堂测验</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="考点选择" prop="chapter">
          <el-select v-model="form.chapter" placeholder="选择考点" style="width: 100%">
            <el-option
              v-for="n in 10"
              :key="n"
              :label="`考点${n}: ${chapterNames[n - 1]}`"
              :value="n"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="题目数量">
          <el-slider v-model="form.question_count" :min="5" :max="30" :step="5" show-stops show-input />
        </el-form-item>
        <el-form-item label="所属班级（可选）">
          <el-select v-model="form.class_id" placeholder="选择班级" clearable style="width: 100%">
            <el-option v-for="cls in classes" :key="cls.id" :label="cls.name" :value="cls.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="作业说明">
          <el-input v-model="form.description" type="textarea" :rows="2" placeholder="选填" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="handleCreate">确定布置</el-button>
      </template>
    </el-dialog>

    <!-- 提交列表对话框 -->
    <el-dialog v-model="showSubmissions" title="作业提交情况" width="600px">
      <el-table :data="submissions" v-loading="loadingSubmissions">
        <el-table-column prop="student_name" label="学生姓名" />
        <el-table-column label="得分">
          <template #default="{ row }">
            <el-tag :type="row.score >= 80 ? 'success' : row.score >= 60 ? 'warning' : 'danger'">
              {{ row.score?.toFixed(1) ?? '未批改' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态">
          <template #default="{ row }">
            <el-tag :type="row.status === 'graded' ? 'success' : 'info'" size="small">
              {{ { submitted: '待批改', graded: '已批改', returned: '已退回' }[row.status] || row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="submitted_at" label="提交时间">
          <template #default="{ row }">{{ row.submitted_at?.slice(0, 16) }}</template>
        </el-table-column>
      </el-table>
      <template #footer>
        <el-button @click="showSubmissions = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { teachingApi } from '@/api/index'

const loading = ref(false)
const creating = ref(false)
const loadingSubmissions = ref(false)
const showCreateDialog = ref(false)
const showSubmissions = ref(false)
const assignments = ref<any[]>([])
const submissions = ref<any[]>([])
const classes = ref<any[]>([])
const formRef = ref()

const chapterNames = [
  '数据、信息与知识', '数据采集、编码与分析', '人工智能及应用', '信息社会',
  '信息系统组成与支撑技术', '传感与控制、物联网', '信息系统的安全',
  '算法与问题解决', 'Python基础知识', 'Python第三方库',
]

const form = ref({
  title: '',
  assign_type: 'homework',
  chapter: null as number | null,
  question_count: 10,
  class_id: null as number | null,
  description: '',
})

const rules = {
  title: [{ required: true, message: '请输入作业标题', trigger: 'blur' }],
  chapter: [{ required: true, message: '请选择考点', trigger: 'change' }],
}

onMounted(async () => {
  loading.value = true
  try {
    const res = await teachingApi.getClasses()
    classes.value = res.classes || []
  } catch {} finally {
    loading.value = false
  }
})

async function handleCreate() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  creating.value = true
  try {
    const res = await teachingApi.createAssignment({
      ...form.value,
      chapter: form.value.chapter!,
    })
    ElMessage.success('作业布置成功！')
    assignments.value.unshift({
      id: res.id,
      title: res.title,
      assign_type: form.value.assign_type,
      question_count: res.question_count,
      created_at: new Date().toISOString(),
    })
    showCreateDialog.value = false
    form.value = { title: '', assign_type: 'homework', chapter: null, question_count: 10, class_id: null, description: '' }
  } catch {} finally {
    creating.value = false
  }
}

async function viewSubmissions(assignmentId: number) {
  showSubmissions.value = true
  loadingSubmissions.value = true
  try {
    const res = await teachingApi.getSubmissions(assignmentId)
    submissions.value = res.submissions || []
  } catch {} finally {
    loadingSubmissions.value = false
  }
}
</script>

<style scoped>
.assignments-view { max-width: 1200px; }

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.page-title { font-size: 22px; font-weight: 700; }

.card {
  background: white;
  border-radius: var(--radius);
  padding: 20px;
  box-shadow: var(--shadow);
  border: 1px solid var(--border);
}

.assignment-title { font-weight: 500; color: var(--text-primary); }
</style>
