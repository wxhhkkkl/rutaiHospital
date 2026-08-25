/** Button-level permission directive: v-permission="'role.create'". */
import type { Directive } from 'vue'

import { useAuthStore } from '../stores/auth'

export const permission: Directive = {
  mounted(el, binding) {
    const auth = useAuthStore()
    if (binding.value && !auth.hasPermission(binding.value as string)) {
      el.parentNode?.removeChild(el)
    }
  },
}
