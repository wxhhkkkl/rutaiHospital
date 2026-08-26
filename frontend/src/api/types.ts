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
  can_online: boolean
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

export interface ScheduleTemplateItem {
  id: number
  name: string
  status: string
  day_count: number
}

export interface DoctorBrief {
  id: number
  name: string
}

export interface TemplateDay {
  weekday: number
  start_time: string
  end_time: string
  doctors: DoctorBrief[]
}

export interface ScheduleTemplateDetail {
  id: number
  name: string
  status: string
  days: TemplateDay[]
}

export interface ScheduleItem {
  id: number
  date: string
  start_time: string
  end_time: string
  source_template_id: number | null
  status: string
  doctors: DoctorBrief[]
}

export interface ConsultationItem {
  id: number
  type: 'text' | 'video' | 'phone'
  patient_name: string | null
  doctor_id: number
  doctor_name: string | null
  status: 'pending' | 'ongoing' | 'finished'
  appointment_at: string | null
  unread_count: number
  created_at: string
}

export interface MessageItem {
  id: number
  sender: 'patient' | 'doctor'
  content_type: 'text' | 'image'
  content: string
  is_read: boolean
  sent_at: string
}

export interface ConsultationDetail {
  id: number
  type: 'text' | 'video' | 'phone'
  patient: { id: number; name: string; gender: string | null; phone: string | null } | null
  doctor_id: number
  doctor_name: string | null
  status: 'pending' | 'ongoing' | 'finished'
  appointment_at: string | null
  started_at: string | null
  ended_at: string | null
  messages: MessageItem[]
  rating: { id: number; score: number; comment: string | null; created_at: string } | null
}

export interface RatingItem {
  id: number
  consultation_id: number
  patient_name: string | null
  doctor_name: string | null
  score: number
  comment: string | null
  created_at: string
}

export interface WorkbenchOverview {
  today_schedule: { date: string; start_time: string; end_time: string }[]
  upcoming_schedule: { date: string; start_time: string; end_time: string }[]
  pending_consultations: ConsultationItem[]
  phone_appointments_today: { id: number; appointment_at: string | null; patient_name: string | null }[]
  total_unread: number
}
