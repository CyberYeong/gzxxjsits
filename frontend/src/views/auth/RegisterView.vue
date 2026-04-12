<template>
  <div class="register-page">
    <div class="bg-decoration">
      <div class="circle circle-1"></div>
      <div class="circle circle-2"></div>
    </div>

    <div class="register-container">
      <div class="register-card">
        <div class="card-header">
          <div class="logo">🤖</div>
          <h2>注册账号</h2>
          <p>高中信息技术智能辅导系统</p>
        </div>

        <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
          <el-form-item label="真实姓名" prop="real_name">
            <el-input v-model="form.real_name" placeholder="请输入真实姓名" size="large" prefix-icon="User" clearable />
          </el-form-item>
          <el-form-item label="用户名" prop="username">
            <el-input v-model="form.username" placeholder="请输入用户名（4-16位）" size="large" prefix-icon="Avatar" clearable />
          </el-form-item>
          <el-form-item label="邮箱" prop="email">
            <el-input v-model="form.email" placeholder="请输入邮箱" size="large" prefix-icon="Message" clearable />
          </el-form-item>
          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              type="password"
              placeholder="请输入密码（6位以上）"
              size="large"
              prefix-icon="Lock"
              show-password
              clearable
            />
          </el-form-item>
          <el-form-item label="角色" prop="role">
            <el-radio-group v-model="form.role" size="large" class="role-group">
              <el-radio-button value="student">🎓 学生</el-radio-button>
              <el-radio-button value="teacher">👨‍🏫 教师</el-radio-button>
            </el-radio-group>
          </el-form-item>

          <el-button
            type="primary"
            size="large"
            :loading="loading"
            class="register-btn"
            @click="handleRegister"
          >
            {{ loading ? '注册中...' : '立即注册' }}
          </el-button>
        </el-form>

        <div class="login-link">
          已有账号？
          <router-link to="/login">立即登录</router-link>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { authApi } from '@/api/auth'

const router = useRouter()
const authStore = useAuthStore()
const formRef = ref()
const loading = ref(false)

const form = ref({
  real_name: '',
  username: '',
  email: '',
  password: '',
  role: 'student',
})

const rules = {
  real_name: [{ required: true, message: '请输入真实姓名', trigger: 'blur' }],
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 4, max: 16, message: '用户名长度在 4-16 位', trigger: 'blur' },
  ],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '邮箱格式不正确', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度不少于 6 位', trigger: 'blur' },
  ],
  role: [{ required: true, message: '请选择角色', trigger: 'change' }],
}

async function handleRegister() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  try {
    const res = await authApi.register(form.value)
    authStore.$patch({
      token: res.access_token,
      user: res.user,
    })
    localStorage.setItem('token', res.access_token)
    localStorage.setItem('user', JSON.stringify(res.user))

    ElMessage.success('注册成功！欢迎加入！')
    const role = res.user.role
    if (role === 'teacher') router.push('/teacher')
    else router.push('/student')
  } catch {
    // 错误已在拦截器处理
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.register-page {
  min-height: 100vh;
  background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  position: relative;
}

.bg-decoration .circle {
  position: absolute;
  border-radius: 50%;
  opacity: 0.08;
}
.circle-1 { width: 400px; height: 400px; background: #409EFF; top: -100px; right: -100px; }
.circle-2 { width: 300px; height: 300px; background: #67C23A; bottom: -80px; left: -80px; }

.register-container {
  z-index: 1;
  width: 100%;
  max-width: 440px;
  padding: 0 16px;
}

.register-card {
  background: rgba(255,255,255,0.96);
  backdrop-filter: blur(20px);
  border-radius: 20px;
  padding: 40px;
  box-shadow: 0 25px 60px rgba(0,0,0,0.3);
}

.card-header {
  text-align: center;
  margin-bottom: 28px;
}

.logo { font-size: 48px; margin-bottom: 12px; }

.card-header h2 {
  font-size: 24px;
  font-weight: 700;
  color: #1a1a2e;
  margin-bottom: 4px;
}

.card-header p {
  font-size: 12px;
  color: #909399;
}

.role-group {
  width: 100%;
  display: flex;
}

.role-group :deep(.el-radio-button) { flex: 1; }
.role-group :deep(.el-radio-button__inner) { width: 100%; text-align: center; }

.register-btn {
  width: 100%;
  margin-top: 8px;
  height: 44px;
  font-size: 16px;
  border-radius: 8px;
  background: linear-gradient(135deg, #409EFF, #00d2ff);
  border: none;
  letter-spacing: 2px;
}

.register-btn:hover {
  opacity: 0.9;
  transform: translateY(-1px);
  box-shadow: 0 4px 15px rgba(64,158,255,0.4);
}

.login-link {
  text-align: center;
  margin-top: 16px;
  font-size: 13px;
  color: #909399;
}

.login-link a { color: #409EFF; text-decoration: none; }
</style>
