import axios from 'axios'

export const TOKEN_KEY = 'ruta_token'

export const http = axios.create({
  baseURL: '/api/v1',
  timeout: 15000,
})

http.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY)
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

http.interceptors.response.use(
  (res) => res,
  (err) => {
    console.error(
      '[api] 请求失败:',
      err.response?.status,
      err.config?.method?.toUpperCase(),
      err.config?.url,
      err.response?.data ?? err.message,
    )
    if (err.response?.status === 401) {
      localStorage.removeItem(TOKEN_KEY)
      if (!window.location.pathname.startsWith('/login')) {
        window.location.href = '/login'
      }
    }
    return Promise.reject(err)
  },
)

/**
 * Extract a human-readable error message (contracts: { detail }).
 * FastAPI 422 returns detail as an array - join it.
 */
export function errorMessage(err: unknown): string {
  const e = err as {
    response?: { status?: number; data?: { detail?: unknown } }
    message?: string
  }
  const detail = e?.response?.data?.detail
  if (typeof detail === 'string' && detail) return detail
  if (Array.isArray(detail) && detail.length) {
    return detail.map((d) => d?.msg).filter(Boolean).join('；')
  }
  if (e?.response?.status) return `请求失败 (HTTP ${e.response.status})`
  if (e?.message && e.message !== 'Network Error') return e.message
  return '请求失败，请稍后重试（后端可能未启动，请确认后端已运行）'
}
