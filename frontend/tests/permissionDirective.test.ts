import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'

import { useAuthStore } from '../src/stores/auth'
import { permission } from '../src/utils/permission'

describe('v-permission directive', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
  })

  it('removes the element when the user lacks the permission', () => {
    const auth = useAuthStore()
    auth.permissions = ['patient.view']
    const el = document.createElement('button')
    const parent = document.createElement('div')
    parent.appendChild(el)

    permission.mounted(el, { value: 'role.create' } as never)

    expect(parent.contains(el)).toBe(false)
  })

  it('keeps the element when the user has the permission', () => {
    const auth = useAuthStore()
    auth.permissions = ['patient.view']
    const el = document.createElement('button')
    const parent = document.createElement('div')
    parent.appendChild(el)

    permission.mounted(el, { value: 'patient.view' } as never)

    expect(parent.contains(el)).toBe(true)
  })
})
