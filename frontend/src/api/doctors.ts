import { http } from './client'
import type { DoctorItem, Page } from './types'

export interface DoctorPayload {
  name: string
  department_id: number
  title: string | null
  license_no: string | null
  phone: string | null
  account_id: number | null
  his_id: string | null
}

export const listDoctorsApi = (params: { page?: number; page_size?: number; keyword?: string }) =>
  http.get<Page<DoctorItem>>('/doctors', { params }).then((r) => r.data)

export const createDoctorApi = (body: DoctorPayload) =>
  http.post<DoctorItem>('/doctors', body).then((r) => r.data)

export const updateDoctorApi = (id: number, body: DoctorPayload) =>
  http.put<DoctorItem>(`/doctors/${id}`, body).then((r) => r.data)

export const setDoctorStatusApi = (id: number, status: 'enabled' | 'disabled') =>
  http.patch<DoctorItem>(`/doctors/${id}/status`, { status }).then((r) => r.data)
