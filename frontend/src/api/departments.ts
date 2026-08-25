import { http } from './client'
import type { DepartmentItem, Page } from './types'

export interface DepartmentPayload {
  name: string
  his_id: string | null
}

export const listDepartmentsApi = (params: { page?: number; page_size?: number; keyword?: string }) =>
  http.get<Page<DepartmentItem>>('/departments', { params }).then((r) => r.data)

export const createDepartmentApi = (body: DepartmentPayload) =>
  http.post<DepartmentItem>('/departments', body).then((r) => r.data)

export const updateDepartmentApi = (id: number, body: DepartmentPayload) =>
  http.put<DepartmentItem>(`/departments/${id}`, body).then((r) => r.data)

export const setDepartmentStatusApi = (id: number, status: 'enabled' | 'disabled') =>
  http.patch<DepartmentItem>(`/departments/${id}/status`, { status }).then((r) => r.data)
