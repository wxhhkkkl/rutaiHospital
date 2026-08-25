<template>
  <el-card>
    <div class="toolbar">
      <el-input v-model="keyword" placeholder="按科室名称/HIS ID检索" clearable style="width: 260px" @keyup.enter="load(1)" />
      <el-button type="primary" @click="load(1)">查询</el-button>
      <el-button v-permission="'department.create'" type="primary" @click="openCreate">新增科室</el-button>
    </div>

    <el-table :data="departments" border stripe>
      <el-table-column prop="name" label="科室名称" />
      <el-table-column prop="his_id" label="HIS ID">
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
          <el-button v-permission="'department.edit'" size="small" @click="openEdit(row)">编辑</el-button>
          <el-button
            v-if="row.status === 'enabled'"
            v-permission="'department.disable'"
            size="small"
            type="danger"
            @click="toggleStatus(row, 'disabled')"
          >
            停用
          </el-button>
          <el-button v-else v-permission="'department.disable'" size="small" type="success" @click="toggleStatus(row, 'enabled')">
            启用
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-pagination class="pager" layout="total, prev, pager, next" :total="total" :page-size="pageSize" :current-page="page" @current-change="load" />

    <el-dialog v-model="dialogVisible" :title="editing ? '编辑科室' : '新增科室'" width="420px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="科室名称" required><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="HIS ID">
          <el-input v-model="form.his_id" placeholder="与HIS同步时用于关联的外部ID（可留空）" />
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
import { createDepartmentApi, listDepartmentsApi, setDepartmentStatusApi, updateDepartmentApi } from '../api/departments'
import type { DepartmentItem } from '../api/types'

const departments = ref<DepartmentItem[]>([])
const keyword = ref('')
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const dialogVisible = ref(false)
const editing = ref<DepartmentItem | null>(null)
const saving = ref(false)

const emptyForm = () => ({ name: '', his_id: '' })
const form = reactive(emptyForm())

async function load(p = page.value) {
  page.value = p
  const data = await listDepartmentsApi({ page: p, page_size: pageSize.value, keyword: keyword.value || undefined })
  departments.value = data.items
  total.value = data.total
}

function openCreate() {
  editing.value = null
  Object.assign(form, emptyForm())
  dialogVisible.value = true
}
function openEdit(row: DepartmentItem) {
  editing.value = row
  Object.assign(form, { name: row.name, his_id: row.his_id || '' })
  dialogVisible.value = true
}

async function save() {
  if (!form.name) {
    ElMessage.warning('科室名称必填')
    return
  }
  saving.value = true
  try {
    const payload = { name: form.name, his_id: form.his_id || null }
    if (editing.value) await updateDepartmentApi(editing.value.id, payload)
    else await createDepartmentApi(payload)
    ElMessage.success('已保存')
    dialogVisible.value = false
    await load()
  } catch (err) {
    ElMessage.error(errorMessage(err))
  } finally {
    saving.value = false
  }
}

async function toggleStatus(row: DepartmentItem, status: 'enabled' | 'disabled') {
  try {
    await ElMessageBox.confirm('确认更新该科室的启用状态？', '提示')
  } catch {
    return
  }
  try {
    await setDepartmentStatusApi(row.id, status)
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
