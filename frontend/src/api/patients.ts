import { http } from './client'
import type { Page, PatientItem } from './types'

export interface PatientPayload {
  name: string
  gender: 'M' | 'F' | 'U' | null
  birth_date: string | null
  phone: string | null
  id_card_no: string | null
  medical_record_no: string | null
  his_id: string | null
}

export const listPatientsApi = (params: { page?: number; page_size?: number; keyword?: string }) =>
  http.get<Page<PatientItem>>('/patients', { params }).then((r) => r.data)

export const createPatientApi = (body: PatientPayload) =>
  http.post<PatientItem>('/patients', body).then((r) => r.data)

export const updatePatientApi = (id: number, body: PatientPayload) =>
  http.put<PatientItem>(`/patients/${id}`, body).then((r) => r.data)

export const setPatientStatusApi = (id: number, status: 'enabled' | 'disabled') =>
  http.patch<PatientItem>(`/patients/${id}/status`, { status }).then((r) => r.data)
