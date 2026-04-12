<template>
  <div class="logs-view">
    <div class="page-header">
      <h1 class="page-title">系统日志</h1>
      <div class="header-actions">
        <el-input
          v-model="searchAction"
          placeholder="搜索操作类型"
          clearable
          prefix-icon="Search"
          style="width: 200px"
          @clear="loadLogs"
          @keyup.enter="loadLogs"
        />
        <el-button type="primary" @click="loadLogs">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>

    <div class="card">
      <el-table :data="logs" v-loading="loading" border stripe>
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.status === 'success' ? 'success' : 'danger'" size="small">
              {{ row.status === 'success' ? '成功' : '失败' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="action" label="操作类型" min-width="140" />
        <el-table-column prop="resource" label="操作资源" min-width="120" />
        <el-table-column label="耗时" width="80">
          <template #default="{ row }">
            <span :style="{ color: row.latency_ms > 1000 ? '#F56C6C' : '#67C23A' }">
              {{ row.latency_ms }}ms
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="ip_address" label="IP地址" width="130" />
        <el-table-column label="时间" width="150">
          <template #default="{ row }">{{ row.created_at?.slice(0, 16)?.replace('T', ' ') }}</template>
        </el-table-column>
      </el-table>

      <div class="table-footer">
        <span class="total-info">共 {{ logs.length }} 条记录</span>
        <el-button size="small" :loading="loadingMore" @click="loadMore">加载更多</el-button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { adminApi } from '@/api/index'

const loading = ref(false)
const loadingMore = ref(false)
const logs = ref<any[]>([])
const searchAction = ref('')
const limit = ref(50)

onMounted(loadLogs)

async function loadLogs() {
  loading.value = true
  try {
    const res = await adminApi.getLogs({
      limit: limit.value,
      action: searchAction.value || undefined,
    })
    logs.value = res.logs || []
  } catch {} finally {
    loading.value = false
  }
}

async function loadMore() {
  limit.value += 50
  loadingMore.value = true
  await loadLogs()
  loadingMore.value = false
}
</script>

<style scoped>
.logs-view { max-width: 1400px; }

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.page-title { font-size: 22px; font-weight: 700; }
.header-actions { display: flex; gap: 12px; }

.card {
  background: white;
  border-radius: var(--radius);
  padding: 20px;
  box-shadow: var(--shadow);
  border: 1px solid var(--border);
}

.table-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 16px;
}

.total-info { font-size: 13px; color: var(--text-secondary); }
</style>
