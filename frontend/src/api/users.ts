import { http } from './client'
import type { Page, UserItem } from './types'

export interface UserPayload {
  username: string
  display_name: string
  password?: string
  status: 'enabled' | 'disabled'
  role_ids: number[]
}

export const listUsersApi = (params: { page?: number; page_size?: number; keyword?: string }) =>
  http.get<Page<UserItem>>('/users', { params }).then((r) => r.data)

export const createUserApi = (body: { username: string; display_name: string; password: string; role_ids: number[] }) =>
  http.post<UserItem>('/users', body).then((r) => r.data)

export const updateUserApi = (id: number, body: UserPayload) =>
  http.put<UserItem>(`/users/${id}`, body).then((r) => r.data)

export const setUserStatusApi = (id: number, status: 'enabled' | 'disabled') =>
  http.patch<UserItem>(`/users/${id}/status`, { status }).then((r) => r.data)

export const resetPasswordApi = (id: number, new_password?: string) =>
  http.post<{ temporary_password: string }>(`/users/${id}/reset-password`, { new_password }).then((r) => r.data)
