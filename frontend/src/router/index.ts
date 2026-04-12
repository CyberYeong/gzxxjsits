import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/auth/LoginView.vue'),
    meta: { requiresAuth: false },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/auth/RegisterView.vue'),
    meta: { requiresAuth: false },
  },
  // 学生端
  {
    path: '/student',
    component: () => import('@/views/layouts/StudentLayout.vue'),
    meta: { requiresAuth: true, role: 'student' },
    children: [
      { path: '', redirect: '/student/dashboard' },
      { path: 'dashboard', name: 'StudentDashboard', component: () => import('@/views/student/DashboardView.vue') },
      { path: 'chat', name: 'StudentChat', component: () => import('@/views/student/ChatView.vue') },
      { path: 'chapters', name: 'StudentChapters', component: () => import('@/views/student/ChaptersView.vue') },
      { path: 'practice', name: 'StudentPractice', component: () => import('@/views/student/PracticeView.vue') },
      { path: 'progress', name: 'StudentProgress', component: () => import('@/views/student/ProgressView.vue') },
      { path: 'path', name: 'StudentPath', component: () => import('@/views/student/LearningPathView.vue') },
      { path: 'assignments', name: 'StudentAssignments', component: () => import('@/views/student/AssignmentsView.vue') },
      { path: 'classes', name: 'StudentClasses', component: () => import('@/views/student/ClassesView.vue') },
      { path: 'codelab', name: 'StudentCodeLab', component: () => import('@/views/student/CodeLabView.vue') },
      { path: 'exam', name: 'StudentExam', component: () => import('@/views/student/ExamView.vue') },
      { path: 'exam/history', name: 'StudentExamHistory', component: () => import('@/views/student/ExamView.vue') },
      { path: 'wrong', name: 'StudentWrongQuestions', component: () => import('@/views/student/WrongQuestionsView.vue') },
    ],
  },
  // 教师端
  {
    path: '/teacher',
    component: () => import('@/views/layouts/TeacherLayout.vue'),
    meta: { requiresAuth: true, role: 'teacher' },
    children: [
      { path: '', redirect: '/teacher/dashboard' },
      { path: 'dashboard', name: 'TeacherDashboard', component: () => import('@/views/teacher/DashboardView.vue') },
      { path: 'classes', name: 'TeacherClasses', component: () => import('@/views/teacher/ClassesView.vue') },
      { path: 'analytics', name: 'TeacherAnalytics', component: () => import('@/views/teacher/AnalyticsView.vue') },
      { path: 'assignments', name: 'TeacherAssignments', component: () => import('@/views/teacher/AssignmentsView.vue') },
      { path: 'chat', name: 'TeacherChat', component: () => import('@/views/teacher/ChatView.vue') },
    ],
  },
  // 管理员端
  {
    path: '/admin',
    component: () => import('@/views/layouts/AdminLayout.vue'),
    meta: { requiresAuth: true, role: 'admin' },
    children: [
      { path: '', redirect: '/admin/dashboard' },
      { path: 'dashboard', name: 'AdminDashboard', component: () => import('@/views/admin/DashboardView.vue') },
      { path: 'users', name: 'AdminUsers', component: () => import('@/views/admin/UsersView.vue') },
      { path: 'classes', name: 'AdminClasses', component: () => import('@/views/admin/ClassesView.vue') },
      { path: 'knowledge', name: 'AdminKnowledge', component: () => import('@/views/admin/KnowledgeView.vue') },
      { path: 'agents', name: 'AdminAgents', component: () => import('@/views/admin/AgentsView.vue') },
      { path: 'logs', name: 'AdminLogs', component: () => import('@/views/admin/LogsView.vue') },
    ],
  },
  // 根路径重定向
  {
    path: '/',
    redirect: () => {
      const user = JSON.parse(localStorage.getItem('user') || 'null')
      if (!user) return '/login'
      if (user.role === 'admin') return '/admin'
      if (user.role === 'teacher') return '/teacher'
      return '/student'
    },
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to) => {
  const auth = useAuthStore()
  if (to.meta.requiresAuth !== false && !auth.isLoggedIn) {
    return '/login'
  }
  if (auth.isLoggedIn && to.meta.role && auth.user?.role !== to.meta.role && auth.user?.role !== 'admin') {
    // 管理员可以访问任何页面
    return '/'
  }
})

export default router
