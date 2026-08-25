import { http } from './client'
import type { AuditItem, Page } from './types'

export interface AuditQuery {
  page?: number
  page_size?: number
  module?: string
  actor_id?: number
  start_time?: string
  end_time?: string
}

export const listAuditApi = (params: AuditQuery) =>
  http.get<Page<AuditItem>>('/audit-logs', { params }).then((r) => r.data)
