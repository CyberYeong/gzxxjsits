<template>
  <div class="chat-view">
    <!-- 头部 -->
    <div class="chat-header">
      <div class="header-info">
        <div class="agent-avatar">👨‍🏫</div>
        <div>
          <div class="agent-name">AI教学助手</div>
          <div class="agent-status">
            <span class="status-dot"></span>
            在线 · {{ currentAgent }}
          </div>
        </div>
      </div>
      <div class="header-actions">
        <el-button text size="small" @click="clearChat">
          <el-icon><Delete /></el-icon> 清空对话
        </el-button>
        <el-button text size="small" @click="showHistory = !showHistory">
          <el-icon><Clock /></el-icon> 历史
        </el-button>
      </div>
    </div>

    <div class="chat-body">
      <!-- 左侧：对话区 -->
      <div class="chat-main">
        <div ref="messagesRef" class="messages-list">
          <!-- 欢迎消息 -->
          <div class="welcome-card" v-if="messages.length === 0">
            <div class="welcome-icon">👨‍🏫</div>
            <h3>你好！我是AI教学助手</h3>
            <p>我可以帮你进行教学分析和管理：</p>
            <div class="quick-topics">
              <div
                v-for="topic in quickTopics"
                :key="topic"
                class="topic-chip"
                @click="sendQuickMessage(topic)"
              >
                {{ topic }}
              </div>
            </div>
          </div>

          <!-- 消息 -->
          <div
            v-for="msg in messages"
            :key="msg.id"
            class="message-row"
            :class="msg.role"
          >
            <div class="msg-avatar" v-if="msg.role === 'assistant'">👨‍🏫</div>
            <div class="message-wrap">
              <div class="chat-bubble" :class="msg.role" v-html="renderMarkdown(msg.content)"></div>
              <div class="msg-meta">
                <span class="msg-agent" v-if="msg.agent && msg.role === 'assistant'">
                  {{ agentLabels[msg.agent] || msg.agent }}
                </span>
                <span class="msg-time">{{ formatTime(msg.time) }}</span>
              </div>
            </div>
            <div class="msg-avatar user-avatar" v-if="msg.role === 'user'">
              {{ userInitial }}
            </div>
          </div>

          <!-- 思考中 -->
          <div class="message-row assistant" v-if="thinking">
            <div class="msg-avatar">👨‍🏫</div>
            <div class="thinking-bubble">
              <span></span><span></span><span></span>
            </div>
          </div>
        </div>

        <!-- 输入区 -->
        <div class="input-area">
          <div class="input-wrap">
            <el-input
              v-model="inputText"
              type="textarea"
              :rows="2"
              placeholder="向AI教学助手提问，如：分析我的班级学情 / 推荐算法考点的教学资源..."
              :disabled="thinking"
              @keydown.enter.exact.prevent="sendMessage"
              resize="none"
              class="chat-input"
            />
            <el-button
              type="primary"
              :disabled="!inputText.trim() || thinking"
              :loading="thinking"
              class="send-btn"
              @click="sendMessage"
            >
              <el-icon v-if="!thinking"><Promotion /></el-icon>
            </el-button>
          </div>
          <div class="input-tip">
            按 <kbd>Enter</kbd> 发送 · <kbd>Shift+Enter</kbd> 换行
          </div>
        </div>
      </div>

      <!-- 右侧：历史会话 -->
      <transition name="slide">
        <div class="history-panel" v-if="showHistory">
          <div class="panel-title">历史对话</div>
          <div class="sessions-list">
            <div
              v-for="session in sessions"
              :key="session.session_id"
              class="session-item"
              :class="{ active: session.session_id === currentSessionId }"
              @click="loadSession(session.session_id)"
            >
              <el-icon><ChatLineRound /></el-icon>
              <div class="session-info">
                <div class="session-id">{{ session.session_id.slice(-8) }}</div>
                <div class="session-meta">{{ session.msg_count }} 条消息</div>
              </div>
            </div>
          </div>
        </div>
      </transition>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { chatApi } from '@/api/index'
import { marked } from 'marked'

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  agent?: string
  time: Date
}

const route = useRoute()
const authStore = useAuthStore()
const user = authStore.user
const userInitial = user?.real_name?.[0] || 'T'

const messages = ref<Message[]>([])
const inputText = ref('')
const thinking = ref(false)
const currentAgent = ref('教学智能体')
const currentSessionId = ref<string>()
const messagesRef = ref<HTMLElement>()
const showHistory = ref(false)
const sessions = ref<any[]>([])

const agentLabels: Record<string, string> = {
  dispatch: '调度智能体',
  learning: '📚 学习智能体',
  teaching: '👨‍🏫 教学智能体',
  system: '⚙️ 系统智能体',
}

