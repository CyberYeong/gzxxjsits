<template>
  <div class="code-lab-view">
    <div class="page-header">
      <div>
        <h2>🐍 Python 在线编程</h2>
        <p>在浏览器中运行 Python 代码，即时查看结果</p>
      </div>
      <div class="header-actions">
        <el-tag :type="pyodideReady ? 'success' : 'warning'" size="large">
          {{ pyodideReady ? '✅ 运行环境就绪' : '⏳ 环境加载中...' }}
        </el-tag>
      </div>
    </div>

    <div class="lab-container">
      <!-- 左侧：代码编辑器 -->
      <div class="editor-panel">
        <div class="panel-header">
          <span>📝 代码编辑器</span>
          <div class="editor-actions">
            <el-select v-model="currentExample" placeholder="示例代码" size="small" style="width: 180px" @change="loadExample">
              <el-option v-for="ex in examples" :key="ex.name" :label="ex.name" :value="ex.code" />
            </el-select>
            <el-button type="primary" :disabled="!pyodideReady || running" :loading="running" @click="runCode">
              ▶ 运行
            </el-button>
            <el-button @click="clearCode">清空</el-button>
          </div>
        </div>
        <div class="editor-wrap">
          <textarea
            ref="codeInput"
            v-model="code"
            class="code-textarea"
            spellcheck="false"
            placeholder="# 在这里编写 Python 代码&#10;print('Hello, World!')"
            @keydown.ctrl.enter.prevent="runCode"
          ></textarea>
        </div>
        <div class="editor-tip">
          <kbd>Ctrl</kbd> + <kbd>Enter</kbd> 运行代码
        </div>
      </div>

      <!-- 右侧：输出面板 -->
      <div class="output-panel">
        <div class="panel-header">
          <span>📤 运行结果</span>
          <el-button text size="small" @click="output = ''">清空输出</el-button>
        </div>
        <div class="output-wrap">
          <pre class="output-content" :class="{ 'has-error': hasError }">{{ output || '点击"运行"按钮查看输出...' }}</pre>
        </div>
        <div class="output-meta" v-if="executionTime">
          ⏱ 执行耗时: {{ executionTime }}ms
        </div>
      </div>
    </div>

    <!-- 快速知识点练习 -->
    <div class="quick-practice">
      <div class="section-header">
        <h3>🎯 考点9&10 练习</h3>
        <el-button text @click="$router.push('/student/chat?q=帮我出一道Python编程题')">更多题目 →</el-button>
      </div>
      <div class="practice-grid">
        <div
          v-for="task in practiceTasks"
          :key="task.title"
          class="practice-card"
          @click="loadTask(task)"
        >
          <div class="task-icon">{{ task.icon }}</div>
          <div class="task-title">{{ task.title }}</div>
          <div class="task-desc">{{ task.desc }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'

const code = ref(`# 欢迎使用 Python 在线编程！
# 试试运行这段代码，然后修改它

name = "曲靖农校"
print(f"你好，{name}！")

# 计算 1 到 100 的和
total = sum(range(1, 101))
print(f"1+2+...+100 = {total}")

# 列表推导式
squares = [x**2 for x in range(1, 11)]
print(f"1-10的平方: {squares}")
`)

const output = ref('')
const pyodideReady = ref(false)
const running = ref(false)
const hasError = ref(false)
const executionTime = ref<number | null>(null)
const currentExample = ref('')
let pyodide: any = null

const examples = [
  {
    name: '🟢 入门：Hello World',
    code: `# Python 基础入门
print("Hello, World!")
print("欢迎来到Python在线编程！")

# 变量与数据类型
name = "张三"
age = 17
score = 95.5
print(f"姓名: {name}, 年龄: {age}, 成绩: {score}")
print(f"数据类型: {type(name)}, {type(age)}, {type(score)}")
`,
  },
  {
    name: '🔵 进阶：列表与循环',
    code: `# 列表操作
fruits = ["苹果", "香蕉", "橙子", "葡萄"]
print("水果列表:", fruits)
print("第一个:", fruits[0])
print("最后一个:", fruits[-1])

# 添加和删除
fruits.append("西瓜")
print("添加后:", fruits)

fruits.remove("香蕉")
print("删除后:", fruits)

# 列表推导式
numbers = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
even = [n for n in numbers if n % 2 == 0]
print(f"偶数: {even}")

squares = {n: n**2 for n in range(1, 6)}
print(f"平方字典: {squares}")
`,
  },
  {
    name: '🟡 函数与算法',
    code: `# 定义函数
def is_prime(n):
    """判断素数"""
    if n < 2:
        return False
    for i in range(2, int(n**0.5) + 1):
        if n % i == 0:
            return False
    return True

# 找出1-50之间的素数
primes = [n for n in range(1, 51) if is_prime(n)]
print(f"1-50的素数: {primes}")
print(f"共 {len(primes)} 个素数")

# 冒泡排序
def bubble_sort(arr):
    n = len(arr)
    for i in range(n):
        for j in range(0, n-i-1):
            if arr[j] > arr[j+1]:
                arr[j], arr[j+1] = arr[j+1], arr[j]
    return arr

import random
data = random.sample(range(1, 20), 8)
print(f"排序前: {data}")
print(f"排序后: {bubble_sort(data.copy())}")
`,
  },
  {
    name: '🔴 数据处理：pandas风格',
    code: `# 使用纯Python模拟数据分析
# (Pyodide不支持pandas，但可以用内置库)

import json

# 学生成绩数据
students = [
    {"name": "张三", "math": 85, "python": 92, "english": 78},
    {"name": "李四", "math": 90, "python": 88, "english": 85},
    {"name": "王五", "math": 72, "python": 95, "english": 80},
    {"name": "赵六", "math": 88, "python": 76, "english": 92},
]

# 计算每个学生的总分和平均分
for s in students:
    s["total"] = s["math"] + s["python"] + s["english"]
    s["avg"] = round(s["total"] / 3, 1)

# 按总分排序
ranked = sorted(students, key=lambda x: x["total"], reverse=True)
print("📊 成绩排名:")
print("-" * 45)
print(f"{'排名':<4} {'姓名':<6} {'数学':<6} {'Python':<8} {'英语':<6} {'总分':<6} {'均分'}")
print("-" * 45)
for i, s in enumerate(ranked, 1):
    print(f"{i:<4} {s['name']:<6} {s['math']:<6} {s['python']:<8} {s['english']:<6} {s['total']:<6} {s['avg']}")

# 科目平均分
math_avg = sum(s["math"] for s in students) / len(students)
python_avg = sum(s["python"] for s in students) / len(students)
english_avg = sum(s["english"] for s in students) / len(students)
print(f"\\n科目平均: 数学={math_avg:.1f} Python={python_avg:.1f} 英语={english_avg:.1f}")
`,
  },
]

const practiceTasks = [
  {
    icon: '🔢',
    title: '二进制转换',
    desc: '编写程序实现十进制与二进制互转',
    code: `# 练习：十进制与二进制转换
def dec_to_bin(n):
    """十进制转二进制"""
    return bin(n)[2:]

def bin_to_dec(b):
    """二进制转十进制"""
    return int(b, 2)

# 测试
for num in [5, 10, 25, 100, 255]:
    binary = dec_to_bin(num)
    back = bin_to_dec(binary)
    print(f"{num} → {binary} → {back} ✓" if back == num else f"{num} → {binary} → {back} ✗")`,
  },
  {
    icon: '🔄',
    title: '排序算法',
    desc: '实现冒泡排序和选择排序',
    code: `# 练习：实现排序算法
import random

def bubble_sort(arr):
    """冒泡排序"""
    a = arr.copy()
    n = len(a)
    for i in range(n):
        for j in range(n - i - 1):
            if a[j] > a[j+1]:
                a[j], a[j+1] = a[j+1], a[j]
    return a

def selection_sort(arr):
    """选择排序"""
    a = arr.copy()
    for i in range(len(a)):
        min_idx = i
        for j in range(i+1, len(a)):
            if a[j] < a[min_idx]:
                min_idx = j
        a[i], a[min_idx] = a[min_idx], a[i]
    return a

data = random.sample(range(1, 50), 10)
print(f"原始数据: {data}")
print(f"冒泡排序: {bubble_sort(data)}")
print(f"选择排序: {selection_sort(data)}")`,
  },
  {
    icon: '📝',
    title: '字符串处理',
    desc: '统计字符频率、回文判断',
    code: `# 练习：字符串处理
def char_frequency(text):
    """统计字符频率"""
    freq = {}
    for ch in text:
        if ch.isalpha():
            ch = ch.lower()
            freq[ch] = freq.get(ch, 0) + 1
    return dict(sorted(freq.items(), key=lambda x: -x[1]))

def is_palindrome(text):
    """判断回文"""
    clean = ''.join(c.lower() for c in text if c.isalnum())
    return clean == clean[::-1]

text = "A man a plan a canal Panama"
print(f"文本: {text}")
print(f"字符频率: {char_frequency(text)}")
print(f"是否回文: {is_palindrome(text)}")

text2 = "Hello World"
print(f"\\n文本: {text2}")
print(f"字符频率: {char_frequency(text2)}")
print(f"是否回文: {is_palindrome(text2)}")`,
  },
  {
    icon: '📊',
    title: '数据分析',
    desc: '计算统计量：均值、中位数、标准差',
    code: `# 练习：基础统计分析
import math

def mean(data):
    return sum(data) / len(data)

def median(data):
    s = sorted(data)
    n = len(s)
    if n % 2 == 1:
        return s[n // 2]
    return (s[n // 2 - 1] + s[n // 2]) / 2

def stdev(data):
    m = mean(data)
    variance = sum((x - m) ** 2 for x in data) / len(data)
    return math.sqrt(variance)

import random
scores = [random.randint(40, 100) for _ in range(20)]
print(f"成绩: {scores}")
print(f"平均分: {mean(scores):.1f}")
print(f"中位数: {median(scores):.1f}")
print(f"标准差: {stdev(scores):.1f}")
print(f"最高分: {max(scores)}")
print(f"最低分: {min(scores)}")`,
  },
]

function loadExample(codeText: string) {
  code.value = codeText
}

function loadTask(task: typeof practiceTasks[0]) {
  code.value = task.code
}

function clearCode() {
  code.value = ''
  output.value = ''
  executionTime.value = null
  hasError.value = false
}

async function runCode() {
  if (!pyodideReady.value || running.value) return
  running.value = true
  hasError.value = false
  output.value = ''
  const startTime = Date.now()

  try {
    // 重定向 stdout
    pyodide.runPython(`
import sys, io
sys.stdout = io.StringIO()
sys.stderr = io.StringIO()
`)
    // 运行用户代码
    await pyodide.runPythonAsync(code.value)
    // 获取输出
    const stdout = pyodide.runPython('sys.stdout.getvalue()')
    const stderr = pyodide.runPython('sys.stderr.getvalue()')
    output.value = stdout + (stderr ? '\n' + stderr : '')
    if (!output.value.trim()) {
      output.value = '（代码已执行，无输出内容）'
    }
  } catch (err: any) {
    hasError.value = true
    output.value = err.message || String(err)
  } finally {
    executionTime.value = Date.now() - startTime
    running.value = false
  }
}

async function initPyodide() {
  try {
    // @ts-ignore - Pyodide is loaded from CDN
    pyodide = await window.loadPyodide({
      indexURL: 'https://cdn.jsdelivr.net/pyodide/v0.25.1/full/',
    })
    pyodideReady.value = true
    ElMessage.success('Python 运行环境加载完成！')
  } catch (err) {
    console.error('Pyodide 加载失败:', err)
    ElMessage.warning('Python 环境加载失败，请刷新页面重试')
  }
}

onMounted(() => {
  // 动态加载 Pyodide 脚本
  if (!(window as any).loadPyodide) {
    const script = document.createElement('script')
    script.src = 'https://cdn.jsdelivr.net/pyodide/v0.25.1/full/pyodide.js'
    script.onload = () => initPyodide()
    script.onerror = () => {
      ElMessage.error('无法加载 Pyodide，请检查网络连接')
    }
    document.head.appendChild(script)
  } else {
    initPyodide()
  }
})
</script>

<style scoped>
.code-lab-view {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.page-header h2 { font-size: 22px; font-weight: 700; }
.page-header p { color: var(--text-secondary); font-size: 13px; margin-top: 4px; }

.lab-container {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  min-height: 420px;
}

.editor-panel, .output-panel {
  background: white;
  border-radius: 12px;
  box-shadow: var(--shadow);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border-bottom: 1px solid var(--border);
  font-size: 14px;
  font-weight: 600;
}

.editor-actions {
  display: flex;
  gap: 8px;
  align-items: center;
}

.editor-wrap {
  flex: 1;
  padding: 0;
}

.code-textarea {
  width: 100%;
  height: 100%;
  min-height: 340px;
  padding: 16px;
  border: none;
  outline: none;
  resize: none;
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: 14px;
  line-height: 1.6;
  background: #1e1e2e;
  color: #cdd6f4;
  tab-size: 4;
}

.code-textarea::placeholder {
  color: #6c7086;
}

.editor-tip {
  padding: 8px 16px;
  font-size: 11px;
  color: #909399;
  border-top: 1px solid var(--border);
}

kbd {
  background: #f4f4f5;
  border: 1px solid #dcdfe6;
  border-radius: 3px;
  padding: 1px 4px;
  font-size: 11px;
}

.output-wrap {
  flex: 1;
  padding: 0;
}

.output-content {
  padding: 16px;
  margin: 0;
  min-height: 340px;
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: 13px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
  background: #1e1e2e;
  color: #cdd6f4;
  overflow-y: auto;
}

.output-content.has-error {
  color: #f38ba8;
}

.output-meta {
  padding: 8px 16px;
  font-size: 12px;
  color: #909399;
  border-top: 1px solid var(--border);
}

.quick-practice {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: var(--shadow);
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.section-header h3 { font-size: 16px; font-weight: 600; }

.practice-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 14px;
}

.practice-card {
  padding: 16px;
  border: 2px solid var(--border);
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s;
  text-align: center;
}

.practice-card:hover {
  border-color: var(--primary);
  background: #f0f7ff;
  transform: translateY(-2px);
}

.task-icon { font-size: 28px; margin-bottom: 8px; }
.task-title { font-size: 14px; font-weight: 600; color: var(--text-primary); margin-bottom: 4px; }
.task-desc { font-size: 12px; color: var(--text-secondary); }

@media (max-width: 900px) {
  .lab-container {
    grid-template-columns: 1fr;
  }
  .code-textarea, .output-content {
    min-height: 220px;
  }
}
</style>
