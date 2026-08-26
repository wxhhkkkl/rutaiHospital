<template>
  <div class="chat">
    <div class="messages">
      <div
        v-for="m in messages"
        :key="m.id"
        class="msg"
        :class="m.sender === 'doctor' ? 'right' : 'left'"
      >
        <div class="bubble">
          <span v-if="m.content_type === 'text'">{{ m.content }}</span>
          <el-image v-else :src="m.content" fit="cover" style="width: 120px; height: 90px" />
          <div class="meta">{{ m.sender === 'doctor' ? '医生' : '患者' }} · {{ m.is_read ? '已读' : '未读' }}</div>
        </div>
      </div>
    </div>
    <div class="input">
      <el-input v-model="text" placeholder="输入回复内容" @keyup.enter="send" />
      <el-button type="primary" :disabled="!text.trim()" @click="send">发送</el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'

import type { MessageItem } from '../api/types'

const props = defineProps<{ messages: MessageItem[] }>()
const emit = defineEmits<{ (e: 'send', content: string): void }>()

const text = ref('')

function send() {
  const content = text.value.trim()
  if (!content) return
  emit('send', content)
  text.value = ''
}
</script>

<style scoped>
.chat {
  display: flex;
  flex-direction: column;
  height: 380px;
}
.messages {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
  background: #f7f8fa;
  border: 1px solid #eee;
}
.msg {
  display: flex;
  margin-bottom: 8px;
}
.msg.right {
  justify-content: flex-end;
}
.bubble {
  max-width: 70%;
  background: #fff;
  border-radius: 8px;
  padding: 6px 10px;
  font-size: 13px;
}
.msg.right .bubble {
  background: #d9ecff;
}
.meta {
  font-size: 11px;
  color: #999;
  margin-top: 4px;
}
.input {
  display: flex;
  gap: 8px;
  margin-top: 8px;
}
</style>
