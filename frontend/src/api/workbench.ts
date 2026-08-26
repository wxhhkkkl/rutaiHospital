import { http } from './client'
import type { ConsultationItem, Page, WorkbenchOverview } from './types'

export const getWorkbenchOverviewApi = () =>
  http.get<WorkbenchOverview>('/workbench/overview').then((r) => r.data)

export const listMyConsultationsApi = (params: { status?: string; page?: number; page_size?: number }) =>
  http.get<Page<ConsultationItem>>('/workbench/consultations', { params }).then((r) => r.data)
