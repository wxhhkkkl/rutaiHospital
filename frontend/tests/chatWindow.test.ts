import { mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { describe, expect, it } from 'vitest'

import ChatWindow from '../src/components/ChatWindow.vue'

const global = { plugins: [ElementPlus] }

describe('ChatWindow', () => {
  it('renders messages with sender labels and read status', () => {
    const wrapper = mount(ChatWindow, {
      global,
      props: {
        messages: [
          { id: 1, sender: 'patient', content_type: 'text', content: '你好', is_read: false, sent_at: '' },
          { id: 2, sender: 'doctor', content_type: 'text', content: '您好', is_read: true, sent_at: '' },
        ],
      },
    })
    expect(wrapper.text()).toContain('你好')
    expect(wrapper.text()).toContain('患者')
    expect(wrapper.text()).toContain('已读')
    expect(wrapper.text()).toContain('未读')
  })

  it('emits send with trimmed content and clears input', async () => {
    const wrapper = mount(ChatWindow, { global, props: { messages: [] } })
    const input = wrapper.find('input')
    await input.setValue('  回复内容  ')
    await wrapper.find('button').trigger('click')
    expect(wrapper.emitted('send')?.[0]).toEqual(['回复内容'])
    expect((input.element as HTMLInputElement).value).toBe('')
  })
})
