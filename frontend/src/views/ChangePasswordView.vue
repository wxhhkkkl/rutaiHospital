<template>
  <div class="login-page">
    <el-card class="login-card">
      <h2 class="title">修改初始密码</h2>
      <el-alert
        title="首次登录或密码被重置后，须修改密码后方可继续使用"
        type="warning"
        :closable="false"
        class="alert"
      />
      <el-form :model="form" label-width="90px" @submit.prevent="onSubmit">
        <el-form-item label="原密码">
          <el-input v-model="form.old_password" type="password" show-password />
        </el-form-item>
        <el-form-item label="新密码">
          <el-input v-model="form.new_password" type="password" show-password />
        </el-form-item>
        <el-form-item label="确认新密码">
          <el-input v-model="form.confirm" type="password" show-password />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" class="submit" @click="onSubmit">
            确认修改
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'

import { errorMessage } from '../api/client'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const auth = useAuthStore()
const loading = ref(false)
const form = reactive({ old_password: '', new_password: '', confirm: '' })

async function onSubmit() {
  if (form.new_password.length < 8 || !/[A-Za-z]/.test(form.new_password) || !/\d/.test(form.new_password)) {
    ElMessage.warning('新密码至少 8 位且同时包含字母与数字')
    return
  }
  if (form.new_password !== form.confirm) {
    ElMessage.warning('两次输入的新密码不一致')
    return
  }
  loading.value = true
  try {
    await auth.changePassword(form.old_password, form.new_password)
    ElMessage.success('密码修改成功')
    router.push('/')
  } catch (err) {
    ElMessage.error(errorMessage(err))
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f0f2f5;
}
.login-card {
  width: 420px;
}
.title {
  text-align: center;
  margin-bottom: 16px;
}
.alert {
  margin-bottom: 16px;
}
.submit {
  width: 100%;
}
</style>
