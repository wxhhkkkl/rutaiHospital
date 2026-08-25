import { http } from './client'

export interface LoginData {
  access_token: string
  token_type: string
  expires_in: number
  user: { id: number; username: string; display_name: string }
  permissions: string[]
  must_change_password: boolean
}

export interface MeData {
  id: number
  username: string
  display_name: string
  permissions: string[]
  must_change_password: boolean
}

export const loginApi = (username: string, password: string) =>
  http.post<LoginData>('/auth/login', { username, password }).then((r) => r.data)

export const meApi = () => http.get<MeData>('/auth/me').then((r) => r.data)

export const changePasswordApi = (old_password: string, new_password: string) =>
  http.post('/auth/change-password', { old_password, new_password })
