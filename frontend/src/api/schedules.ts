import { http } from './client'
import type { Page, ScheduleItem, ScheduleTemplateDetail, ScheduleTemplateItem } from './types'

export interface TemplateDayPayload {
  weekday: number
  start_time: string
  end_time: string
  doctor_ids: number[]
}

export interface SlotPayload {
  start_time: string
  end_time: string
  doctor_ids: number[]
}

export const listTemplatesApi = (params: { page?: number; page_size?: number; keyword?: string }) =>
  http.get<Page<ScheduleTemplateItem>>('/schedule-templates', { params }).then((r) => r.data)

export const createTemplateApi = (body: { name: string; days: TemplateDayPayload[] }) =>
  http.post<ScheduleTemplateDetail>('/schedule-templates', body).then((r) => r.data)

export const getTemplateApi = (id: number) =>
  http.get<ScheduleTemplateDetail>(`/schedule-templates/${id}`).then((r) => r.data)

export const updateTemplateApi = (id: number, body: { name: string; days: TemplateDayPayload[] }) =>
  http.put<ScheduleTemplateDetail>(`/schedule-templates/${id}`, body).then((r) => r.data)

export const applyTemplateApi = (id: number, body: { start_date: string; end_date: string; overwrite: boolean }) =>
  http.post<{ applied_days: number; conflicts: number }>(`/schedule-templates/${id}/apply`, body).then((r) => r.data)

export const listSchedulesApi = (params: { start_date: string; end_date: string }) =>
  http.get<Page<ScheduleItem>>('/schedules', { params }).then((r) => r.data)

export const createSlotApi = (date: string, body: SlotPayload) =>
  http.post<ScheduleItem>(`/schedules/date/${date}/slots`, body).then((r) => r.data)

export const updateSlotApi = (id: number, body: SlotPayload) =>
  http.put<ScheduleItem>(`/schedules/slots/${id}`, body).then((r) => r.data)

export const deleteSlotApi = (id: number) =>
  http.delete(`/schedules/slots/${id}`)
