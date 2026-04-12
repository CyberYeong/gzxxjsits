<template>
  <div class="classes-view">
    <div class="page-header">
      <h1 class="page-title">班级管理</h1>
      <div class="header-actions">
        <el-button @click="showStudentManage = true">
          <el-icon><User /></el-icon>
          学生管理
        </el-button>
        <el-button type="primary" @click="showCreateDialog = true">
          <el-icon><Plus /></el-icon>
          创建班级
        </el-button>
      </div>
    </div>

    <!-- 班级列表 -->
    <div v-if="loading" class="loading-wrap">
      <el-skeleton :rows="3" animated />
    </div>

    <div v-else-if="classes.length === 0" class="empty-state">
      <el-empty description="暂无班级，请先创建班级">
        <el-button type="primary" @click="showCreateDialog = true">立即创建</el-button>
      </el-empty>
    </div>

    <div v-else class="class-grid">
      <div v-for="cls in classes" :key="cls.id" class="class-card">
        <div class="class-card-header">
          <div class="class-avatar">{{ cls.name[0] }}</div>
          <div class="class-info">
            <div class="class-name">{{ cls.name }}</div>
            <div class="class-desc">{{ cls.description || '暂无描述' }}</div>
          </div>
          <el-dropdown trigger="click" @command="(cmd: string) => handleClassCommand(cmd, cls)">
            <el-button text size="small" class="more-btn">
              <el-icon><MoreFilled /></el-icon>
            </el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="edit">
                  <el-icon><Edit /></el-icon>编辑班级
                </el-dropdown-item>
                <el-dropdown-item command="delete" divided style="color: var(--el-color-danger)">
                  <el-icon><Delete /></el-icon>删除班级
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
        <div class="class-stats">
          <div class="stat-item">
            <span class="stat-num">{{ cls.member_count }}</span>
            <span class="stat-label">学生</span>
          </div>
          <div class="stat-divider"></div>
          <div class="stat-item">
            <span class="stat-num">{{ cls.created_at?.slice(0, 10) }}</span>
            <span class="stat-label">创建日期</span>
          </div>
        </div>
        <div class="class-actions">
          <el-button size="small" @click="viewAnalytics(cls.id)">
            <el-icon><DataAnalysis /></el-icon>
            学情分析
          </el-button>
          <el-button size="small" type="primary" @click="openMembers(cls)">
            <el-icon><User /></el-icon>
            成员管理
          </el-button>
        </div>
      </div>
    </div>

    <!-- 创建班级对话框 -->
    <el-dialog v-model="showCreateDialog" title="创建班级" width="420px">
      <el-form ref="createFormRef" :model="createForm" :rules="createRules" label-position="top">
        <el-form-item label="班级名称" prop="name">
          <el-input v-model="createForm.name" placeholder="如：高二信息技术实验班" clearable />
        </el-form-item>
        <el-form-item label="班级描述">
          <el-input v-model="createForm.description" type="textarea" :rows="3" placeholder="选填" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="handleCreate">确定创建</el-button>
      </template>
    </el-dialog>

    <!-- 编辑班级对话框 -->
    <el-dialog v-model="showEditDialog" title="编辑班级" width="420px">
      <el-form ref="editFormRef" :model="editForm" label-position="top">
        <el-form-item label="班级名称">
          <el-input v-model="editForm.name" placeholder="班级名称" clearable />
        </el-form-item>
        <el-form-item label="班级描述">
          <el-input v-model="editForm.description" type="textarea" :rows="3" placeholder="选填" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showEditDialog = false">取消</el-button>
        <el-button type="primary" :loading="editing" @click="handleEditClass">保存修改</el-button>
      </template>
    </el-dialog>

    <!-- 班级成员管理对话框 -->
    <el-dialog v-model="showMembersDialog" :title="`${currentClass?.name || ''} - 成员管理`" width="800px">
      <!-- 搜索添加学生 -->
      <div class="member-search">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索学生（用户名/姓名），留空显示全部"
          clearable
          style="width: 320px;"
          @keyup.enter="searchStudents"
          @clear="searchStudents"
        >
          <template #append>
            <el-button @click="searchStudents" :loading="searching">
              <el-icon><Search /></el-icon>
            </el-button>
          </template>
        </el-input>
      </div>

      <!-- 搜索结果/可添加学生列表 -->
      <div v-if="searchResults.length > 0" class="search-results">
        <div class="search-results-header">
          <span>可添加学生 ({{ searchResults.filter(s => !s.in_current_class).length }})</span>
          <el-button size="small" type="primary" @click="addSelectedStudents" :disabled="selectedStudentIds.length === 0">
            添加选中到本班 ({{ selectedStudentIds.length }})
          </el-button>
        </div>
        <el-checkbox-group v-model="selectedStudentIds">
          <div v-for="s in searchResults" :key="s.id" class="search-result-item" :class="{ 'already-in-class': s.in_current_class }">
            <el-checkbox :value="s.id" :disabled="s.in_current_class">
              <span class="sr-name">{{ s.real_name || s.username }}</span>
              <span class="sr-username">@{{ s.username }}</span>
              <el-tag v-if="s.in_current_class" size="small" type="info">已在本班</el-tag>
              <template v-else-if="s.current_classes && s.current_classes.length > 0">
                <el-tag v-for="cn in s.current_classes" :key="cn" size="small" type="warning" style="margin-left: 4px;">{{ cn }}</el-tag>
              </template>
              <el-tag v-else size="small" type="success" style="margin-left: 4px;">未分班</el-tag>
            </el-checkbox>
          </div>
        </el-checkbox-group>
      </div>

      <!-- 当前成员列表 -->
      <div class="member-list-section">
        <div class="member-list-header">
          <span>班级成员 ({{ members.length }})</span>
        </div>
        <div v-if="membersLoading" style="padding: 20px; text-align: center;">
          <el-skeleton :rows="3" animated />
        </div>
        <div v-else-if="members.length === 0" class="no-members">
          <p>暂无成员，请搜索并添加学生</p>
        </div>
        <el-table v-else :data="members" style="width: 100%">
          <el-table-column prop="real_name" label="姓名" width="100" />
          <el-table-column prop="username" label="用户名" width="110" />
          <el-table-column prop="email" label="邮箱" />
          <el-table-column prop="overall_score" label="综合分" width="80">
            <template #default="{ row }">
              <el-tag :type="row.overall_score >= 60 ? 'success' : 'danger'" size="small">
                {{ row.overall_score }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="is_active" label="状态" width="70">
            <template #default="{ row }">
              <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
                {{ row.is_active ? '正常' : '停用' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="80" fixed="right">
            <template #default="{ row }">
              <el-button type="danger" size="small" text @click="removeMember(row)">
                移除
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-dialog>

    <!-- 学生管理对话框（独立） -->
    <el-dialog v-model="showStudentManage" title="学生管理" width="900px" top="5vh">
      <div class="student-toolbar">
        <el-input
          v-model="studentKeyword"
          placeholder="搜索学生（用户名/姓名/邮箱）"
          clearable
          style="width: 260px;"
          @keyup.enter="loadStudents"
          @clear="loadStudents"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-button type="primary" @click="openCreateStudent">
          <el-icon><Plus /></el-icon>新增学生
        </el-button>
      </div>

      <el-table :data="students" style="width: 100%" v-loading="studentsLoading" stripe>
        <el-table-column prop="real_name" label="姓名" width="90" />
        <el-table-column prop="username" label="用户名" width="100" />
        <el-table-column prop="email" label="邮箱" width="170" />
        <el-table-column label="所属班级" min-width="130">
          <template #default="{ row }">
            <template v-if="row.classes && row.classes.length > 0">
              <el-tag v-for="cn in row.classes" :key="cn" size="small" style="margin: 2px;">{{ cn }}</el-tag>
            </template>
            <span v-else style="color: var(--text-secondary); font-size: 12px;">未分配</span>
          </template>
        </el-table-column>
        <el-table-column prop="overall_score" label="综合分" width="75">
          <template #default="{ row }">
            <el-tag :type="row.overall_score >= 60 ? 'success' : row.overall_score > 0 ? 'warning' : 'info'" size="small">
              {{ row.overall_score }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="is_active" label="状态" width="65">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'danger'" size="small">
              {{ row.is_active ? '正常' : '停用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button size="small" text type="primary" @click="openAssignClass(row)">分配班级</el-button>
            <el-button size="small" text type="warning" @click="resetStudentPwd(row)">重置密码</el-button>
            <el-button size="small" text type="danger" @click="deleteStudent(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="student-pagination" v-if="studentTotal > studentPageSize">
        <el-pagination
          v-model:current-page="studentPage"
          :page-size="studentPageSize"
          :total="studentTotal"
          layout="total, prev, pager, next"
          @current-change="loadStudents"
        />
      </div>
    </el-dialog>

    <!-- 新增/编辑学生对话框 -->
    <el-dialog v-model="showStudentFormDialog" :title="isEditingStudent ? '编辑学生' : '新增学生'" width="450px">
      <el-form ref="studentFormRef" :model="studentForm" :rules="studentFormRules" label-position="top">
        <el-form-item label="用户名" prop="username" v-if="!isEditingStudent">
          <el-input v-model="studentForm.username" placeholder="登录用户名" clearable />
        </el-form-item>
        <el-form-item v-else label="用户名">
          <el-input :model-value="studentForm.username" disabled />
        </el-form-item>
        <el-form-item label="真实姓名" prop="real_name">
          <el-input v-model="studentForm.real_name" placeholder="学生姓名" clearable />
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="studentForm.email" placeholder="邮箱地址" clearable />
        </el-form-item>
        <el-form-item v-if="!isEditingStudent" label="初始密码" prop="password">
          <el-input v-model="studentForm.password" type="password" show-password placeholder="默认 123456" />
        </el-form-item>
        <el-form-item v-if="isEditingStudent" label="状态">
          <el-switch v-model="studentForm.is_active" active-text="正常" inactive-text="停用" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showStudentFormDialog = false">取消</el-button>
        <el-button type="primary" :loading="savingStudent" @click="handleSaveStudent">
          {{ isEditingStudent ? '保存修改' : '创建学生' }}
        </el-button>
      </template>
    </el-dialog>

    <!-- 分配班级对话框 -->
    <el-dialog v-model="showAssignDialog" :title="`分配班级 - ${assigningStudent?.real_name || assigningStudent?.username || ''}`" width="500px">
      <p style="margin-bottom: 12px; color: var(--text-secondary); font-size: 13px;">
        选择要将该学生分配到的班级（可多选）：
      </p>
      <el-checkbox-group v-model="assignClassIds">
        <div v-for="cls in classes" :key="cls.id" style="padding: 6px 0;">
          <el-checkbox :value="cls.id">
            {{ cls.name }}
            <span style="color: var(--text-secondary); font-size: 12px;">（{{ cls.member_count }}人）</span>
          </el-checkbox>
        </div>
      </el-checkbox-group>
      <div v-if="classes.length === 0" style="padding: 20px; text-align: center; color: var(--text-secondary);">
        暂无班级，请先创建班级
      </div>
      <template #footer>
        <el-button @click="showAssignDialog = false">取消</el-button>
        <el-button type="primary" :loading="assigning" :disabled="assignClassIds.length === 0" @click="handleAssignClass">
          确定分配
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { teachingApi } from '@/api/index'

const router = useRouter()
const loading = ref(false)
const creating = ref(false)
const showCreateDialog = ref(false)
const createFormRef = ref()
const classes = ref<any[]>([])

const createForm = ref({ name: '', description: '' })
const createRules = {
  name: [{ required: true, message: '请输入班级名称', trigger: 'blur' }],
}

// 编辑班级
const showEditDialog = ref(false)
const editing = ref(false)
const editForm = ref({ id: 0, name: '', description: '' })

// 成员管理
const showMembersDialog = ref(false)
const currentClass = ref<any>(null)
const members = ref<any[]>([])
const membersLoading = ref(false)
const searchKeyword = ref('')
const searchResults = ref<any[]>([])
const searching = ref(false)
const selectedStudentIds = ref<number[]>([])

// 学生管理
const showStudentManage = ref(false)
const students = ref<any[]>([])
const studentsLoading = ref(false)
const studentKeyword = ref('')
const studentPage = ref(1)
const studentPageSize = ref(20)
const studentTotal = ref(0)

// 新增/编辑学生
const showStudentFormDialog = ref(false)
const isEditingStudent = ref(false)
const savingStudent = ref(false)
const editingStudentId = ref(0)
const studentFormRef = ref()
const studentForm = ref({
  username: '',
  real_name: '',
  email: '',
  password: '123456',
  is_active: true,
})
const studentFormRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 32, message: '用户名长度 3-32 位', trigger: 'blur' },
  ],
  real_name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
}

onMounted(async () => {
  await loadClasses()
})

async function loadClasses() {
  loading.value = true
  try {
    const res = await teachingApi.getClasses()
    classes.value = res.classes || []
  } catch {} finally {
    loading.value = false
  }
}

// ========= 班级 CRUD =========

async function handleCreate() {
  const valid = await createFormRef.value?.validate().catch(() => false)
  if (!valid) return

  creating.value = true
  try {
    await teachingApi.createClass(createForm.value)
    ElMessage.success('班级创建成功')
    showCreateDialog.value = false
    createForm.value = { name: '', description: '' }
    await loadClasses()
  } catch {} finally {
    creating.value = false
  }
}

function handleClassCommand(cmd: string, cls: any) {
  if (cmd === 'edit') {
    editForm.value = { id: cls.id, name: cls.name, description: cls.description }
    showEditDialog.value = true
  } else if (cmd === 'delete') {
    handleDeleteClass(cls)
  }
}

async function handleEditClass() {
  if (!editForm.value.name.trim()) {
    ElMessage.warning('班级名称不能为空')
    return
  }
  editing.value = true
  try {
    await teachingApi.updateClass(editForm.value.id, {
      name: editForm.value.name,
      description: editForm.value.description,
    })
    ElMessage.success('班级信息已更新')
    showEditDialog.value = false
    await loadClasses()
  } catch {
    ElMessage.error('更新失败')
  } finally {
    editing.value = false
  }
}

async function handleDeleteClass(cls: any) {
  try {
    await ElMessageBox.confirm(
      `确定要删除班级「${cls.name}」吗？该操作不可恢复，所有成员将被移出。`,
      '确认删除',
      { type: 'warning', confirmButtonText: '确定删除', cancelButtonText: '取消' }
    )
    await teachingApi.deleteClass(cls.id)
    ElMessage.success('班级已删除')
    await loadClasses()
  } catch (e: any) {
    if (e !== 'cancel') ElMessage.error('删除失败')
  }
}

function viewAnalytics(classId: number) {
  router.push({ path: '/teacher/analytics', query: { classId } })
}

// ========= 成员管理 =========

async function openMembers(cls: any) {
  currentClass.value = cls
  members.value = []
  searchResults.value = []
  selectedStudentIds.value = []
  searchKeyword.value = ''
  showMembersDialog.value = true

  membersLoading.value = true
  try {
    const res = await teachingApi.getClassMembers(cls.id) as any
    members.value = res.members || []
  } catch {
    ElMessage.error('加载成员列表失败')
  } finally {
    membersLoading.value = false
  }

  // 自动加载全部可添加学生
  await searchStudents()
}

async function searchStudents() {
  searching.value = true
  try {
    const res = await teachingApi.searchStudents(
      searchKeyword.value.trim(),
      currentClass.value?.id
    ) as any
    searchResults.value = res.students || []
  } catch {
    searchResults.value = []
  } finally {
    searching.value = false
  }
}

async function addSelectedStudents() {
  if (selectedStudentIds.value.length === 0 || !currentClass.value) return
  try {
    const res = await teachingApi.addClassMembers(
      currentClass.value.id,
      selectedStudentIds.value
    ) as any
    ElMessage.success(res.message || `成功添加 ${res.added} 名学生`)
    selectedStudentIds.value = []
    searchResults.value = []
    searchKeyword.value = ''
    const membersRes = await teachingApi.getClassMembers(currentClass.value.id) as any
    members.value = membersRes.members || []
    await loadClasses()
  } catch {
    ElMessage.error('添加学生失败')
  }
}

async function removeMember(member: any) {
  if (!currentClass.value) return
  try {
    await ElMessageBox.confirm(
      `确定要将 ${member.real_name || member.username} 移出班级吗？`,
      '确认移除',
      { type: 'warning' }
    )
    await teachingApi.removeClassMember(currentClass.value.id, member.id)
    ElMessage.success('已移除')
    const membersRes = await teachingApi.getClassMembers(currentClass.value.id) as any
    members.value = membersRes.members || []
    await loadClasses()
  } catch (e: any) {
    if (e !== 'cancel') ElMessage.error('移除失败')
  }
}

// ========= 学生 CRUD =========

async function loadStudents() {
  studentsLoading.value = true
  try {
    const res = await teachingApi.getStudents({
      keyword: studentKeyword.value || undefined,
      page: studentPage.value,
      page_size: studentPageSize.value,
    }) as any
    students.value = res.students || []
    studentTotal.value = res.total || 0
  } catch {
    ElMessage.error('加载学生列表失败')
  } finally {
    studentsLoading.value = false
  }
}

// 监听学生管理对话框打开
import { watch } from 'vue'
watch(showStudentManage, (val) => {
  if (val) {
    studentPage.value = 1
    studentKeyword.value = ''
    loadStudents()
  }
})

function openCreateStudent() {
  isEditingStudent.value = false
  editingStudentId.value = 0
  studentForm.value = {
    username: '',
    real_name: '',
    email: '',
    password: '123456',
    is_active: true,
  }
  showStudentFormDialog.value = true
}

function openEditStudent(row: any) {
  isEditingStudent.value = true
  editingStudentId.value = row.id
  studentForm.value = {
    username: row.username,
    real_name: row.real_name,
    email: row.email,
    password: '',
    is_active: row.is_active,
  }
  showStudentFormDialog.value = true
}

async function handleSaveStudent() {
  const valid = await studentFormRef.value?.validate().catch(() => false)
  if (!valid) return

  savingStudent.value = true
  try {
    if (isEditingStudent.value) {
      const data: any = {
        real_name: studentForm.value.real_name,
        email: studentForm.value.email,
        is_active: studentForm.value.is_active,
      }
      if (studentForm.value.password) {
        data.password = studentForm.value.password
      }
      await teachingApi.updateStudent(editingStudentId.value, data)
      ElMessage.success('学生信息已更新')
    } else {
      await teachingApi.createStudent({
        username: studentForm.value.username,
        real_name: studentForm.value.real_name || undefined,
        email: studentForm.value.email || undefined,
        password: studentForm.value.password || undefined,
      })
      ElMessage.success('学生账号创建成功')
    }
    showStudentFormDialog.value = false
    await loadStudents()
  } catch (e: any) {
    const msg = e?.response?.data?.detail || '操作失败'
    ElMessage.error(msg)
  } finally {
    savingStudent.value = false
  }
}

async function resetStudentPwd(row: any) {
  try {
    await ElMessageBox.confirm(
      `确定要将 ${row.real_name || row.username} 的密码重置为 123456 吗？`,
      '重置密码',
      { type: 'warning' }
    )
    await teachingApi.updateStudent(row.id, { password: '123456' })
    ElMessage.success('密码已重置为 123456')
  } catch (e: any) {
    if (e !== 'cancel') ElMessage.error('重置失败')
  }
}

async function deleteStudent(row: any) {
  try {
    await ElMessageBox.confirm(
      `确定要删除学生「${row.real_name || row.username}」吗？该学生将被停用并移出所有班级。`,
      '确认删除',
      { type: 'warning', confirmButtonText: '确定删除', cancelButtonText: '取消' }
    )
    await teachingApi.deleteStudent(row.id)
    ElMessage.success('学生已停用')
    await loadStudents()
    await loadClasses()
  } catch (e: any) {
    if (e !== 'cancel') ElMessage.error('删除失败')
  }
}

// ========= 分配班级 =========

const showAssignDialog = ref(false)
const assigningStudent = ref<any>(null)
const assignClassIds = ref<number[]>([])
const assigning = ref(false)

async function openAssignClass(row: any) {
  assigningStudent.value = row
  assignClassIds.value = []
  assigning.value = false

  // 获取学生当前所属的班级，预勾选教师的班级
  try {
    const res = await teachingApi.getStudentClasses(row.id) as any
    const myClassIds = (res.classes || [])
      .filter((c: any) => c.is_mine)
      .map((c: any) => c.id)
    assignClassIds.value = myClassIds
  } catch {}

  showAssignDialog.value = true
}

async function handleAssignClass() {
  if (!assigningStudent.value || assignClassIds.value.length === 0) return
  assigning.value = true
  try {
    const res = await teachingApi.assignStudentToClasses(
      assigningStudent.value.id,
      assignClassIds.value
    ) as any
    ElMessage.success(res.message || `成功分配到 ${res.added} 个班级`)
    showAssignDialog.value = false
    await loadStudents()
    await loadClasses()
  } catch (e: any) {
    const msg = e?.response?.data?.detail || '分配失败'
    ElMessage.error(msg)
  } finally {
    assigning.value = false
  }
}
</script>

<style scoped>
.classes-view { max-width: 1200px; }

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.page-title { font-size: 22px; font-weight: 700; color: var(--text-primary); }
.header-actions { display: flex; gap: 10px; }

.loading-wrap, .empty-state { padding: 40px 0; }

.class-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 20px;
}

.class-card {
  background: white;
  border-radius: var(--radius);
  padding: 20px;
  box-shadow: var(--shadow);
  border: 1px solid var(--border);
  transition: all 0.2s;
}

.class-card:hover { box-shadow: 0 6px 20px rgba(0,0,0,0.12); transform: translateY(-2px); }

.class-card-header {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 16px;
}

.class-avatar {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  background: linear-gradient(135deg, #667eea, #764ba2);
  color: white;
  font-size: 22px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.class-info { flex: 1; min-width: 0; }
.class-name { font-size: 16px; font-weight: 600; color: var(--text-primary); }
.class-desc { font-size: 12px; color: var(--text-secondary); margin-top: 2px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.more-btn { padding: 4px 8px; }

.class-stats {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 12px 0;
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
  margin-bottom: 14px;
}

.stat-item { text-align: center; }
.stat-num { display: block; font-size: 18px; font-weight: 600; color: var(--text-primary); }
.stat-label { font-size: 11px; color: var(--text-secondary); }
.stat-divider { width: 1px; height: 30px; background: var(--border); }

.class-actions { display: flex; gap: 8px; }

/* 成员管理弹窗 */
.member-search {
  margin-bottom: 16px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border);
}

.search-results {
  margin-bottom: 16px;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
}

.search-results-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
  font-size: 13px;
  font-weight: 600;
}

.search-result-item {
  padding: 8px 12px;
  border-radius: 4px;
  transition: background 0.2s;
}

.search-result-item:hover { background: #e9ecef; }
.search-result-item.already-in-class { opacity: 0.5; }

.sr-name { font-weight: 600; margin-right: 8px; }
.sr-username { color: var(--text-secondary); font-size: 12px; margin-right: 8px; }
.sr-email { color: var(--text-secondary); font-size: 12px; }

.member-list-section { margin-top: 8px; }
.member-list-header {
  font-size: 14px;
  font-weight: 600;
  margin-bottom: 10px;
}

.no-members {
  text-align: center;
  padding: 30px;
  color: var(--text-secondary);
  font-size: 13px;
}

/* 学生管理 */
.student-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.student-pagination {
  display: flex;
  justify-content: center;
  margin-top: 16px;
}
</style>
