<template>
  <el-card>
    <div class="toolbar">
      <el-input v-model="keyword" placeholder="按姓名/证件号/病历号检索" clearable style="width: 260px" @keyup.enter="load(1)" />
      <el-button type="primary" @click="load(1)">查询</el-button>
      <el-button v-permission="'patient.create'" type="primary" @click="openCreate">新增患者</el-button>
    </div>

    <el-table :data="patients" border stripe>
      <el-table-column prop="name" label="姓名" />
      <el-table-column label="性别" width="70">
        <template #default="{ row }">{{ genderLabel(row.gender) }}</template>
      </el-table-column>
      <el-table-column prop="birth_date" label="出生日期" />
      <el-table-column prop="phone" label="联系电话" />
      <el-table-column prop="id_card_no" label="证件号" min-width="150" />
      <el-table-column prop="medical_record_no" label="病历号" min-width="120" />
      <el-table-column label="HIS ID" min-width="110">
        <template #default="{ row }">
          <el-tag v-if="row.his_id" type="info" size="small">{{ row.his_id }}</el-tag>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.status === 'enabled' ? 'success' : 'danger'">
            {{ row.status === 'enabled' ? '启用' : '停用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="180">
        <template #default="{ row }">
          <el-button v-permission="'patient.edit'" size="small" @click="openEdit(row)">编辑</el-button>
          <el-button
            v-if="row.status === 'enabled'"
            v-permission="'patient.disable'"
            size="small"
            type="danger"
            @click="toggleStatus(row, 'disabled')"
          >
            停用
          </el-button>
          <el-button v-else v-permission="'patient.disable'" size="small" type="success" @click="toggleStatus(row, 'enabled')">
            启用
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-pagination class="pager" layout="total, prev, pager, next" :total="total" :page-size="pageSize" :current-page="page" @current-change="load" />

    <el-dialog v-model="dialogVisible" :title="editing ? '编辑患者' : '新增患者'" width="480px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="姓名" required><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="性别">
          <el-select v-model="form.gender" style="width: 100%">
            <el-option label="男" value="M" />
            <el-option label="女" value="F" />
            <el-option label="未知" value="U" />
          </el-select>
        </el-form-item>
        <el-form-item label="出生日期"><el-date-picker v-model="form.birth_date" type="date" value-format="YYYY-MM-DD" style="width: 100%" /></el-form-item>
        <el-form-item label="联系电话"><el-input v-model="form.phone" /></el-form-item>
        <el-form-item label="证件号"><el-input v-model="form.id_card_no" /></el-form-item>
        <el-form-item label="病历号"><el-input v-model="form.medical_record_no" /></el-form-item>
        <el-form-item label="HIS ID"><el-input v-model="form.his_id" placeholder="与HIS同步时用于关联的外部ID（可留空）" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup lang="ts">
import { ElMessage, ElMessageBox } from 'element-plus'
import { onMounted, reactive, ref } from 'vue'

import { errorMessage } from '../api/client'
import { createPatientApi, listPatientsApi, setPatientStatusApi, updatePatientApi } from '../api/patients'
import type { PatientItem } from '../api/types'

const patients = ref<PatientItem[]>([])
const keyword = ref('')
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const dialogVisible = ref(false)
const editing = ref<PatientItem | null>(null)
const saving = ref(false)

const emptyForm = () => ({
  name: '', gender: null as string | null, birth_date: '', phone: '',
  id_card_no: '', medical_record_no: '', his_id: '',
})
const form = reactive(emptyForm())

function genderLabel(g: string | null) {
  return g === 'M' ? '男' : g === 'F' ? '女' : '未知'
}

async function load(p = page.value) {
  page.value = p
  const data = await listPatientsApi({ page: p, page_size: pageSize.value, keyword: keyword.value || undefined })
  patients.value = data.items
  total.value = data.total
}

function openCreate() {
  editing.value = null
  Object.assign(form, emptyForm())
  dialogVisible.value = true
}
function openEdit(row: PatientItem) {
  editing.value = row
  Object.assign(form, {
    name: row.name, gender: row.gender, birth_date: row.birth_date || '',
    phone: row.phone || '', id_card_no: row.id_card_no || '',
    medical_record_no: row.medical_record_no || '', his_id: row.his_id || '',
  })
  dialogVisible.value = true
}

async function save() {
  saving.value = true
  try {
    const payload = {
      name: form.name, gender: form.gender, birth_date: form.birth_date || null,
      phone: form.phone || null, id_card_no: form.id_card_no || null,
      medical_record_no: form.medical_record_no || null, his_id: form.his_id || null,
    }
    if (editing.value) await updatePatientApi(editing.value.id, payload)
    else await createPatientApi(payload)
    ElMessage.success('已保存')
    dialogVisible.value = false
    await load()
  } catch (err) {
    ElMessage.error(errorMessage(err))
  } finally {
    saving.value = false
  }
}

async function toggleStatus(row: PatientItem, status: 'enabled' | 'disabled') {
  try {
    await ElMessageBox.confirm('确认更新该患者的启用状态？', '提示')
  } catch {
    return
  }
  try {
    await setPatientStatusApi(row.id, status)
    ElMessage.success('已更新')
    await load()
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}

onMounted(async () => {
  try {
    await load()
  } catch (err) {
    ElMessage.error(errorMessage(err))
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
</style>
