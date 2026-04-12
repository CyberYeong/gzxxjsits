<template>
  <div class="classes-view">
    <div class="page-header">
      <h2>📚 我的班级</h2>
      <p class="subtitle">查看你所在的班级信息</p>
    </div>

    <div v-if="myClasses.length === 0" class="empty-state">
      <el-empty description="你暂未分配到任何班级，请联系教师或管理员进行分配" />
    </div>

    <div v-else class="class-grid">
      <div
        v-for="cls in myClasses"
        :key="cls.id"
        class="class-card"
      >
        <div class="class-card-header">
          <div class="class-icon">📖</div>
          <el-tag type="success" size="small">已加入</el-tag>
        </div>
        <h4 class="class-name">{{ cls.name }}</h4>
        <p class="class-desc" v-if="cls.description">{{ cls.description }}</p>
        <div class="class-meta">
          <span><el-icon><User /></el-icon> {{ cls.teacher_name }}</span>
          <span><el-icon><UserFilled /></el-icon> {{ cls.member_count }}人</span>
        </div>
        <div class="class-footer">
          <span class="join-time">加入于 {{ formatDate(cls.joined_at) }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { User, UserFilled } from '@element-plus/icons-vue'
import { learningApi } from '@/api'

interface ClassInfo {
  id: number
  name: string
  description: string
  teacher_name: string
  member_count: number
  joined_at?: string
}

const myClasses = ref<ClassInfo[]>([])

async function loadMyClasses() {
  try {
    const res = await learningApi.getMyClasses()
    myClasses.value = res.classes || []
  } catch {
    ElMessage.error('加载班级列表失败')
  }
}

function formatDate(isoStr?: string) {
  if (!isoStr) return ''
  const d = new Date(isoStr)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

onMounted(() => {
  loadMyClasses()
})
</script>

<style scoped>
.classes-view {
  max-width: 1100px;
}

.page-header {
  margin-bottom: 28px;
}

.page-header h2 {
  font-size: 22px;
  font-weight: 700;
  margin: 0 0 6px;
}

.subtitle {
  color: var(--text-secondary);
  font-size: 14px;
  margin: 0;
}

.empty-state {
  padding: 60px 0;
}

.class-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 16px;
}

.class-card {
  background: var(--bg-card, #fff);
  border: 1px solid var(--border, #e4e7ed);
  border-radius: 12px;
  padding: 20px;
  transition: all 0.25s;
}

.class-card:hover {
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
  transform: translateY(-2px);
}

.class-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.class-icon {
  font-size: 28px;
}

.class-name {
  font-size: 16px;
  font-weight: 600;
  margin: 0 0 8px;
}

.class-desc {
  font-size: 13px;
  color: var(--text-secondary);
  margin: 0 0 12px;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.class-meta {
  display: flex;
  gap: 16px;
  font-size: 13px;
  color: var(--text-secondary);
  margin-bottom: 12px;
}

.class-meta span {
  display: flex;
  align-items: center;
  gap: 4px;
}

.class-footer {
  display: flex;
  align-items: center;
  padding-top: 12px;
  border-top: 1px solid var(--border, #f0f0f0);
}

.join-time {
  font-size: 12px;
  color: var(--text-secondary);
}
</style>
