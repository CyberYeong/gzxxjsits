<template>
  <div class="users-view">
    <div class="page-header">
      <h1 class="page-title">用户管理</h1>
      <div class="header-actions">
        <el-input
          v-model="keyword"
          placeholder="搜索用户名/姓名/邮箱"
          clearable
          style="width: 220px"
          @keyup.enter="loadUsers"
          @clear="loadUsers"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-select v-model="roleFilter" placeholder="角色筛选" clearable @change="loadUsers" style="width: 120px">
          <el-option label="学生" value="student" />
          <el-option label="教师" value="teacher" />
          <el-option label="管理员" value="admin" />
        </el-select>
        <el-button type="primary" @click="openCreateDialog">
          <el-icon><Plus /></el-icon>
          新建用户
        </el-button>
      </div>
    </div>

    <div class="card">
      <el-table :data="users" v-loading="loading" border stripe>
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="real_name" label="姓名" width="100" />
        <el-table-column prop="username" label="用户名" width="120" />
        <el-table-column prop="email" label="邮箱" min-width="180" />
        <el-table-column prop="role" label="角色" width="90">
          <template #default="{ row }">
            <el-tag
              :type="{ student: 'success', teacher: 'warning', admin: 'danger' }[row.role]"
              size="small"
            >
              {{ { student: '学生', teacher: '教师', admin: '管理员' }[row.role] || row.role }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-switch
              v-model="row.is_active"
              @change="toggleUserStatus(row)"
              :loading="row._loading"
            />
          </template>
        </el-table-column>
        <el-table-column label="注册时间" width="110">
          <template #default="{ row }">{{ row.created_at?.slice(0, 10) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" text @click="openEditDialog(row)">编辑</el-button>
            <el-button size="small" type="warning" text @click="handleResetPassword(row)">重置密码</el-button>
            <el-button size="small" type="danger" text @click="confirmDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-wrap">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          layout="total, prev, pager, next"
          @current-change="loadUsers"
        />
      </div>
    </div>

    <!-- 新建用户对话框 -->
    <el-dialog v-model="showCreateDialog" title="新建用户" width="480px" destroy-on-close>
      <el-form ref="createFormRef" :model="createForm" :rules="createRules" label-width="80px">
        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="姓名" prop="real_name">
              <el-input v-model="createForm.real_name" placeholder="真实姓名" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="用户名" prop="username">
              <el-input v-model="createForm.username" placeholder="登录用户名" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="createForm.email" placeholder="邮箱地址" />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="createForm.password" type="password" placeholder="初始密码" show-password />
        </el-form-item>
        <el-form-item label="角色">
          <el-radio-group v-model="createForm.role">
            <el-radio value="student">学生</el-radio>
            <el-radio value="teacher">教师</el-radio>
            <el-radio value="admin">管理员</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="handleCreate">确定创建</el-button>
      </template>
    </el-dialog>

    <!-- 编辑用户对话框 -->
    <el-dialog v-model="showEditDialog" title="编辑用户" width="480px" destroy-on-close>
      <el-form ref="editFormRef" :model="editForm" label-width="80px">
        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="姓名">
              <el-input v-model="editForm.real_name" placeholder="真实姓名" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="角色">
              <el-select v-model="editForm.role" style="width: 100%">
                <el-option label="学生" value="student" />
                <el-option label="教师" value="teacher" />
                <el-option label="管理员" value="admin" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="邮箱">
          <el-input v-model="editForm.email" placeholder="邮箱地址" />
        </el-form-item>
        <el-form-item label="新密码">
          <el-input
            v-model="editForm.password"
            type="password"
            placeholder="留空则不修改密码"
            show-password
          />
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="editForm.is_active" active-text="启用" inactive-text="禁用" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showEditDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleEdit">保存修改</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { adminApi } from '@/api/index'

const loading = ref(false)
const creating = ref(false)
const saving = ref(false)
const keyword = ref('')
const showCreateDialog = ref(false)
const showEditDialog = ref(false)
const users = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const roleFilter = ref('')
const createFormRef = ref()
const editFormRef = ref()

const createForm = ref({
  real_name: '',
  username: '',
  email: '',
  password: '',
  role: 'student',
})

const editForm = ref({
  id: 0,
  real_name: '',
  email: '',
  password: '',
  role: '',
  is_active: true,
})

const createRules = {
  real_name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  email: [{ required: true, message: '请输入邮箱', trigger: 'blur' }],
  password: [{ required: true, min: 6, message: '密码不少于6位', trigger: 'blur' }],
}

onMounted(loadUsers)

async function loadUsers() {
  loading.value = true
  try {
    const res = await adminApi.getUsers({
      role: roleFilter.value || undefined,
      keyword: keyword.value || undefined,
      page: page.value,
      page_size: pageSize.value,
    })
    users.value = (res.users || []).map((u: any) => ({ ...u, _loading: false }))
    total.value = res.total || 0
  } catch {
    ElMessage.error('加载用户列表失败')
  } finally {
    loading.value = false
  }
}

function openCreateDialog() {
  createForm.value = { real_name: '', username: '', email: '', password: '', role: 'student' }
  showCreateDialog.value = true
}

function openEditDialog(user: any) {
  editForm.value = {
    id: user.id,
    real_name: user.real_name,
    email: user.email,
    password: '',
    role: user.role,
    is_active: user.is_active,
  }
  showEditDialog.value = true
}

async function toggleUserStatus(user: any) {
  user._loading = true
  try {
    await adminApi.updateUser(user.id, { is_active: user.is_active })
    ElMessage.success(user.is_active ? '用户已启用' : '用户已禁用')
  } catch {
    user.is_active = !user.is_active
  } finally {
    user._loading = false
  }
}

async function handleCreate() {
  const valid = await createFormRef.value?.validate().catch(() => false)
  if (!valid) return

  creating.value = true
  try {
    await adminApi.createUser(createForm.value)
    ElMessage.success('用户创建成功')
    showCreateDialog.value = false
    await loadUsers()
  } catch (err: any) {
    const detail = err?.response?.data?.detail
    if (detail) ElMessage.error(detail)
  } finally {
    creating.value = false
  }
}

async function handleEdit() {
  saving.value = true
  try {
    const data: any = {
      real_name: editForm.value.real_name,
      email: editForm.value.email,
      role: editForm.value.role,
      is_active: editForm.value.is_active,
    }
    if (editForm.value.password) {
      data.password = editForm.value.password
    }
    await adminApi.updateUser(editForm.value.id, data)
    ElMessage.success('用户信息已更新')
    showEditDialog.value = false
    await loadUsers()
  } catch (err: any) {
    const detail = err?.response?.data?.detail
    if (detail) ElMessage.error(detail)
  } finally {
    saving.value = false
  }
}

async function handleResetPassword(user: any) {
  try {
    await ElMessageBox.confirm(
      `确定将用户 "${user.real_name}" 的密码重置为 123456 吗？`,
      '重置密码',
      { type: 'warning', confirmButtonText: '确定重置', cancelButtonText: '取消' }
    )
    await adminApi.resetPassword(user.id)
    ElMessage.success('密码已重置为 123456')
  } catch {
    // 用户取消
  }
}

async function confirmDelete(user: any) {
  try {
    await ElMessageBox.confirm(
      `确定要删除用户 "${user.real_name}" 吗？此操作将禁用该用户并移出所有班级，不可恢复！`,
      '删除用户',
      { type: 'error', confirmButtonText: '确定删除', cancelButtonText: '取消' }
    )
    await adminApi.deleteUser(user.id)
    ElMessage.success('用户已删除')
    await loadUsers()
  } catch {
    // 用户取消
  }
}
</script>

<style scoped>
.users-view { max-width: 1200px; }

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.page-title { font-size: 22px; font-weight: 700; }
.header-actions { display: flex; gap: 12px; align-items: center; }

.card {
  background: white;
  border-radius: var(--radius);
  padding: 20px;
  box-shadow: var(--shadow);
  border: 1px solid var(--border);
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}
</style>
