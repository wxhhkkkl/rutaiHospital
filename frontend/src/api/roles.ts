import { http } from './client'
import type { Page, RoleItem } from './types'

export interface RolePayload {
  name: string
  code: string
  description: string | null
  data_visibility_level: 'full' | 'masked'
  permission_codes: string[]
}

export const listPermissionsApi = () =>
  http.get<Record<string, string[]>>('/permissions').then((r) => r.data)

export const listRolesApi = (params: { page?: number; page_size?: number; keyword?: string }) =>
  http.get<Page<RoleItem>>('/roles', { params }).then((r) => r.data)

export const getRoleApi = (id: number) => http.get<RoleItem>(`/roles/${id}`).then((r) => r.data)

export const createRoleApi = (body: RolePayload) =>
  http.post<RoleItem>('/roles', body).then((r) => r.data)

export const updateRoleApi = (id: number, body: RolePayload) =>
  http.put<RoleItem>(`/roles/${id}`, body).then((r) => r.data)

export const setRoleStatusApi = (id: number, status: 'enabled' | 'disabled') =>
  http.patch<RoleItem>(`/roles/${id}/status`, { status }).then((r) => r.data)
