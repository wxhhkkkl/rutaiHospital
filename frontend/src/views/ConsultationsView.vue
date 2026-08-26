<template>
  <el-card>
    <div class="toolbar">
      <el-select v-model="typeFilter" placeholder="类型" clearable style="width: 130px" @change="load(1)">
        <el-option label="图文" value="text" />
        <el-option label="视频" value="video" />
        <el-option label="电话预约" value="phone" />
      </el-select>
      <el-select v-model="statusFilter" placeholder="状态" clearable style="width: 140px" @change="load(1)">
        <el-option label="待处理" value="pending" />
        <el-option label="进行中" value="ongoing" />
        <el-option label="已完成" value="finished" />
      </el-select>
      <el-button type="primary" @click="load(1)">查询</el-button>
    </div>

    <el-table :data="consultations" border stripe @row-click="openDetail">
      <el-table-column label="类型" width="100">
        <template #default="{ row }">
          <el-tag :type="row.type === 'text' ? 'primary' : row.type === 'video' ? 'warning' : 'success'">
            {{ typeLabel(row.type) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="patient_name" label="患者" />
      <el-table-column prop="doctor_name" label="医生" />
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.status === 'finished' ? 'info' : row.status === 'ongoing' ? 'success' : 'danger'">
            {{ statusLabel(row.status) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="未读" width="70">
        <template #default="{ row }">
          <el-badge v-if="row.unread_count" :value="row.unread_count" type="danger" />
        </template>
      </el-table-column>
      <el-table-column prop="appointment_at" label="预约时间" width="170">
        <template #default="{ row }">{{ row.appointment_at || '-' }}</template>
      </el-table-column>
      <el-table-column prop="created_at" label="发起时间" width="170" />
    </el-table>

    <el-pagination class="pager" layout="total, prev, pager, next" :total="total" :page-size="pageSize" :current-page="page" @current-change="load" />

    <el-dialog v-model="detailVisible" title="问诊详情" width="720px">
      <template v-if="detail">
        <el-descriptions :column="2" border size="small">
          <el-descriptions-item label="患者">{{ detail.patient?.name || '-' }}</el-descriptions-item>
          <el-descriptions-item label="医生">{{ detail.doctor_name }}</el-descriptions-item>
          <el-descriptions-item label="类型">{{ typeLabel(detail.type) }}</el-descriptions-item>
          <el-descriptions-item label="状态">{{ statusLabel(detail.status) }}</el-descriptions-item>
          <el-descriptions-item v-if="detail.appointment_at" label="预约时间">{{ detail.appointment_at }}</el-descriptions-item>
          <el-descriptions-item v-if="detail.rating" label="评分">
            <el-rate :model-value="detail.rating.score" disabled />
            <span>{{ detail.rating.comment }}</span>
          </el-descriptions-item>
        </el-descriptions>

        <ChatWindow :messages="detail.messages" @send="sendMessage" />

        <div class="actions">
          <el-button v-if="detail.status === 'pending'" type="primary" @click="setStatus('ongoing')">开始处理</el-button>
          <el-button v-if="detail.status === 'ongoing'" type="success" @click="setStatus('finished')">完成问诊</el-button>
        </div>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'

import { errorMessage } from '../api/client'
import { getConsultationApi, listConsultationsApi, markReadApi, sendMessageApi, setConsultationStatusApi } from '../api/consultations'
import type { ConsultationDetail, ConsultationItem } from '../api/types'
import ChatWindow from '../components/ChatWindow.vue'

const consultations = ref<ConsultationItem[]>([])
const typeFilter = ref('')
const statusFilter = ref('')
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const detailVisible = ref(false)
const detail = ref<ConsultationDetail | null>(null)

function typeLabel(t: string) {
  return { text: '图文', video: '视频', phone: '电话预约' }[t] || t
}
function statusLabel(s: string) {
  return { pending: '待处理', ongoing: '进行中', finished: '已完成' }[s] || s
}

async function load(p = page.value) {
  page.value = p
  try {
    const data = await listConsultationsApi({
      type: typeFilter.value || undefined,
      status: statusFilter.value || undefined,
      page: p,
      page_size: pageSize.value,
    })
    consultations.value = data.items
    total.value = data.total
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}

async function openDetail(row: ConsultationItem) {
  try {
    detail.value = await getConsultationApi(row.id)
    detailVisible.value = true
    markReadApi(row.id).catch(() => undefined) // mark read on open
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}

async function sendMessage(content: string) {
  if (!detail.value) return
  try {
    detail.value = await sendMessageApi(detail.value.id, {
      sender: 'doctor', content_type: 'text', content,
    })
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}

async function setStatus(status: 'ongoing' | 'finished') {
  if (!detail.value) return
  try {
    detail.value = await setConsultationStatusApi(detail.value.id, status)
    ElMessage.success('状态已更新')
    await load()
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}

onMounted(() => {
  load()
  const route = useRoute()
  if (route.query.id) {
    openDetail({ id: Number(route.query.id) } as ConsultationItem)
  }
})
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
.actions {
  margin-top: 12px;
}
</style>
