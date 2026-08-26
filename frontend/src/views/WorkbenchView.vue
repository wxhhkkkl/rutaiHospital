<template>
  <div>
    <el-row :gutter="16">
      <el-col :span="12">
        <el-card header="今日排班">
          <div v-if="overview.today_schedule.length" class="sched">
            <el-tag v-for="s in overview.today_schedule" :key="s.date + s.start_time" class="tag">
              {{ s.start_time }}–{{ s.end_time }}班
            </el-tag>
          </div>
          <el-empty v-else description="今日无排班" :image-size="60" />
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card header="未来排班">
          <el-tag v-for="s in overview.upcoming_schedule" :key="s.date + s.start_time" class="tag" type="info">
            {{ s.date }} {{ s.start_time }}–{{ s.end_time }}
          </el-tag>
          <el-empty v-if="!overview.upcoming_schedule.length" description="暂无未来排班" :image-size="60" />
        </el-card>
      </el-col>
    </el-row>

    <el-card class="tasks" header="当前任务">
      <div class="unread-line">
        未读消息总数：<el-badge :value="overview.total_unread" type="danger" />
      </div>
      <el-table :data="overview.pending_consultations" border stripe @row-click="openConsult">
        <el-table-column label="类型" width="100">
          <template #default="{ row }">{{ typeLabel(row.type) }}</template>
        </el-table-column>
        <el-table-column prop="patient_name" label="患者" />
        <el-table-column label="未读" width="80">
          <template #default="{ row }">
            <el-badge v-if="row.unread_count" :value="row.unread_count" type="danger" />
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="发起时间" />
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click.stop="openConsult(row)">处理</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!overview.pending_consultations.length" description="暂无待处理任务" :image-size="60" />
    </el-card>

    <el-card v-if="overview.phone_appointments_today.length" class="tasks" header="今日电话预约">
      <el-table :data="overview.phone_appointments_today" border size="small">
        <el-table-column prop="appointment_at" label="预约时间" />
        <el-table-column prop="patient_name" label="患者" />
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { errorMessage } from '../api/client'
import { getWorkbenchOverviewApi } from '../api/workbench'
import type { ConsultationItem, WorkbenchOverview } from '../api/types'

const router = useRouter()
const overview = ref<WorkbenchOverview>({
  today_schedule: [], upcoming_schedule: [], pending_consultations: [], phone_appointments_today: [], total_unread: 0,
})

function typeLabel(t: string) {
  return { text: '图文', video: '视频', phone: '电话预约' }[t] || t
}

function openConsult(row: ConsultationItem) {
  router.push({ path: '/consultations', query: { id: String(row.id) } })
}

onMounted(async () => {
  try {
    overview.value = await getWorkbenchOverviewApi()
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
})
</script>

<style scoped>
.tasks {
  margin-top: 16px;
}
.tag {
  margin: 4px;
}
.unread-line {
  margin-bottom: 12px;
}
</style>
