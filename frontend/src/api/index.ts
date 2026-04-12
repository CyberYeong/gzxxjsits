import http from './http'

/**
 * SSE 流式对话 —— 使用 fetch + ReadableStream 逐事件读取
 * @param data 请求参数
 * @param onMeta  收到 meta 事件回调
 * @param onToken 收到 token 事件回调
 * @param onDone  收到 done 事件回调
 * @param onError 收到 error 事件回调
 */
export async function chatStream(data: {
  content: string
  session_id?: string
}, callbacks: {
  onMeta?: (meta: { session_id: string; agent: string; routing: any }) => void
  onToken?: (content: string) => void
  onDone?: (data: { session_id: string }) => void
  onError?: (error: { message: string }) => void
}) {
  const token = localStorage.getItem('token')
  const res = await fetch('/api/chat/stream', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(data),
  })

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: '请求失败' }))
    callbacks.onError?.({ message: err.detail || '请求失败' })
    return
  }

  const reader = res.body?.getReader()
  if (!reader) {
    callbacks.onError?.({ message: '无法读取流' })
    return
  }

  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break

    buffer += decoder.decode(value, { stream: true })

    // 按双换行分割 SSE 事件
    const parts = buffer.split('\n\n')
    buffer = parts.pop() || ''

    for (const part of parts) {
      let eventType = ''
      let eventData = ''
      for (const line of part.split('\n')) {
        if (line.startsWith('event: ')) eventType = line.slice(7)
        else if (line.startsWith('data: ')) eventData = line.slice(6)
      }

      if (!eventType || !eventData) continue

      try {
        const parsed = JSON.parse(eventData)
        if (eventType === 'meta') callbacks.onMeta?.(parsed)
        else if (eventType === 'token') callbacks.onToken?.(parsed.content)
        else if (eventType === 'done') callbacks.onDone?.(parsed)
        else if (eventType === 'error') callbacks.onError?.(parsed)
      } catch {
        // 忽略解析失败的行
      }
    }
  }
}

export const chatApi = {
  send: (data: { content: string; session_id?: string }) =>
    http.post('/chat/send', data),
  /** SSE 流式发送（推荐使用） */
  stream: chatStream,
  getHistory: (sessionId?: string, limit = 50) =>
    http.get('/chat/history', { params: { session_id: sessionId, limit } }),
  getSessions: (limit = 20) =>
    http.get('/chat/sessions', { params: { limit } }),
}

export const learningApi = {
  getPath: () => http.get('/learning/path'),
  getProfile: () => http.get('/learning/profile'),
  getMap: () => http.get('/learning/map'),
  getChapters: () => http.get('/learning/chapters'),
  getChapterDetail: (chapterNum: number) =>
    http.get(`/learning/chapter/${chapterNum}`),
  startPractice: (data: {
    chapter: number
    difficulty?: number
    question_count?: number
  }) => http.post('/learning/practice/start', data),
  submitAnswer: (data: {
    session_id: number
    question_id: number
    answer: string
    time_spent_seconds?: number
  }) => http.post('/learning/practice/submit', data),
  getProgress: () => http.get('/learning/progress'),
  // 学生端作业
  getAssignments: () => http.get('/learning/assignments'),
  getAssignmentDetail: (id: number) => http.get(`/learning/assignments/${id}`),
  submitAssignment: (data: { assignment_id: number; answers: Record<string, string> }) =>
    http.post('/learning/assignments/submit', data),
  // 学生端班级（只读）
  getMyClasses: () => http.get('/learning/classes'),
  // 模拟考试
  startExam: (data: { total_questions: number; time_limit_minutes: number }) =>
    http.post('/learning/exam/start', data),
  submitExam: (data: { session_id: number; answers: Record<string, string> }) =>
    http.post('/learning/exam/submit', data),
  getExamHistory: () => http.get('/learning/exam/history'),
  // 错题本
  getWrongQuestions: (params?: { chapter?: number; page?: number; page_size?: number }) =>
    http.get('/learning/wrong-questions', { params }),
  getWrongQuestionStats: () => http.get('/learning/wrong-questions/stats'),
}