const quickTopics = [
  '分析我的班级学情',
  '生成班级学情报告',
  '推荐算法考点的教学资源',
  '帮我批改作业',
  '如何提高学生的Python成绩',
  '信息社会考点教学建议',
]

function renderMarkdown(content: string): string {
  try {
    return marked.parse(content) as string
  } catch {
    return content
  }
}

function formatTime(date: Date): string {
  return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
}

async function scrollToBottom() {
  await nextTick()
  if (messagesRef.value) {
    messagesRef.value.scrollTop = messagesRef.value.scrollHeight
  }
}

async function sendMessage() {
  const content = inputText.value.trim()
  if (!content || thinking.value) return

  messages.value.push({
    id: Date.now().toString(),
    role: 'user',
    content,
    time: new Date(),
  })
  inputText.value = ''
  thinking.value = true
  await scrollToBottom()

  const assistantMsgId = (Date.now() + 1).toString()
  messages.value.push({
    id: assistantMsgId,
    role: 'assistant',
    content: '',
    agent: '',
    time: new Date(),
  })
  const assistantIdx = messages.value.length - 1

  try {
    await chatApi.stream(
      { content, session_id: currentSessionId.value },
      {
        onMeta: (meta) => {
          currentSessionId.value = meta.session_id
          currentAgent.value = agentLabels[meta.agent] || meta.agent
          messages.value[assistantIdx].agent = meta.agent
        },
        onToken: (token) => {
          messages.value[assistantIdx].content += token
          scrollToBottom()
        },
        onDone: () => {
          thinking.value = false
          scrollToBottom()
        },
        onError: (error) => {
          if (!messages.value[assistantIdx].content) {
            messages.value[assistantIdx].content = '抱歉，AI服务暂时不可用，请确保 Ollama 服务已启动。'
          }
          thinking.value = false
          scrollToBottom()
        },
      }
    )
  } catch {
    if (!messages.value[assistantIdx].content) {
      messages.value[assistantIdx].content = '抱歉，AI服务暂时不可用，请稍后重试。'
    }
    thinking.value = false
    await scrollToBottom()
  }
}

function sendQuickMessage(topic: string) {
  inputText.value = topic
  sendMessage()
}

function clearChat() {
  messages.value = []
  currentSessionId.value = undefined
}

async function loadSessions() {
  try {
    const res = await chatApi.getSessions() as any
    sessions.value = res.sessions || []
  } catch {}
}

async function loadSession(sessionId: string) {
  currentSessionId.value = sessionId
  showHistory.value = false
  try {
    const res = await chatApi.getHistory(sessionId) as any
    messages.value = (res.messages || []).map((m: any) => ({
      id: m.id.toString(),
      role: m.role,
      content: m.content,
      agent: m.agent_type,
      time: new Date(m.created_at),
    }))
    await scrollToBottom()
  } catch {}
}

onMounted(() => {
  loadSessions()
  const q = route.query.q as string
  if (q) {
    inputText.value = q
    nextTick(() => sendMessage())
  }
})
</script>

<style scoped>
.chat-view {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 48px);
  background: white;
  border-radius: 12px;
  box-shadow: var(--shadow);
  overflow: hidden;
}

.chat-header {
  padding: 16px 20px;
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: white;
}

.header-info { display: flex; align-items: center; gap: 12px; }
.agent-avatar { font-size: 36px; }
.agent-name { font-size: 16px; font-weight: 600; color: var(--text-primary); }
.agent-status { display: flex; align-items: center; gap: 6px; font-size: 12px; color: var(--text-secondary); }
.status-dot { width: 8px; height: 8px; background: var(--success); border-radius: 50%; animation: pulse 2s infinite; }
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.4; } }

.chat-body { flex: 1; display: flex; overflow: hidden; }
.chat-main { flex: 1; display: flex; flex-direction: column; overflow: hidden; }
.messages-list { flex: 1; overflow-y: auto; padding: 20px; display: flex; flex-direction: column; gap: 16px; }

.welcome-card { text-align: center; padding: 40px 20px; color: var(--text-secondary); }
.welcome-icon { font-size: 60px; margin-bottom: 16px; }
.welcome-card h3 { font-size: 18px; color: var(--text-primary); margin-bottom: 8px; }
.welcome-card p { margin-bottom: 16px; }
.quick-topics { display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; }
.topic-chip {
  padding: 6px 14px; background: #f0f7ff; border: 1px solid #bde0ff;
  border-radius: 20px; font-size: 13px; color: var(--primary);
  cursor: pointer; transition: var(--transition);
}
.topic-chip:hover { background: var(--primary); color: white; border-color: var(--primary); transform: translateY(-1px); }

