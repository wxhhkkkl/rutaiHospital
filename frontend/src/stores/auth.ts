import { defineStore } from 'pinia'

import { changePasswordApi, loginApi, meApi } from '../api/auth'
import { TOKEN_KEY } from '../api/client'
import type { UserBrief } from '../api/types'

interface AuthState {
  token: string
  user: UserBrief | null
  permissions: string[]
  mustChangePassword: boolean
}

export const useAuthStore = defineStore('auth', {
  state: (): AuthState => ({
    token: localStorage.getItem(TOKEN_KEY) || '',
    user: null,
    permissions: [],
    mustChangePassword: false,
  }),
  getters: {
    isAuthenticated: (s) => !!s.token,
    hasPermission: (s) => (code: string) => s.permissions.includes(code),
  },
  actions: {
    async login(username: string, password: string) {
      const data = await loginApi(username, password)
      this.token = data.access_token
      localStorage.setItem(TOKEN_KEY, data.access_token)
      this.user = data.user
      this.permissions = data.permissions
      this.mustChangePassword = data.must_change_password
    },
    async fetchMe() {
      const me = await meApi()
      this.user = { id: me.id, username: me.username, display_name: me.display_name }
      this.permissions = me.permissions
      this.mustChangePassword = me.must_change_password
    },
    async changePassword(oldPwd: string, newPwd: string) {
      await changePasswordApi(oldPwd, newPwd)
      this.mustChangePassword = false
    },
    logout() {
      this.token = ''
      this.user = null
      this.permissions = []
      this.mustChangePassword = false
      localStorage.removeItem(TOKEN_KEY)
    },
  },
})
