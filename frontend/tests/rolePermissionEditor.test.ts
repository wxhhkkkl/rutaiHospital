import { mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { describe, expect, it } from 'vitest'

import RolePermissionEditor from '../src/components/RolePermissionEditor.vue'

const global = { plugins: [ElementPlus] }

describe('RolePermissionEditor', () => {
  it('renders permission groups and reflects the current permission codes', () => {
    const wrapper = mount(RolePermissionEditor, {
      global,
      props: {
        permissionGroups: {
          patient: ['view', 'create'],
          audit: ['view'],
        },
        modelValue: {
          name: '测试角色',
          code: 'test',
          description: '',
          data_visibility_level: 'masked',
          permission_codes: ['patient.view'],
        },
        isSystem: false,
      },
    })

    expect(wrapper.text()).toContain('患者管理')
    expect(wrapper.text()).toContain('审计日志')
    expect(wrapper.text()).toContain('查看')
    // exposed computed model
    expect(wrapper.vm.model.permission_codes).toContain('patient.view')
    expect(wrapper.vm.model.data_visibility_level).toBe('masked')
  })

  it('locks visibility to full for system roles', () => {
    const wrapper = mount(RolePermissionEditor, {
      global,
      props: {
        permissionGroups: { patient: ['view'] },
        modelValue: {
          name: '系统管理员',
          code: 'admin',
          description: '',
          data_visibility_level: 'full',
          permission_codes: ['patient.view'],
        },
        isSystem: true,
      },
    })
    const select = wrapper.findComponent({ name: 'ElSelect' })
    expect(select.exists()).toBe(true)
    expect(select.props('disabled')).toBe(true)
  })
})
