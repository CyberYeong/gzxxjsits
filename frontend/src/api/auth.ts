import http from './http'

export const authApi = {
  login: (data: { username: string; password: string }) =>
    http.post('/auth/login', data),
  register: (data: any) => http.post('/auth/register', data),
  getMe: () => http.get('/auth/me'),
  logout: () => http.post('/auth/logout'),
}