export const teachingApi = {
  getClasses: () => http.get('/teaching/classes'),
  createClass: (data: { name: string; description?: string }) =>
    http.post('/teaching/classes', data),
  updateClass: (classId: number, data: { name?: string; description?: string }) =>
    http.put(`/teaching/classes/${classId}`, data),
  deleteClass: (classId: number) =>
    http.delete(`/teaching/classes/${classId}`),
  getClassAnalytics: (classId: number) =>
    http.get(`/teaching/classes/${classId}/analytics`),
  // 班级成员管理
  getClassMembers: (classId: number) =>
    http.get(`/teaching/classes/${classId}/members`),
  addClassMembers: (classId: number, studentIds: number[]) =>
    http.post(`/teaching/classes/${classId}/members`, { student_ids: studentIds }),
  removeClassMember: (classId: number, memberId: number) =>
    http.delete(`/teaching/classes/${classId}/members/${memberId}`),
  searchStudents: (keyword: string, classId?: number) =>
    http.get('/teaching/students/search', { params: { keyword, class_id: classId } }),
  // 学生 CRUD
  getStudents: (params?: { keyword?: string; page?: number; page_size?: number }) =>
    http.get('/teaching/students', { params }),
  createStudent: (data: { username: string; real_name?: string; email?: string; password?: string }) =>
    http.post('/teaching/students', data),
  updateStudent: (studentId: number, data: { real_name?: string; email?: string; password?: string; is_active?: boolean }) =>
    http.put(`/teaching/students/${studentId}`, data),
  deleteStudent: (studentId: number) =>
    http.delete(`/teaching/students/${studentId}`),
  // 学生分配班级
  assignStudentToClasses: (studentId: number, classIds: number[]) =>
    http.post(`/teaching/students/${studentId}/assign`, { class_ids: classIds }),
  getStudentClasses: (studentId: number) =>
    http.get(`/teaching/students/${studentId}/classes`),
  // 作业管理
  getAssignments: () => http.get('/teaching/assignments'),
  createAssignment: (data: any) => http.post('/teaching/assignments', data),
  getSubmissions: (assignmentId: number) =>
    http.get(`/teaching/assignments/${assignmentId}/submissions`),
}

export const adminApi = {
  getUsers: (params?: any) => http.get('/admin/users', { params }),
  getUserDetail: (userId: number) => http.get(`/admin/users/${userId}`),
  createUser: (data: any) => http.post('/admin/users', data),
  updateUser: (userId: number, data: any) =>
    http.put(`/admin/users/${userId}`, data),
  deleteUser: (userId: number) =>
    http.delete(`/admin/users/${userId}`),
  resetPassword: (userId: number) =>
    http.post(`/admin/users/${userId}/reset-password`),
  getStats: () => http.get('/admin/stats'),
  getLogs: (params?: any) => http.get('/admin/logs', { params }),
  getKnowledgePoints: (chapter?: number) =>
    http.get('/admin/knowledge-points', { params: { chapter } }),
  addKnowledgePoint: (data: any) => http.post('/admin/knowledge-points', data),
  getAgentConfigs: () => http.get('/admin/agents/config'),
  updateAgentConfig: (agentName: string, data: any) =>
    http.patch(`/admin/agents/config/${agentName}`, data),
  getOllamaStatus: () => http.get('/admin/ollama/status'),
  getOllamaModels: () => http.get('/admin/ollama/models'),
  updateEmbedModel: (embedModel: string) =>
    http.put('/admin/ollama/embed-model', { embed_model: embedModel }),
  // 班级成员管理
  getClasses: () => http.get('/admin/classes'),
  getClassMembers: (classId: number) => http.get(`/admin/classes/${classId}/members`),
  addClassMembers: (classId: number, studentIds: number[]) =>
    http.post(`/admin/classes/${classId}/members`, { student_ids: studentIds }),
  removeClassMember: (classId: number, memberId: number) =>
    http.delete(`/admin/classes/${classId}/members/${memberId}`),
  getUnassignedStudents: (params?: { class_id?: number; keyword?: string }) =>
    http.get('/admin/students/unassigned', { params }),
}
