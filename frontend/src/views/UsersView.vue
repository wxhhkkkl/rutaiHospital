<template>
  <el-card>
    <div class="toolbar">
      <el-input v-model="keyword" placeholder="按用户名/显示名检索" clearable style="width: 240px" @keyup.enter="load(1)" />
      <el-button type="primary" @click="load(1)">查询</el-button>
      <el-button v-permission="'user.create'" type="primary" @click="openCreate">新增账户</el-button>
    </div>

    <el-table :data="users" border stripe>
      <el-table-column prop="username" label="用户名" />
      <el-table-column prop="display_name" label="显示名" />
      <el-table-column label="内置" width="70">
        <template #default="{ row }">
          <el-tag v-if="row.is_system" type="warning">内置</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="角色" min-width="160">
        <template #default="{ row }">
          <el-tag v-for="rid in row.role_ids" :key="rid" class="role-tag" size="small">
            {{ roleName(rid) }}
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
      <el-table-column label="操作" width="240">
        <template #default="{ row }">
          <el-button v-permission="'user.edit'" size="small" @click="openEdit(row)">编辑</el-button>
          <el-button v-permission="'user.edit'" size="small" @click="resetPassword(row)">重置密码</el-button>
          <template v-if="!row.is_system">
            <el-button
              v-if="row.status === 'enabled'"
              v-permission="'user.disable'"
              size="small"
              type="danger"
              @click="toggleStatus(row, 'disabled')"
            >
              停用
            </el-button>
            <el-button v-else v-permission="'user.disable'" size="small" type="success" @click="toggleStatus(row, 'enabled')">
              启用
            </el-button>
          </template>
          <el-tooltip v-else content="系统内置账户不可停用" :disabled="false">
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

    <el-dialog v-model="dialogVisible" :title="editing ? '编辑账户' : '新增账户'" width="480px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="用户名">
          <el-input v-model="form.username" :disabled="!!editing" />
        </el-form-item>
        <el-form-item v-if="!editing" label="初始密码">
          <el-input v-model="form.password" type="password" show-password />
        </el-form-item>
        <el-form-item label="显示名">
          <el-input v-model="form.display_name" />
        </el-form-item>
        <el-form-item v-if="editing" label="状态">
          <el-select v-model="form.status" :disabled="editing.is_system">
            <el-option label="启用" value="enabled" />
            <el-option label="停用" value="disabled" />
          </el-select>
        </el-form-item>
        <el-form-item label="角色">
          <el-select v-model="form.role_ids" multiple style="width: 100%">
            <el-option v-for="r in roles" :key="r.id" :label="r.name" :value="r.id" />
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
import { listRolesApi } from '../api/roles'
import { createUserApi, listUsersApi, resetPasswordApi, setUserStatusApi, updateUserApi } from '../api/users'
import type { RoleItem, UserItem } from '../api/types'

const users = ref<UserItem[]>([])
const roles = ref<RoleItem[]>([])
const keyword = ref('')
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const dialogVisible = ref(false)
const editing = ref<UserItem | null>(null)
const saving = ref(false)

const emptyForm = () => ({
  username: '',
  display_name: '',
  password: '',
  status: 'enabled' as 'enabled' | 'disabled',
  role_ids: [] as number[],
})
const form = reactive(emptyForm())

function roleName(id: number) {
  return roles.value.find((r) => r.id === id)?.name || `#${id}`
}

async function load(p = page.value) {
  page.value = p
  const data = await listUsersApi({ page: p, page_size: pageSize.value, keyword: keyword.value || undefined })
  users.value = data.items
  total.value = data.total
}

function openCreate() {
  editing.value = null
  Object.assign(form, emptyForm())
  dialogVisible.value = true
}
function openEdit(row: UserItem) {
  editing.value = row
  Object.assign(form, {
    username: row.username,
    display_name: row.display_name,
    password: '',
    status: row.status,
    role_ids: [...row.role_ids],
  })
  dialogVisible.value = true
}

async function save() {
  saving.value = true
  try {
    if (editing.value) {
      await updateUserApi(editing.value.id, {
        display_name: form.display_name,
        status: form.status,
        role_ids: form.role_ids,
      })
    } else {
      await createUserApi({
        username: form.username,
        display_name: form.display_name,
        password: form.password,
        role_ids: form.role_ids,
      })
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

async function toggleStatus(row: UserItem, status: 'enabled' | 'disabled') {
  try {
    await ElMessageBox.confirm(status === 'disabled' ? '确认停用该账户？' : '确认启用该账户？', '提示')
  } catch {
    return
  }
  try {
    await setUserStatusApi(row.id, status)
    ElMessage.success('已更新')
    await load()
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}

async function resetPassword(row: UserItem) {
  try {
    const { value } = await ElMessageBox.prompt('可留空由系统生成临时密码，或输入新密码', '重置密码', {
      inputValidator: (v) => (v && v.length < 8 ? '密码至少 8 位' : true),
    })
    const res = await resetPasswordApi(row.id, value || undefined)
    ElMessageBox.alert(`临时密码：${res.temporary_password}`, '重置成功', { confirmButtonText: '知道了' })
    await load()
  } catch (err) {
    if (err === 'cancel' || err === 'close') return
    ElMessage.error(errorMessage(err))
  }
}

onMounted(async () => {
  try {
    roles.value = (await listRolesApi({ page_size: 100 })).items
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
.role-tag {
  margin-right: 4px;
}
</style>
