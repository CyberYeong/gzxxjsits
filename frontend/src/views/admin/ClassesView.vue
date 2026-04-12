<template>
  <div class="classes-view">
    <div class="page-header">
      <h1 class="page-title">班级管理</h1>
      <p class="subtitle">管理所有班级及其成员分配</p>
    </div>

    <!-- 班级列表 -->
    <div class="card">
      <div class="card-header">
        <h3>所有班级</h3>
      </div>
      <el-table :data="classes" v-loading="loading" border stripe>
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="name" label="班级名称" min-width="160" />
        <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
        <el-table-column prop="teacher_name" label="授课教师" width="120" />
        <el-table-column prop="member_count" label="学生数" width="90" align="center" />
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" text size="small" @click="openMembersDialog(row)">
              👥 成员管理
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 成员管理弹窗 -->
    <el-dialog
      v-model="membersDialogVisible"
      :title="`成员管理 - ${currentClass?.name || ''}`"
      width="900px"
      :close-on-click-modal="false"
    >
      <div class="members-header">
        <el-input
          v-model="memberSearchKeyword"
          placeholder="搜索学生（用户名/姓名）"
          style="width: 260px"
          clearable
          @input="searchStudentsForAdd"
        />
        <el-button type="primary" @click="openAddStudentDialog" :icon="Plus">
          添加学生
        </el-button>
      </div>

      <el-table :data="currentMembers" v-loading="membersLoading" border stripe max-height="400">
        <el-table-column prop="user_id" label="用户ID" width="70" />
        <el-table-column prop="username" label="用户名" width="120" />
        <el-table-column prop="real_name" label="姓名" width="100" />
        <el-table-column prop="email" label="邮箱" min-width="160" show-overflow-tooltip />
        <el-table-column prop="overall_score" label="综合分" width="90" align="center">
          <template #default="{ row }">
            <span>{{ row.overall_score?.toFixed(1) || '0.0' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="joined_at" label="加入时间" width="120">
          <template #default="{ row }">
            {{ formatDate(row.joined_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="90" fixed="right">
          <template #default="{ row }">
            <el-popconfirm
              :title="`确定将「${row.real_name}」移出班级吗？`"
              @confirm="removeMember(row)"
            >
              <template #reference>
                <el-button type="danger" text size="small">移除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>

      <template #footer>
        <el-button @click="membersDialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 添加学生弹窗 -->
    <el-dialog
      v-model="addStudentDialogVisible"
      title="添加学生到班级"
      width="700px"
      :close-on-click-modal="false"
    >
      <div class="add-student-search">
        <el-input
          v-model="addSearchKeyword"
          placeholder="搜索学生（用户名/姓名）"
          clearable
          @input="searchAvailableStudents"
        />
      </div>

      <el-table
        :data="availableStudents"
        v-loading="addLoading"
        border
        stripe
        max-height="350"
        @selection-change="handleSelectionChange"
        ref="addTableRef"
      >
        <el-table-column type="selection" width="50" :selectable="isStudentAvailable" />
        <el-table-column prop="username" label="用户名" width="120" />
        <el-table-column prop="real_name" label="姓名" width="100" />
        <el-table-column label="当前班级" min-width="200">
          <template #default="{ row }">
            <template v-if="row.classes && row.classes.length > 0">
              <el-tag
                v-for="c in row.classes"
                :key="c.id"
                size="small"
                type="info"
                style="margin-right: 4px"
              >
                {{ c.name }}
              </el-tag>
            </template>
            <span v-else style="color: #999">未分配班级</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.in_target_class" type="success" size="small">已在本班</el-tag>
            <el-tag v-else type="warning" size="small">可添加</el-tag>
          </template>
        </el-table-column>
      </el-table>

      <template #footer>
        <el-button @click="addStudentDialogVisible = false">取消</el-button>
        <el-button
          type="primary"
          @click="addSelectedStudents"
          :disabled="selectedStudents.length === 0"
          :loading="addingStudents"
        >
          添加选中 ({{ selectedStudents.length }})
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { adminApi } from '@/api'

interface ClassInfo {
  id: number
  name: string
  description: string
  teacher_name: string
  teacher_id: number
  member_count: number
  created_at: string
}

interface MemberInfo {
  id: number
  user_id: number
  username: string
  real_name: string
  email: string
  overall_score: number
  joined_at: string
}

interface StudentInfo {
  id: number
  username: string
  real_name: string
  email: string
  overall_score: number
  classes: { id: number; name: string }[]
  in_target_class: boolean
}

const classes = ref<ClassInfo[]>([])
const loading = ref(false)
const membersDialogVisible = ref(false)
const membersLoading = ref(false)
const currentClass = ref<ClassInfo | null>(null)
const currentMembers = ref<MemberInfo[]>([])
const memberSearchKeyword = ref('')

const addStudentDialogVisible = ref(false)
const addSearchKeyword = ref('')
const addLoading = ref(false)
const availableStudents = ref<StudentInfo[]>([])
const selectedStudents = ref<StudentInfo[]>([])
const addingStudents = ref(false)
const addTableRef = ref()

async function loadClasses() {
  loading.value = true
  try {
    const res = await adminApi.getClasses()
    classes.value = res.classes || []
  } catch {
    ElMessage.error('加载班级列表失败')
  } finally {
    loading.value = false
  }
}

async function openMembersDialog(cls: ClassInfo) {
  currentClass.value = cls
  membersDialogVisible.value = true
  await loadMembers()
}

async function loadMembers() {
  if (!currentClass.value) return
  membersLoading.value = true
  try {
    const res = await adminApi.getClassMembers(currentClass.value.id)
    currentMembers.value = res.members || []
  } catch {
    ElMessage.error('加载成员列表失败')
  } finally {
    membersLoading.value = false
  }
}

async function removeMember(member: MemberInfo) {
  if (!currentClass.value) return
  try {
    await adminApi.removeClassMember(currentClass.value.id, member.id)
    ElMessage.success('已移除')
    await Promise.all([loadMembers(), loadClasses()])
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '移除失败')
  }
}

function searchStudentsForAdd() {
  // 用于成员搜索，可以本地过滤
}

function openAddStudentDialog() {
  addStudentDialogVisible.value = true
  addSearchKeyword.value = ''
  selectedStudents.value = []
  searchAvailableStudents()
}

async function searchAvailableStudents() {
  if (!currentClass.value) return
  addLoading.value = true
  try {
    const res = await adminApi.getUnassignedStudents({
      class_id: currentClass.value.id,
      keyword: addSearchKeyword.value || undefined,
    })
    availableStudents.value = res.students || []
  } catch {
    ElMessage.error('搜索学生失败')
  } finally {
    addLoading.value = false
  }
}

function isStudentAvailable(row: StudentInfo) {
  return !row.in_target_class
}

function handleSelectionChange(selection: StudentInfo[]) {
  selectedStudents.value = selection
}

async function addSelectedStudents() {
  if (!currentClass.value || selectedStudents.value.length === 0) return
  addingStudents.value = true
  try {
    const studentIds = selectedStudents.value.map(s => s.id)
    const res = await adminApi.addClassMembers(currentClass.value.id, studentIds)
    ElMessage.success(res.message || '添加成功')
    addStudentDialogVisible.value = false
    await Promise.all([loadMembers(), loadClasses()])
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '添加失败')
  } finally {
    addingStudents.value = false
  }
}

function formatDate(isoStr?: string) {
  if (!isoStr) return ''
  const d = new Date(isoStr)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

onMounted(() => {
  loadClasses()
})
</script>

<style scoped>
.classes-view {
  max-width: 1200px;
}

.page-header {
  margin-bottom: 24px;
}

.page-title {
  font-size: 22px;
  font-weight: 700;
  margin: 0 0 4px;
}

.subtitle {
  color: var(--text-secondary);
  font-size: 14px;
  margin: 0;
}

.card {
  background: var(--bg-card, #fff);
  border: 1px solid var(--border, #e4e7ed);
  border-radius: 12px;
  padding: 20px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.card-header h3 {
  font-size: 16px;
  font-weight: 600;
  margin: 0;
}

.members-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.add-student-search {
  margin-bottom: 16px;
}
</style>
