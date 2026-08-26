<template>
  <el-card>
    <div class="toolbar">
      <el-input v-model="doctorId" placeholder="按医生ID筛选（可空）" style="width: 200px" />
      <el-button type="primary" @click="load(1)">查询</el-button>
    </div>

    <el-table :data="ratings" border stripe>
      <el-table-column prop="patient_name" label="患者" />
      <el-table-column prop="doctor_name" label="医生" />
      <el-table-column label="评分" width="200">
        <template #default="{ row }">
          <el-rate :model-value="row.score" disabled />
        </template>
      </el-table-column>
      <el-table-column prop="comment" label="评价" min-width="160">
        <template #default="{ row }">{{ row.comment || '-' }}</template>
      </el-table-column>
      <el-table-column prop="created_at" label="评分时间" width="170" />
    </el-table>

    <el-pagination class="pager" layout="total, prev, pager, next" :total="total" :page-size="pageSize" :current-page="page" @current-change="load" />
  </el-card>
</template>

<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { onMounted, ref } from 'vue'

import { errorMessage } from '../api/client'
import { listRatingsApi } from '../api/consultations'
import type { RatingItem } from '../api/types'

const ratings = ref<RatingItem[]>([])
const doctorId = ref('')
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

async function load(p = page.value) {
  page.value = p
  try {
    const data = await listRatingsApi({
      doctor_id: doctorId.value ? Number(doctorId.value) : undefined,
      page: p,
      page_size: pageSize.value,
    })
    ratings.value = data.items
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
</style>
