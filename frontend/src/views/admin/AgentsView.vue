<template>
  <div class="agents-view">
    <div class="page-header">
      <h1 class="page-title">智能体配置</h1>
      <el-tag :type="ollamaConnected ? 'success' : 'danger'" size="large">
        {{ ollamaConnected ? '🦙 Ollama 在线' : '🦙 Ollama 离线' }}
      </el-tag>
    </div>

    <!-- 智能体卡片 -->
    <div class="agents-grid">
      <div v-for="agent in agents" :key="agent.name" class="agent-card">
        <div class="agent-header">
          <div class="agent-icon">{{ agent.icon }}</div>
          <div class="agent-info">
            <div class="agent-name">{{ agent.label }}</div>
            <div class="agent-role">{{ agent.description }}</div>
          </div>
          <el-switch
            v-model="agent.is_enabled"
            @change="saveConfig(agent)"
            :loading="agent._saving"
          />
        </div>

        <el-divider />

        <div class="config-form">
          <div class="config-item">
            <label>模型</label>
            <el-select
              v-model="agent.model_name"
              placeholder="选择模型"
              size="small"
              filterable
              style="width: 100%"
            >
              <el-option
                v-for="m in chatModels"
                :key="m.name"
                :label="`${m.name} (${m.size_gb}GB)`"
                :value="m.name"
              />
            </el-select>
          </div>
          <div class="config-item">
            <label>温度 ({{ agent.temperature }})</label>
            <el-slider
              v-model="agent.temperature"
              :min="0"
              :max="1"
              :step="0.1"
              size="small"
            />
          </div>
          <div class="config-item">
            <label>最大 Token</label>
            <el-input-number
              v-model="agent.max_tokens"
              :min="256"
              :max="8192"
              :step="256"
              size="small"
              style="width: 100%"
            />
          </div>
        </div>

        <el-button
          type="primary"
          size="small"
          style="width: 100%; margin-top: 12px"
          :loading="agent._saving"
          @click="saveConfig(agent)"
        >
          保存配置
        </el-button>
      </div>
    </div>

    <!-- Ollama 状态 -->
    <div class="card ollama-status">
      <h3 class="card-title">🦙 Ollama 服务状态</h3>
      <div class="ollama-info">
        <div class="info-row">
          <span class="info-label">服务地址</span>
          <span class="info-val">{{ ollamaStatus.base_url || '-' }}</span>
        </div>
        <div class="info-row">
          <span class="info-label">连接状态</span>
          <el-tag :type="ollamaConnected ? 'success' : 'danger'" size="small">
            {{ ollamaConnected ? '已连接' : '未连接' }}
          </el-tag>
        </div>
        <div class="info-row">
          <span class="info-label">可用模型</span>
          <span class="info-val">{{ ollamaStatus.model_count ?? 0 }} 个</span>
        </div>
        <div class="info-row">
          <span class="info-label">嵌入模型</span>
          <div style="display: flex; align-items: center; gap: 8px; flex: 1;">
            <el-select
              v-model="currentEmbedModel"
              placeholder="选择嵌入模型"
              size="small"
              filterable
              style="flex: 1"
            >
              <el-option
                v-for="m in embedModels"
                :key="m.name"
                :label="`${m.name} (${m.size_gb}GB)`"
                :value="m.name"
              />
            </el-select>
            <el-button
              type="primary"
              size="small"
              :loading="embedSaving"
              @click="saveEmbedModel"
            >
              保存
            </el-button>
          </div>
        </div>
      </div>
      <el-alert
        title="提示：保存智能体配置后立即生效（无需重启），模型切换会清除 LLM 缓存"
        type="info"
        :closable="false"
        style="margin-top: 12px"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { adminApi } from '@/api/index'

interface OllamaModel {
  name: string
  size_gb: number
  modified_at: string
  family: string
}

const ollamaConnected = ref(false)
const ollamaStatus = ref<any>({})
const chatModels = ref<OllamaModel[]>([])
const embedModels = ref<OllamaModel[]>([])
const currentEmbedModel = ref('')
const embedSaving = ref(false)