.message-row { display: flex; align-items: flex-end; gap: 8px; animation: fadeInUp 0.3s ease; }
.message-row.user { flex-direction: row-reverse; }
.msg-avatar { font-size: 24px; flex-shrink: 0; width: 36px; height: 36px; display: flex; align-items: center; justify-content: center; }
.user-avatar { background: #E6A23C; color: white; border-radius: 50%; font-size: 14px; font-weight: 600; }
.message-wrap { max-width: 75%; display: flex; flex-direction: column; }
.user .message-wrap { align-items: flex-end; }
.chat-bubble { padding: 12px 16px; border-radius: 16px; line-height: 1.7; font-size: 14px; word-break: break-word; }
.chat-bubble.user { background: linear-gradient(135deg, #E6A23C, #f5c563); color: white; border-bottom-right-radius: 4px; }
.chat-bubble.assistant { background: #f5f7fa; color: var(--text-primary); border-bottom-left-radius: 4px; border: 1px solid var(--border); }

.chat-bubble :deep(p) { margin: 0 0 8px; }
.chat-bubble :deep(p:last-child) { margin-bottom: 0; }
.chat-bubble :deep(code) { background: rgba(0,0,0,0.08); padding: 2px 6px; border-radius: 4px; font-family: monospace; font-size: 13px; }
.chat-bubble :deep(pre) { background: #1e1e2e; color: #cdd6f4; padding: 12px; border-radius: 8px; overflow-x: auto; margin: 8px 0; font-size: 13px; }
.chat-bubble :deep(ul), .chat-bubble :deep(ol) { padding-left: 20px; margin: 4px 0; }
.chat-bubble :deep(li) { margin: 2px 0; }
.chat-bubble :deep(strong) { font-weight: 600; }

.msg-meta { display: flex; align-items: center; gap: 6px; margin-top: 4px; padding: 0 4px; }
.msg-agent { font-size: 11px; color: #E6A23C; background: #fdf6ec; padding: 1px 6px; border-radius: 10px; }
.msg-time { font-size: 11px; color: #c0c4cc; }

.thinking-bubble {
  background: #f5f7fa; border: 1px solid var(--border); padding: 16px 20px;
  border-radius: 16px; border-bottom-left-radius: 4px; display: flex; gap: 4px; align-items: center;
}
.thinking-bubble span { width: 8px; height: 8px; background: #c0c4cc; border-radius: 50%; animation: bounce 1.4s infinite ease-in-out; }
.thinking-bubble span:nth-child(1) { animation-delay: 0s; }
.thinking-bubble span:nth-child(2) { animation-delay: 0.2s; }
.thinking-bubble span:nth-child(3) { animation-delay: 0.4s; }
@keyframes bounce { 0%, 60%, 100% { transform: translateY(0); } 30% { transform: translateY(-8px); } }
@keyframes fadeInUp { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }

.input-area { padding: 12px 20px 16px; border-top: 1px solid var(--border); background: white; }
.input-wrap { display: flex; gap: 10px; align-items: flex-end; }
.chat-input :deep(.el-textarea__inner) { border-radius: 12px; padding: 10px 14px; font-size: 14px; line-height: 1.6; border: 2px solid var(--border); transition: border-color 0.2s; }
.chat-input :deep(.el-textarea__inner:focus) { border-color: #E6A23C; }
.send-btn { height: 66px !important; width: 52px; border-radius: 12px !important; flex-shrink: 0; font-size: 20px; }
.input-tip { margin-top: 6px; font-size: 11px; color: #c0c4cc; }
kbd { background: #f4f4f5; border: 1px solid #dcdfe6; border-radius: 3px; padding: 1px 4px; font-size: 11px; }

.history-panel { width: 240px; border-left: 1px solid var(--border); display: flex; flex-direction: column; background: #fafafa; }
.panel-title { padding: 14px 16px; font-weight: 600; font-size: 14px; border-bottom: 1px solid var(--border); color: var(--text-primary); }
.sessions-list { flex: 1; overflow-y: auto; padding: 8px; }
.session-item { display: flex; align-items: center; gap: 8px; padding: 10px 12px; border-radius: 8px; cursor: pointer; transition: background 0.2s; }
.session-item:hover { background: #fdf6ec; }
.session-item.active { background: #E6A23C; color: white; }
.session-info { min-width: 0; }
.session-id { font-size: 13px; font-weight: 500; }
.session-meta { font-size: 11px; opacity: 0.6; }

.slide-enter-active, .slide-leave-active { transition: width 0.3s ease, opacity 0.3s; }
.slide-enter-from, .slide-leave-to { width: 0; opacity: 0; }
</style>
