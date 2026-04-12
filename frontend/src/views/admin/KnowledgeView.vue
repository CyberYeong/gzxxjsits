<template>
  <div class="knowledge-view">
    <div class="page-header">
      <h1 class="page-title">知识库管理</h1>
      <div class="header-actions">
        <el-select v-model="chapterFilter" placeholder="按考点筛选" clearable @change="loadKPs" style="width: 180px">
          <el-option v-for="n in 10" :key="n" :label="`考点${n}: ${chapterNames[n-1]}`" :value="n" />
        </el-select>
        <el-button type="primary" @click="showAddDialog = true">
          <el-icon><Plus /></el-icon>
          添加知识点
        </el-button>
      </div>
    </div>

    <!-- 考点概览 -->
    <div class="chapter-overview">
      <div
        v-for="(ch, idx) in chapterStats"
        :key="idx"
        class="chapter-badge"
        :class="{ active: chapterFilter === idx + 1 }"
        @click="chapterFilter = chapterFilter === idx + 1 ? null : idx + 1; loadKPs()"
      >
        <div class="ch-num">{{ idx + 1 }}</div>
        <div class="ch-name">{{ ch.name }}</div>
        <div class="ch-count">{{ ch.count }} 个知识点</div>
      </div>
    </div>

    <!-- 知识点列表 -->
    <div class="card">
      <el-table :data="kps" v-loading="loading" border>
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="code" label="编码" width="100">
          <template #default="{ row }">
            <el-tag type="info" size="small">{{ row.code }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="知识点名称" min-width="180" />
        <el-table-column label="所属考点" width="100">
          <template #default="{ row }">
            <el-tag size="small">考点{{ row.chapter }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="难度" width="90">
          <template #default="{ row }">
            <el-rate :model-value="row.difficulty" disabled :max="5" size="small" />
          </template>
        </el-table-column>
      </el-table>
      <div class="count-info">共 {{ kps.length }} 个知识点</div>
    </div>

    <!-- 添加知识点对话框 -->
    <el-dialog v-model="showAddDialog" title="添加知识点" width="560px">
      <el-form ref="addFormRef" :model="addForm" :rules="addRules" label-position="top">
        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="知识点编码" prop="code">
              <el-input v-model="addForm.code" placeholder="如: KP01-05" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="所属考点" prop="chapter">
              <el-select v-model="addForm.chapter" style="width: 100%">
                <el-option v-for="n in 10" :key="n" :label="`考点${n}`" :value="n" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="知识点名称" prop="name">
          <el-input v-model="addForm.name" placeholder="知识点名称" />
        </el-form-item>
        <el-form-item label="考点名称" prop="chapter_name">
          <el-input v-model="addForm.chapter_name" placeholder="如: 数据、信息与知识" />
        </el-form-item>
        <el-form-item label="难度等级">
          <el-rate v-model="addForm.difficulty" :max="5" />
        </el-form-item>
        <el-form-item label="知识点描述" prop="description">
          <el-input
            v-model="addForm.description"
            type="textarea"
            :rows="4"
            placeholder="详细描述该知识点的内容要点..."
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="primary" :loading="adding" @click="handleAdd">确定添加</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { adminApi } from '@/api/index'

const loading = ref(false)
const adding = ref(false)
const showAddDialog = ref(false)
const kps = ref<any[]>([])
const allKPs = ref<any[]>([])
const chapterFilter = ref<number | null>(null)
const addFormRef = ref()

const chapterNames = [
  '数据信息知识', '数据采集编码', '人工智能', '信息社会',
  '信息系统', '物联网技术', '信息安全', '算法问题',
  'Python基础', 'Python库',
]

const chapterStats = computed(() => {
  return chapterNames.map((name, idx) => ({
    name,
    count: allKPs.value.filter(k => k.chapter === idx + 1).length,
  }))
})

const addForm = ref({
  code: '',
  name: '',
  chapter: null as number | null,
  chapter_name: '',
  description: '',
  difficulty: 3,
  content_html: '',
  prerequisites: [],
})

const addRules = {
  code: [{ required: true, message: '请输入编码', trigger: 'blur' }],
  name: [{ required: true, message: '请输入名称', trigger: 'blur' }],
  chapter: [{ required: true, message: '请选择考点', trigger: 'change' }],
  chapter_name: [{ required: true, message: '请输入考点名称', trigger: 'blur' }],
  description: [{ required: true, message: '请输入描述', trigger: 'blur' }],
}

onMounted(loadKPs)

async function loadKPs() {
  loading.value = true
  try {
    const res = await adminApi.getKnowledgePoints(chapterFilter.value || undefined)
    kps.value = res.knowledge_points || []
    if (!chapterFilter.value) allKPs.value = kps.value
  } catch {} finally {
    loading.value = false
  }
}

async function handleAdd() {
  const valid = await addFormRef.value?.validate().catch(() => false)
  if (!valid) return

  adding.value = true
  try {
    await adminApi.addKnowledgePoint(addForm.value)
    ElMessage.success('知识点添加成功')
    showAddDialog.value = false
    await loadKPs()
  } catch {} finally {
    adding.value = false
  }
}
</script>

<style scoped>
.knowledge-view { max-width: 1200px; }

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.page-title { font-size: 22px; font-weight: 700; }
.header-actions { display: flex; gap: 12px; }

.chapter-overview {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 10px;
  margin-bottom: 20px;
}

.chapter-badge {
  background: white;
  border-radius: 8px;
  padding: 12px;
  text-align: center;
  cursor: pointer;
  border: 2px solid transparent;
  box-shadow: var(--shadow);
  transition: all 0.2s;
}

.chapter-badge:hover { border-color: var(--primary); }
.chapter-badge.active { border-color: var(--primary); background: #ecf5ff; }

.ch-num {
  font-size: 20px;
  font-weight: 700;
  color: var(--primary);
  margin-bottom: 4px;
}

.ch-name { font-size: 12px; color: var(--text-primary); margin-bottom: 2px; }
.ch-count { font-size: 11px; color: var(--text-secondary); }

.card {
  background: white;
  border-radius: var(--radius);
  padding: 20px;
  box-shadow: var(--shadow);
  border: 1px solid var(--border);
}

.count-info { text-align: right; margin-top: 12px; font-size: 13px; color: var(--text-secondary); }

@media (max-width: 768px) {
  .chapter-overview { grid-template-columns: repeat(2, 1fr); }
}
</style>
