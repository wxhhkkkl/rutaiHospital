<template>
  <el-card>
    <div class="toolbar">
      <el-input v-model="keyword" placeholder="按名称/编码检索" clearable style="width: 240px" @keyup.enter="load(1)" />
      <el-button type="primary" @click="load(1)">查询</el-button>
      <el-button v-permission="'role.create'" type="primary" @click="openCreate">新增角色</el-button>
    </div>

    <el-table :data="roles" border stripe>
      <el-table-column prop="name" label="名称" />
      <el-table-column prop="code" label="编码" />
      <el-table-column label="内置" width="70">
        <template #default="{ row }">
          <el-tag v-if="row.is_system" type="warning">内置</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="数据可见" width="110">
        <template #default="{ row }">
          <el-tag :type="row.data_visibility_level === 'full' ? 'success' : 'info'">
            {{ row.data_visibility_level === 'full' ? '完整' : '脱敏' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.status === 'enabled' ? 'success' : 'danger'">
            {{ row.status === 'enabled' ? '启用' : '停用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="220">
        <template #default="{ row }">
          <el-button v-permission="'role.edit'" size="small" @click="openEdit(row)">编辑</el-button>
          <template v-if="!row.is_system">
            <el-button
              v-if="row.status === 'enabled'"
              v-permission="'role.disable'"
              size="small"
              type="danger"
              @click="toggleStatus(row, 'disabled')"
            >
              停用
            </el-button>
            <el-button v-else v-permission="'role.disable'" size="small" type="success" @click="toggleStatus(row, 'enabled')">
              启用
            </el-button>
          </template>
          <el-tooltip v-else content="系统内置角色不可停用" :disabled="false">
            <span><el-button size="small" disabled>停用</el-button></span>
          </el-tooltip>
        </template>
      </el-table-column>
    </el-table>

    <el-pagination
      class="pager"
      layout="total, prev, pager, next"
      :total="total"
      :page-size="pageSize"
      :current-page="page"
      @current-change="load"
    />

    <el-dialog v-model="dialogVisible" :title="editing ? '编辑角色' : '新增角色'" width="560px">
      <RolePermissionEditor
        ref="editorRef"
        :permission-groups="permissionGroups"
        :model-value="current"
        :is-system="editing?.is_system"
      />
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup lang="ts">
import { ElMessage, ElMessageBox } from 'element-plus'
import { computed, onMounted, ref } from 'vue'

import { errorMessage } from '../api/client'
import { createRoleApi, getRoleApi, listPermissionsApi, listRolesApi, setRoleStatusApi, updateRoleApi } from '../api/roles'
import type { RoleItem } from '../api/types'
import RolePermissionEditor, { type PermissionEditorModel } from '../components/RolePermissionEditor.vue'

const roles = ref<RoleItem[]>([])
const permissionGroups = ref<Record<string, string[]>>({})
const keyword = ref('')
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

const dialogVisible = ref(false)
const editing = ref<RoleItem | null>(null)
const saving = ref(false)
const editorRef = ref<InstanceType<typeof RolePermissionEditor> | null>(null)

const current = computed<PermissionEditorModel>(() => ({
  name: editing.value?.name || '',
  code: editing.value?.code || '',
  description: editing.value?.description || '',
  data_visibility_level: editing.value?.data_visibility_level || 'masked',
  permission_codes: editing.value?.permission_codes || [],
}))

async function load(p = page.value) {
  page.value = p
  const data = await listRolesApi({ page: p, page_size: pageSize.value, keyword: keyword.value || undefined })
  roles.value = data.items
  total.value = data.total
}

async function openCreate() {
  editing.value = null
  dialogVisible.value = true
}
async function openEdit(row: RoleItem) {
  try {
    // 列表接口不含 permission_codes，须拉取详情（GET /roles/{id}）
    editing.value = await getRoleApi(row.id)
  } catch (err) {
    ElMessage.error(errorMessage(err))
    return
  }
  dialogVisible.value = true
}

async function save() {
  const payload = editorRef.value?.model
  if (!payload || !payload.name || !payload.code) {
    ElMessage.warning('名称与编码必填')
    return
  }
  saving.value = true
  try {
    if (editing.value) {
      await updateRoleApi(editing.value.id, payload)
    } else {
      await createRoleApi(payload)
    }
    ElMessage.success('已保存')
    dialogVisible.value = false
    await load()
  } catch (err) {
    ElMessage.error(errorMessage(err))
  } finally {
    saving.value = false
  }
}

async function toggleStatus(row: RoleItem, status: 'enabled' | 'disabled') {
  try {
    await ElMessageBox.confirm(
      status === 'disabled' ? '停用后该角色权限将立即失效，确认停用？' : '确认启用该角色？',
      '提示',
    )
  } catch {
    return
  }
  try {
    await setRoleStatusApi(row.id, status)
    ElMessage.success('已更新')
    await load()
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}

onMounted(async () => {
  try {
    permissionGroups.value = await listPermissionsApi()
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
