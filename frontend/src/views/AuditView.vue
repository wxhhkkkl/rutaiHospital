<template>
  <el-card>
    <div class="toolbar">
      <el-select v-model="filters.module" placeholder="模块" clearable style="width: 140px">
        <el-option v-for="m in modules" :key="m" :label="moduleLabel(m)" :value="m" />
      </el-select>
      <el-input v-model="filters.actor" placeholder="操作人用户名" clearable style="width: 180px" />
      <el-button type="primary" @click="load(1)">查询</el-button>
    </div>

    <el-table :data="logs" border stripe>
      <el-table-column prop="created_at" label="时间" width="180" />
      <el-table-column prop="actor_name" label="操作人" width="140" />
      <el-table-column label="模块" width="110">
        <template #default="{ row }">{{ moduleLabel(row.module) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="110">
        <template #default="{ row }">{{ actionLabel(row.action) }}</template>
      </el-table-column>
      <el-table-column prop="target_type" label="对象类型" width="110" />
      <el-table-column prop="target_id" label="对象ID" width="90" />
      <el-table-column label="变更" min-width="220">
        <template #default="{ row }">
          <code class="changes">{{ row.changes ? JSON.stringify(row.changes) : '-' }}</code>
        </template>
      </el-table-column>
    </el-table>

    <el-pagination class="pager" layout="total, prev, pager, next" :total="total" :page-size="pageSize" :current-page="page" @current-change="load" />
  </el-card>
</template>

<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { onMounted, reactive, ref } from 'vue'

import { listAuditApi } from '../api/audit'
import { errorMessage } from '../api/client'
import type { AuditItem } from '../api/types'

const logs = ref<AuditItem[]>([])
const modules = ['role', 'user', 'doctor', 'patient', 'audit']
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const filters = reactive({ module: '', actor: '' })

const moduleLabels: Record<string, string> = {
  role: '角色', user: '账户', doctor: '医生', patient: '患者', audit: '审计',
}
const actionLabels: Record<string, string> = {
  create: '新增', edit: '编辑', disable: '停用', enable: '启用', reset_password: '重置密码',
}

function moduleLabel(m: string) {
  return moduleLabels[m] || m
}
function actionLabel(a: string) {
  return actionLabels[a] || a
}

async function load(p = page.value) {
  page.value = p
  try {
    const data = await listAuditApi({
      page: p,
      page_size: pageSize.value,
      module: filters.module || undefined,
      actor_id: filters.actor ? Number(filters.actor) : undefined,
    })
    logs.value = data.items
    total.value = data.total
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}

onMounted(load)
</script>

<style scoped>
.toolbar {
  display: flex;
  gap: 8px;
  margin-bottom: 16px;
}
.pager {
  margin-top: 16px;
  justify-content: flex-end;
}
.changes {
  font-size: 12px;
  word-break: break-all;
}
</style>
