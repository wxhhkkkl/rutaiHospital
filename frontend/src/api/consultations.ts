import { http } from './client'
import type { ConsultationDetail, ConsultationItem, Page, RatingItem } from './types'

export interface ConsultationPayload {
  type: 'text' | 'video' | 'phone'
  patient_id: number
  doctor_id: number
  appointment_at?: string | null
}

export const listConsultationsApi = (params: {
  type?: string; status?: string; doctor_id?: number; page?: number; page_size?: number
}) => http.get<Page<ConsultationItem>>('/consultations', { params }).then((r) => r.data)

export const createConsultationApi = (body: ConsultationPayload) =>
  http.post<ConsultationDetail>('/consultations', body).then((r) => r.data)

export const getConsultationApi = (id: number) =>
  http.get<ConsultationDetail>(`/consultations/${id}`).then((r) => r.data)

export const sendMessageApi = (id: number, body: { sender: string; content_type: string; content: string }) =>
  http.post<ConsultationDetail>(`/consultations/${id}/messages`, body).then((r) => r.data)

export const markReadApi = (id: number) =>
  http.post<{ marked: number }>(`/consultations/${id}/read`).then((r) => r.data)

export const setConsultationStatusApi = (id: number, status: 'pending' | 'ongoing' | 'finished') =>
  http.patch<ConsultationDetail>(`/consultations/${id}/status`, { status }).then((r) => r.data)

export const createRatingApi = (id: number, body: { score: number; comment?: string | null }) =>
  http.post<ConsultationDetail>(`/consultations/${id}/rating`, body).then((r) => r.data)

export const listRatingsApi = (params: { doctor_id?: number; page?: number; page_size?: number }) =>
  http.get<Page<RatingItem>>('/ratings', { params }).then((r) => r.data)

export const listAvailableDoctorsApi = (params?: { date?: string; start_time?: string; end_time?: string }) =>
  http.get<{ id: number; name: string; title: string | null; department_name: string | null }[]>('/doctors/available', { params }).then((r) => r.data)
