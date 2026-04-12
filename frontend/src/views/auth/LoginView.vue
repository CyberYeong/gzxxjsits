<template>
  <div class="login-page">
    <!-- 背景装饰 -->
    <div class="bg-decoration">
      <div class="circle circle-1"></div>
      <div class="circle circle-2"></div>
      <div class="circle circle-3"></div>
    </div>

    <div class="login-container">
      <!-- 左侧介绍 -->
      <div class="login-hero">
        <div class="hero-icon">🤖</div>
        <h1 class="hero-title">高中信息技术<br/>智能辅导系统</h1>
        <p class="hero-subtitle">基于大语言模型的多智能体协同教学平台</p>
        <div class="features">
          <div class="feature-item" v-for="f in features" :key="f.icon">
            <span class="feature-icon">{{ f.icon }}</span>
            <span>{{ f.text }}</span>
          </div>
        </div>
      </div>

      <!-- 右侧登录表单 -->
      <div class="login-card">
        <div class="card-header">
          <h2>欢迎登录</h2>
          <p>曲靖农校综合高中信息技术学业水平考试备考平台</p>
        </div>

        <el-form ref="formRef" :model="form" :rules="rules" label-position="top" @keyup.enter="handleLogin">
          <el-form-item label="用户名" prop="username">
            <el-input
              v-model="form.username"
              placeholder="请输入用户名"
              size="large"
              prefix-icon="User"
              clearable
            />
          </el-form-item>
          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              type="password"
              placeholder="请输入密码"
              size="large"
              prefix-icon="Lock"
              show-password
              clearable
            />
          </el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="loading"
            class="login-btn"
            @click="handleLogin"
          >
            {{ loading ? '登录中...' : '登 录' }}
          </el-button>
        </el-form>

        <div class="register-link">
          还没有账号？
          <router-link to="/register">立即注册</router-link>
        </div>

        <!-- 快速登录提示 -->
        <el-divider>测试账号</el-divider>
        <div class="demo-accounts">
          <el-tag
            v-for="demo in demoAccounts"
            :key="demo.username"
            :type="demo.type"
            class="demo-tag"
            @click="fillDemo(demo)"
          >
            {{ demo.label }}
          </el-tag>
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

const router = useRouter()
const authStore = useAuthStore()
const formRef = ref()
const loading = ref(false)

const form = ref({ username: '', password: '' })
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

const features = [
  { icon: '🧠', text: '多智能体协同辅导' },
  { icon: '📚', text: '10大考点全覆盖' },
  { icon: '🎯', text: '个性化学习路径' },
  { icon: '📊', text: '实时学情分析' },
]

const demoAccounts = [
  { label: '学生端', username: 'student01', password: 'student123', type: 'success' },
  { label: '教师端', username: 'teacher01', password: 'teacher123', type: 'warning' },
  { label: '管理员', username: 'admin', password: 'admin123456', type: 'danger' },
]

function fillDemo(demo: any) {
  form.value.username = demo.username
  form.value.password = demo.password
}

async function handleLogin() {
  await formRef.value?.validate()
  loading.value = true
  try {
    const res = await authStore.login(form.value.username, form.value.password)
    ElMessage.success(`欢迎回来，${res.user.real_name}！`)
    const role = res.user.role
    if (role === 'admin') router.push('/admin')
    else if (role === 'teacher') router.push('/teacher')
    else router.push('/student')
  } catch {
    // 错误已在拦截器处理
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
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
.circle-2 { width: 300px; height: 300px; background: #00d2ff; bottom: -80px; left: -80px; }
.circle-3 { width: 200px; height: 200px; background: #67C23A; top: 50%; left: 30%; }

.login-container {
  display: flex;
  gap: 60px;
  align-items: center;
  max-width: 900px;
  width: 90%;
  z-index: 1;
}

.login-hero {
  flex: 1;
  color: white;
}

.hero-icon { font-size: 60px; margin-bottom: 20px; }

.hero-title {
  font-size: 32px;
  font-weight: 700;
  line-height: 1.4;
  margin-bottom: 12px;
  background: linear-gradient(135deg, #ffffff, #a0c4ff);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.hero-subtitle {
  font-size: 15px;
  color: rgba(255,255,255,0.65);
  margin-bottom: 32px;
}

.features { display: flex; flex-direction: column; gap: 12px; }

.feature-item {
  display: flex;
  align-items: center;
  gap: 10px;
  color: rgba(255,255,255,0.8);
  font-size: 14px;
}

.feature-icon { font-size: 20px; }

.login-card {
  width: 380px;
  background: rgba(255,255,255,0.95);
  backdrop-filter: blur(20px);
  border-radius: 20px;
  padding: 40px;
  box-shadow: 0 25px 60px rgba(0,0,0,0.3);
}

.card-header {
  text-align: center;
  margin-bottom: 28px;
}

.card-header h2 {
  font-size: 24px;
  font-weight: 700;
  color: #1a1a2e;
  margin-bottom: 6px;
}

.card-header p {
  font-size: 12px;
  color: #909399;
}

.login-btn {
  width: 100%;
  margin-top: 8px;
  height: 44px;
  font-size: 16px;
  border-radius: 8px;
  background: linear-gradient(135deg, #409EFF, #00d2ff);
  border: none;
  letter-spacing: 2px;
}

.login-btn:hover {
  opacity: 0.9;
  transform: translateY(-1px);
  box-shadow: 0 4px 15px rgba(64,158,255,0.4);
}

.register-link {
  text-align: center;
  margin-top: 16px;
  font-size: 13px;
  color: #909399;
}

.register-link a { color: #409EFF; text-decoration: none; }

.demo-accounts {
  display: flex;
  gap: 8px;
  justify-content: center;
  flex-wrap: wrap;
}

.demo-tag {
  cursor: pointer;
  transition: all 0.2s;
}

.demo-tag:hover {
  transform: scale(1.05);
}

@media (max-width: 768px) {
  .login-hero { display: none; }
  .login-container { justify-content: center; }
  .login-card { width: 100%; }
}
</style>
