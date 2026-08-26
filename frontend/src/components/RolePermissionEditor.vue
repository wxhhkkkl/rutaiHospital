<template>
  <el-form label-width="90px">
    <el-form-item label="角色名称" required>
      <el-input v-model="form.name" />
    </el-form-item>
    <el-form-item label="角色编码" required>
      <el-input v-model="form.code" :disabled="isSystem" />
    </el-form-item>
    <el-form-item label="描述">
      <el-input v-model="form.description" type="textarea" />
    </el-form-item>
    <el-form-item label="数据可见级别">
      <el-select v-model="form.data_visibility_level" :disabled="isSystem">
        <el-option label="脱敏（敏感字段打码）" value="masked" />
        <el-option label="完整（可见全部敏感字段）" value="full" />
      </el-select>
    </el-form-item>
    <el-form-item label="权限">
      <el-checkbox-group v-model="selectedCodes" class="perms">
        <template v-for="(actions, module) in permissionGroups" :key="module">
          <div class="module">
            <strong>{{ moduleLabel(module) }}</strong>
            <el-checkbox
              v-for="action in actions"
              :key="`${module}.${action}`"
              :value="`${module}.${action}`"
            >
              {{ moduleLabel(module) }}-{{ actionLabel(action) }}
            </el-checkbox>
          </div>
        </template>
      </el-checkbox-group>
    </el-form-item>
  </el-form>
</template>

<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'

export interface PermissionEditorModel {
  name: string
  code: string
  description: string
  data_visibility_level: 'full' | 'masked'
  permission_codes: string[]
}

const props = defineProps<{
  permissionGroups: Record<string, string[]>
  modelValue: PermissionEditorModel
  isSystem?: boolean
}>()

const form = reactive<Omit<PermissionEditorModel, 'permission_codes'>>({
  name: props.modelValue.name,
  code: props.modelValue.code,
  description: props.modelValue.description,
  data_visibility_level: props.modelValue.data_visibility_level,
})
const selectedCodes = ref<string[]>([...props.modelValue.permission_codes])

watch(
  () => props.modelValue,
  (v) => {
    form.name = v.name
    form.code = v.code
    form.description = v.description
    form.data_visibility_level = v.data_visibility_level
    selectedCodes.value = [...v.permission_codes]
  },
)

const model = computed<PermissionEditorModel>(() => ({
  ...form,
  permission_codes: [...selectedCodes.value],
}))

defineExpose({ model })

const moduleLabels: Record<string, string> = {
  role: '角色管理',
  user: '账户管理',
  department: '科室管理',
  doctor: '医生管理',
  patient: '患者管理',
  schedule: '排班管理',
  consultation: '问诊管理',
  workbench: '工作台',
  audit: '审计日志',
}
const actionLabels: Record<string, string> = {
  view: '查看',
  create: '新增',
  edit: '编辑',
  disable: '停用',
}

function moduleLabel(m: string) {
  return moduleLabels[m] || m
}
function actionLabel(a: string) {
  return actionLabels[a] || a
}
</script>

<style scoped>
.perms {
  width: 100%;
}
.module {
  margin-bottom: 8px;
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  align-items: center;
}
</style>
