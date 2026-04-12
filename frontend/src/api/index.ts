import http from './http'

export const chatApi = {
  send: (data: { content: string; session_id?: string }) =>
    http.post('/chat/send', data),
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
