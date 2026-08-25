/** Shared types aligned with contracts/api.md. */
export interface Page<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}

export interface UserBrief {
  id: number
  username: string
  display_name: string
}

export interface RoleItem {
  id: number
  name: string
  code: string
  description: string | null
  is_system: boolean
  data_visibility_level: 'full' | 'masked'
  status: 'enabled' | 'disabled'
  permission_codes?: string[]
  user_count?: number
}

export interface UserItem {
  id: number
  username: string
  display_name: string
  status: string
  is_system: boolean
  must_change_password: boolean
  role_ids: number[]
}

export interface DepartmentItem {
  id: number
  name: string
  his_id: string | null
  status: string
}

export interface DoctorItem {
  id: number
  name: string
  department_id: number
  department_name: string | null
  title: string | null
  license_no: string | null
  phone: string | null
  account_id: number | null
  his_id: string | null
  status: string
}

export interface PatientItem {
  id: number
  name: string
  gender: string | null
  birth_date: string | null
  phone: string | null
  id_card_no: string | null
  medical_record_no: string | null
  his_id: string | null
  status: string
}

export interface AuditItem {
  id: number
  actor_id: number | null
  actor_name: string
  module: string
  action: string
  target_type: string
  target_id: string | null
  changes: Record<string, unknown> | null
  created_at: string
}
