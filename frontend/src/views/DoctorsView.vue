<template>
  <el-card>
    <div class="toolbar">
      <el-input v-model="keyword" placeholder="按姓名/执业证号/HIS ID检索" clearable style="width: 260px" @keyup.enter="load(1)" />
      <el-button type="primary" @click="load(1)">查询</el-button>
      <el-button v-permission="'doctor.create'" type="primary" @click="openCreate">新增医生</el-button>
    </div>

    <el-table :data="doctors" border stripe>
      <el-table-column prop="name" label="姓名" />
      <el-table-column prop="department_name" label="科室" width="130">
        <template #default="{ row }">
          {{ row.department_name || `#${row.department_id}` }}
        </template>
      </el-table-column>
      <el-table-column prop="title" label="职称" />
      <el-table-column prop="license_no" label="执业证号" />
      <el-table-column prop="phone" label="联系电话" />
      <el-table-column label="可在线问诊" width="110">
        <template #default="{ row }">
          <el-tag v-if="row.can_online" type="success" size="small">是</el-tag>
          <el-tag v-else type="info" size="small">否</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="登录账户" width="130">
        <template #default="{ row }">
          <el-tag v-if="row.account_id" type="primary" size="small">{{ accountName(row.account_id) }}</el-tag>
          <span v-else class="unbound">未绑定</span>
        </template>
      </el-table-column>
      <el-table-column label="HIS ID" width="130">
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
          <el-button v-permission="'doctor.edit'" size="small" @click="openEdit(row)">编辑</el-button>
          <el-button
            v-if="row.status === 'enabled'"
            v-permission="'doctor.disable'"
            size="small"
            type="danger"
            @click="toggleStatus(row, 'disabled')"
          >
            停用
          </el-button>
          <el-button v-else v-permission="'doctor.disable'" size="small" type="success" @click="toggleStatus(row, 'enabled')">
            启用
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-pagination class="pager" layout="total, prev, pager, next" :total="total" :page-size="pageSize" :current-page="page" @current-change="load" />

    <el-dialog v-model="dialogVisible" :title="editing ? '编辑医生' : '新增医生'" width="480px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="姓名" required><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="科室" required>
          <el-select v-model="form.department_id" placeholder="选择科室" style="width: 100%">
            <el-option v-for="d in departments" :key="d.id" :label="d.name" :value="d.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="职称"><el-input v-model="form.title" /></el-form-item>
        <el-form-item label="执业证号"><el-input v-model="form.license_no" /></el-form-item>
        <el-form-item label="联系电话"><el-input v-model="form.phone" /></el-form-item>
        <el-form-item label="HIS ID">
          <el-input v-model="form.his_id" placeholder="与HIS同步时用于关联的外部ID（可留空）" />
        </el-form-item>
        <el-form-item label="可在线问诊">
          <el-switch v-model="form.can_online" />
        </el-form-item>
        <el-form-item label="登录账户">
          <el-select v-model="form.account_id" clearable placeholder="绑定登录账户（可空）" style="width: 100%">
            <el-option v-for="u in accounts" :key="u.id" :label="`${u.username}（${u.display_name}）`" :value="u.id" />
          </el-select>
        </el-form-item>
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
import { listDepartmentsApi } from '../api/departments'
import { createDoctorApi, listDoctorsApi, setDoctorStatusApi, updateDoctorApi } from '../api/doctors'
import { listUsersApi } from '../api/users'
import type { DepartmentItem, DoctorItem, UserItem } from '../api/types'

const doctors = ref<DoctorItem[]>([])
const departments = ref<DepartmentItem[]>([])
const accounts = ref<UserItem[]>([])
const keyword = ref('')
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const dialogVisible = ref(false)
const editing = ref<DoctorItem | null>(null)
const saving = ref(false)

const emptyForm = () => ({
  name: '', department_id: null as number | null, title: '', license_no: '', phone: '',
  his_id: '', can_online: false, account_id: null as number | null,
})

function accountName(id: number | null) {
  if (!id) return ''
  return accounts.value.find((u) => u.id === id)?.username || `#${id}`
}
const form = reactive(emptyForm())

async function load(p = page.value) {
  page.value = p
  const data = await listDoctorsApi({ page: p, page_size: pageSize.value, keyword: keyword.value || undefined })
  doctors.value = data.items
  total.value = data.total
}

function openCreate() {
  editing.value = null
  Object.assign(form, emptyForm())
  dialogVisible.value = true
}
function openEdit(row: DoctorItem) {
  editing.value = row
  Object.assign(form, {
    name: row.name, department_id: row.department_id, title: row.title || '',
    license_no: row.license_no || '', phone: row.phone || '', his_id: row.his_id || '',
    can_online: row.can_online, account_id: row.account_id,
  })
  dialogVisible.value = true
}

async function save() {
  if (!form.name || form.department_id == null) {
    ElMessage.warning('姓名与科室必填')
    return
  }
  saving.value = true
  try {
    const payload = {
      name: form.name, department_id: form.department_id, title: form.title || null,
      license_no: form.license_no || null, phone: form.phone || null,
      account_id: form.account_id, his_id: form.his_id || null, can_online: form.can_online,
    }
    if (editing.value) await updateDoctorApi(editing.value.id, payload)
    else await createDoctorApi(payload)
    ElMessage.success('已保存')
    dialogVisible.value = false
    await load()
  } catch (err) {
    ElMessage.error(errorMessage(err))
  } finally {
    saving.value = false
  }
}

async function toggleStatus(row: DoctorItem, status: 'enabled' | 'disabled') {
  try {
    await ElMessageBox.confirm('确认更新该医生的启用状态？', '提示')
  } catch {
    return
  }
  try {
    await setDoctorStatusApi(row.id, status)
    ElMessage.success('已更新')
    await load()
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}

onMounted(async () => {
  try {
    departments.value = (await listDepartmentsApi({ page_size: 100 })).items
    try {
      accounts.value = (await listUsersApi({ page_size: 100 })).items
    } catch {
      accounts.value = [] // user.view 缺失时下拉为空，不影响医生列表
    }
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
.unbound {
  color: #999;
}
</style>