const agents = ref([
  {
    name: 'dispatch',
    icon: '🔀',
    label: '调度智能体',
    description: '统一入口，智能路由分发',
    is_enabled: true,
    model_name: 'qwen3.5:latest',
    temperature: 0.3,
    max_tokens: 512,
    _saving: false,
  },
  {
    name: 'learning',
    icon: '📚',
    label: '学习智能体',
    description: '个性化学习、路径规划、练习生成',
    is_enabled: true,
    model_name: 'qwen3.5:latest',
    temperature: 0.5,
    max_tokens: 2048,
    _saving: false,
  },
  {
    name: 'teaching',
    icon: '👨‍🏫',
    label: '教学智能体',
    description: '学情分析、作业管理、资源推荐',
    is_enabled: true,
    model_name: 'qwen3.5:latest',
    temperature: 0.4,
    max_tokens: 2048,
    _saving: false,
  },
  {
    name: 'system',
    icon: '⚙️',
    label: '系统管理智能体',
    description: '用户权限、系统监控、配置管理',
    is_enabled: true,
    model_name: 'qwen3.5:latest',
    temperature: 0.3,
    max_tokens: 2048,
    _saving: false,
  },
])

onMounted(async () => {
  // 并行加载配置和模型
  await Promise.all([loadAgentConfigs(), loadOllamaInfo()])
})

async function loadOllamaInfo() {
  try {
    const [status, models] = await Promise.all([
      adminApi.getOllamaStatus(),
      adminApi.getOllamaModels(),
    ])
    ollamaStatus.value = status
    ollamaConnected.value = status.connected
    currentEmbedModel.value = status.embed_model || ''
    chatModels.value = models.chat_models || []
    embedModels.value = models.embed_models || []
  } catch {
    ollamaConnected.value = false
  }
}

async function loadAgentConfigs() {
  try {
    const res = await adminApi.getAgentConfigs()
    const configs: any[] = res.configs || []
    agents.value.forEach(agent => {
      const config = configs.find((c: any) => c.agent_name === agent.name)
      if (config) {
        agent.model_name = config.model_name || agent.model_name
        agent.temperature = config.temperature ?? agent.temperature
        agent.max_tokens = config.max_tokens || agent.max_tokens
        agent.is_enabled = config.is_enabled ?? agent.is_enabled
      }
    })
  } catch {}
}

async function saveConfig(agent: any) {
  agent._saving = true
  try {
    await adminApi.updateAgentConfig(agent.name, {
      model_name: agent.model_name,
      temperature: agent.temperature,
      max_tokens: agent.max_tokens,
      is_enabled: agent.is_enabled,
    })
    ElMessage.success(`${agent.label}配置已保存`)
  } catch {
    ElMessage.error('保存失败')
  } finally {
    agent._saving = false
  }
}

async function saveEmbedModel() {
  embedSaving.value = true
  try {
    await adminApi.updateEmbedModel(currentEmbedModel.value)
    ElMessage.success('嵌入模型已更新')
  } catch {
    ElMessage.error('保存失败')
  } finally {
    embedSaving.value = false
  }
}
</script>

<style scoped>
.agents-view { max-width: 1200px; }

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.page-title { font-size: 22px; font-weight: 700; }

.agents-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 20px;
  margin-bottom: 24px;
}

.agent-card {
  background: white;
  border-radius: var(--radius);
  padding: 20px;
  box-shadow: var(--shadow);
  border: 1px solid var(--border);
}

.agent-header {
  display: flex;
  align-items: center;
  gap: 14px;
}

.agent-icon { font-size: 32px; }
.agent-info { flex: 1; }
.agent-name { font-size: 16px; font-weight: 600; color: var(--text-primary); }
.agent-role { font-size: 12px; color: var(--text-secondary); margin-top: 2px; }

.config-form { display: flex; flex-direction: column; gap: 12px; }

.config-item label {
  display: block;
  font-size: 12px;
  color: var(--text-secondary);
  margin-bottom: 4px;
}

.card {
  background: white;
  border-radius: var(--radius);
  padding: 20px;
  box-shadow: var(--shadow);
  border: 1px solid var(--border);
}

.card-title { font-size: 15px; font-weight: 600; margin-bottom: 16px; }

.ollama-info { display: flex; flex-direction: column; gap: 10px; }
.info-row { display: flex; align-items: center; gap: 16px; }
.info-label { width: 80px; font-size: 13px; color: var(--text-secondary); }
.info-val { font-size: 13px; color: var(--text-primary); }

@media (max-width: 768px) {
  .agents-grid { grid-template-columns: 1fr; }
}
</style>
