<template>
  <el-card>
    <div class="toolbar">
      <el-button v-permission="'schedule.create'" type="primary" @click="openTemplateDialog">新增周模板</el-button>
      <el-button v-permission="'schedule.view'" @click="showTemplates = !showTemplates">模板管理</el-button>
    </div>

    <el-collapse-transition>
      <div v-if="showTemplates" class="templates">
        <el-table :data="templates" border size="small">
          <el-table-column prop="name" label="模板名" />
          <el-table-column prop="day_count" label="班次数" width="90" />
          <el-table-column label="操作" width="240">
            <template #default="{ row }">
              <el-button size="small" @click="openApply(row)">应用到日期范围</el-button>
              <el-button size="small" @click="editTemplate(row)">编辑</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-collapse-transition>

    <el-row :gutter="16">
      <!-- 左侧：整月日历 -->
      <el-col :span="11">
        <el-calendar v-model="calendarModel">
          <template #date-cell="{ data }">
            <div class="cal-cell">
              <span class="day-num">{{ Number(data.day.split('-')[2]) }}</span>
              <span v-if="daySummary(data.day)" class="sum">
                <span>{{ fmtHours(daySummary(data.day).hours) }}</span>
                <span>{{ daySummary(data.day).doctors }}人</span>
              </span>
            </div>
          </template>
        </el-calendar>
      </el-col>

      <!-- 右侧：选中日期排班网格 -->
      <el-col :span="13">
        <div class="day-header">
          <strong>{{ selectedDate }} 排班详情</strong>
          <div class="header-ops">
            <span class="hint">彩色小格为医生已排班时段（颜色对应各医生），点击可编辑</span>
            <el-button v-permission="'schedule.edit'" size="small" type="primary" @click="openSlotDialog()">
              ＋新增时段
            </el-button>
          </div>
        </div>
        <div v-if="selectedSlots.length" class="sched-grid" :style="gridStyle">
          <div class="grid-corner"></div>
          <div v-for="d in gridDoctors" :key="'h' + d.id" class="grid-head" :title="d.name">
            <span class="doc-dot" :style="{ background: d.color }"></span>{{ d.name }}
          </div>
          <template v-for="row in gridRows" :key="'r' + row.start">
            <div class="grid-time">{{ row.label }}</div>
            <div
              v-for="d in gridDoctors"
              :key="'c' + d.id + '-' + row.start"
              class="grid-cell"
              :class="{ on: doctorScheduled(d.id, row.start) }"
              :style="cellBg(d, row.start)"
              :title="cellTitle(d, row.start)"
              @click="cellClick(d.id, row.start)"
            ></div>
          </template>
        </div>
        <el-empty v-else description="该日期暂无排班时段" :image-size="60" />
      </el-col>
    </el-row>

    <!-- 模板编辑 -->
    <el-dialog v-model="templateDialog" :title="editingTemplate ? '编辑周模板' : '新增周模板'" width="680px">
      <el-form label-width="80px">
        <el-form-item label="模板名"><el-input v-model="templateForm.name" /></el-form-item>
        <el-form-item label="班次">
          <div v-for="(d, i) in templateForm.days" :key="i" class="day-row">
            <el-select v-model="d.weekday" placeholder="星期" style="width: 100px">
              <el-option v-for="w in 7" :key="w" :label="'周' + ['一','二','三','四','五','六','日'][w - 1]" :value="w" />
            </el-select>
            <el-time-picker v-model="d.start_time" format="HH:mm" value-format="HH:mm" placeholder="开始" style="width: 105px" />
            <el-time-picker v-model="d.end_time" format="HH:mm" value-format="HH:mm" placeholder="结束" style="width: 105px" />
            <el-select v-model="d.doctor_ids" multiple placeholder="值班医生（可多选）" style="flex: 1; min-width: 160px">
              <el-option v-for="doc in onlineDoctors" :key="doc.id" :label="doc.name" :value="doc.id" />
            </el-select>
            <el-button link type="danger" @click="templateForm.days.splice(i, 1)">删除</el-button>
          </div>
          <el-button size="small" @click="templateForm.days.push({ weekday: 1, start_time: '08:00', end_time: '12:00', doctor_ids: [] })">+ 添加班次</el-button>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="templateDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveTemplate">保存</el-button>
      </template>
    </el-dialog>

    <!-- 应用模板 -->
    <el-dialog v-model="applyDialog" title="应用模板到日期范围" width="480px">
      <el-alert type="warning" :closable="false" title="应用将按模板覆盖范围内原有排班，覆盖前请确认" class="apply-alert" />
      <el-form label-width="80px">
        <el-form-item label="模板">{{ applyForm.name }}</el-form-item>
        <el-form-item label="范围">
          <el-date-picker v-model="applyForm.range" type="daterange" value-format="YYYY-MM-DD" range-separator="至" style="width: 100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="applyDialog = false">取消</el-button>
        <el-button type="primary" :loading="applying" @click="doApply">确认覆盖并应用</el-button>
      </template>
    </el-dialog>

    <!-- 单日时段新增/编辑 -->
    <el-dialog v-model="slotDialog" :title="slotForm.id ? '编辑时段' : '新增时段'" width="420px">
      <el-form label-width="90px">
        <el-form-item label="日期">{{ selectedDate }}</el-form-item>
        <el-form-item label="开始时间">
          <el-time-picker v-model="slotForm.start_time" format="HH:mm" value-format="HH:mm" placeholder="开始" style="width: 100%" />
        </el-form-item>
        <el-form-item label="结束时间">
          <el-time-picker v-model="slotForm.end_time" format="HH:mm" value-format="HH:mm" placeholder="结束" style="width: 100%" />
        </el-form-item>
        <el-form-item label="值班医生">
          <el-select v-model="slotForm.doctor_ids" multiple placeholder="可多选" style="width: 100%">
            <el-option v-for="doc in onlineDoctors" :key="doc.id" :label="doc.name" :value="doc.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button v-if="slotForm.id" type="danger" @click="deleteSlot(slotForm.id)">删除该时段</el-button>
        <el-button @click="slotDialog = false">取消</el-button>
        <el-button type="primary" :loading="savingSlot" @click="saveSlot">保存</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup lang="ts">
import { ElMessage, ElMessageBox } from 'element-plus'
import { computed, onMounted, reactive, ref, watch } from 'vue'

import { errorMessage } from '../api/client'
import { listDoctorsApi } from '../api/doctors'
import {
  applyTemplateApi, createSlotApi, createTemplateApi, deleteSlotApi, getTemplateApi,
  listSchedulesApi, listTemplatesApi, updateSlotApi, updateTemplateApi,
} from '../api/schedules'
import type { DoctorItem, ScheduleItem, ScheduleTemplateDetail, ScheduleTemplateItem } from '../api/types'

const today = new Date()
const selectedDate = ref(formatLocalDate(today))

function formatLocalDate(d: Date): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

// el-calendar's v-model is a Date object; keep selectedDate as "YYYY-MM-DD" string.
const calendarModel = computed({
  get: () => new Date(`${selectedDate.value}T00:00:00`),
  set: (d: Date) => {
    selectedDate.value = formatLocalDate(d)
  },
})

const monthSchedules = ref<ScheduleItem[]>([])
const templates = ref<ScheduleTemplateItem[]>([])
const onlineDoctors = ref<DoctorItem[]>([])
const showTemplates = ref(false)

const templateDialog = ref(false)
const applyDialog = ref(false)
const slotDialog = ref(false)
const saving = ref(false)
const applying = ref(false)
const savingSlot = ref(false)
const editingTemplate = ref<ScheduleTemplateDetail | null>(null)

const templateForm = reactive({
  name: '',
  days: [] as { weekday: number; start_time: string; end_time: string; doctor_ids: number[] }[],
})
const applyForm = reactive({ id: 0, name: '', range: [] as string[] })
const slotForm = reactive({ id: null as number | null, start_time: '08:00', end_time: '12:00', doctor_ids: [] as number[] })

const selectedSlots = computed(() =>
  monthSchedules.value
    .filter((s) => s.date === selectedDate.value)
    .sort((a, b) => a.start_time.localeCompare(b.start_time) || a.end_time.localeCompare(b.end_time)),
)

// ---- 排班网格展示（时间轴 × 医生列） ----
function toMin(t: string): number {
  const [h, m] = t.split(':').map(Number)
  return h * 60 + m
}

function timeLabel(m: number): string {
  return `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`
}

const axis = computed(() => {
  // 默认显示 08:00-21:00；排班超出该窗口时自动扩展
  let minS = 8 * 60
  let maxE = 21 * 60
  for (const s of selectedSlots.value) {
    minS = Math.min(minS, toMin(s.start_time))
    maxE = Math.max(maxE, toMin(s.end_time))
  }
  return {
    start: Math.max(0, Math.floor(minS / 30) * 30),
    end: Math.min(24 * 60, Math.ceil(maxE / 30) * 30),
  }
})

const DOCTOR_COLORS = ['#67c23a', '#409eff', '#e6a23c', '#f56c6c', '#7957d5', '#00bcd4', '#ff8a65', '#26a69a']

const gridDoctors = computed(() => {
  const map = new Map<number, string>()
  for (const s of selectedSlots.value) {
    for (const d of s.doctors) if (!map.has(d.id)) map.set(d.id, d.name)
  }
  return [...map.entries()]
    .map(([id, name], i) => ({ id, name, color: DOCTOR_COLORS[i % DOCTOR_COLORS.length] }))
    .sort((a, b) => a.name.localeCompare(b.name, 'zh'))
})

const gridRows = computed(() => {
  const rows: { label: string; start: number }[] = []
  for (let m = axis.value.start; m < axis.value.end; m += 30) rows.push({ label: timeLabel(m), start: m })
  return rows
})

const gridStyle = computed(() => {
  const bodyPx = Math.min(gridRows.value.length * 22, 476)
  return {
    gridTemplateColumns: `52px repeat(${gridDoctors.value.length}, 1fr)`,
    gridTemplateRows: `24px repeat(${gridRows.value.length}, 1fr)`,
    height: `${24 + bodyPx}px`,
  }
})

function doctorScheduled(docId: number, rowStart: number): boolean {
  return selectedSlots.value.some(
    (s) => s.doctors.some((d) => d.id === docId) && toMin(s.start_time) <= rowStart && rowStart < toMin(s.end_time),
  )
}

function cellBg(d: { id: number; color: string }, rowStart: number) {
  return { backgroundColor: doctorScheduled(d.id, rowStart) ? d.color : undefined }
}

function cellTitle(d: { id: number; name: string }, rowStart: number): string {
  const slot = selectedSlots.value.find(
    (s) => s.doctors.some((x) => x.id === d.id) && toMin(s.start_time) <= rowStart && rowStart < toMin(s.end_time),
  )
  return slot ? `${slot.start_time}-${slot.end_time} ${d.name}` : ''
}

function cellClick(docId: number, rowStart: number) {
  const slot = selectedSlots.value.find(
    (s) => s.doctors.some((d) => d.id === docId) && toMin(s.start_time) <= rowStart && rowStart < toMin(s.end_time),
  )
  if (slot) openSlotDialog(slot)
}

// ---- 日历汇总（当天覆盖时长 + 已排班医生数） ----
function coverageHours(slots: ScheduleItem[]): number {
  const ivs = slots
    .map((s) => [toMin(s.start_time), toMin(s.end_time)] as [number, number])
    .sort((a, b) => a[0] - b[0] || a[1] - b[1])
  let total = 0
  let curS = -1
  let curE = -1
  for (const [s, e] of ivs) {
    if (curE === -1 || s > curE) {
      if (curE !== -1) total += curE - curS
      curS = s
      curE = e
    } else {
      curE = Math.max(curE, e)
    }
  }
  if (curE !== -1) total += curE - curS
  return total / 60
}

const daySummaryByDate = computed(() => {
  const byDate = new Map<string, ScheduleItem[]>()
  for (const s of monthSchedules.value) {
    if (!byDate.has(s.date)) byDate.set(s.date, [])
    byDate.get(s.date)!.push(s)
  }
  const map = new Map<string, { hours: number; doctors: number }>()
  for (const [date, slots] of byDate) {
    const doctors = new Set(slots.flatMap((s) => s.doctors.map((d) => d.id))).size
    map.set(date, { hours: coverageHours(slots), doctors })
  }
  return map
})

function daySummary(d: string): { hours: number; doctors: number } | undefined {
  return daySummaryByDate.value.get(d)
}

function fmtHours(h: number): string {
  return (Number.isInteger(h) ? h : h.toFixed(1)) + 'h'
}

async function loadMonth(dt = selectedDate.value) {
  const first = new Date(dt + 'T00:00:00')
  const start = new Date(first.getFullYear(), first.getMonth(), 1)
  const end = new Date(first.getFullYear(), first.getMonth() + 1, 0)
  const s = formatLocalDate(start)
  const e = formatLocalDate(end)
  try {
    monthSchedules.value = (await listSchedulesApi({ start_date: s, end_date: e })).items
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}

watch(selectedDate, (dt) => {
  loadMonth(dt)
  slotForm.doctor_ids = []
})

async function loadTemplates() {
  try {
    templates.value = (await listTemplatesApi({ page_size: 100 })).items
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}

async function loadDoctors() {
  try {
    onlineDoctors.value = (await listDoctorsApi({ page_size: 100 })).items.filter((d) => d.can_online)
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}

function openTemplateDialog() {
  editingTemplate.value = null
  templateForm.name = ''
  templateForm.days = []
  templateDialog.value = true
}

async function editTemplate(row: ScheduleTemplateItem) {
  try {
    const detail = await getTemplateApi(row.id)
    editingTemplate.value = detail
    templateForm.name = detail.name
    templateForm.days = detail.days.map((d) => ({
      weekday: d.weekday,
      start_time: d.start_time,
      end_time: d.end_time,
      doctor_ids: d.doctors.map((x) => x.id),
    }))
    templateDialog.value = true
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}

async function saveTemplate() {
  if (!templateForm.name || !templateForm.days.length) {
    ElMessage.warning('模板名与至少一个班次必填')
    return
  }
  if (templateForm.days.some((d) => d.start_time >= d.end_time)) {
    ElMessage.warning('时段结束时间须晚于开始时间')
    return
  }
  saving.value = true
  try {
    const payload = { name: templateForm.name, days: templateForm.days }
    if (editingTemplate.value) await updateTemplateApi(editingTemplate.value.id, payload)
    else await createTemplateApi(payload)
    ElMessage.success('已保存')
    templateDialog.value = false
    await loadTemplates()
  } catch (err) {
    ElMessage.error(errorMessage(err))
  } finally {
    saving.value = false
  }
}

function openApply(row: ScheduleTemplateItem) {
  applyForm.id = row.id
  applyForm.name = row.name
  applyForm.range = []
  applyDialog.value = true
}

async function doApply() {
  if (applyForm.range.length !== 2) {
    ElMessage.warning('请选择日期范围')
    return
  }
  applying.value = true
  try {
    const r = await applyTemplateApi(applyForm.id, {
      start_date: applyForm.range[0], end_date: applyForm.range[1], overwrite: true,
    })
    ElMessage.success(`已应用 ${r.applied_days} 天${r.conflicts ? `，跳过冲突 ${r.conflicts} 天` : ''}`)
    applyDialog.value = false
    await loadMonth()
  } catch (err) {
    ElMessage.error(errorMessage(err))
  } finally {
    applying.value = false
  }
}

function openSlotDialog(slot?: ScheduleItem) {
  if (slot) {
    slotForm.id = slot.id
    slotForm.start_time = slot.start_time
    slotForm.end_time = slot.end_time
    slotForm.doctor_ids = slot.doctors.map((d) => d.id)
  } else {
    slotForm.id = null
    slotForm.start_time = '08:00'
    slotForm.end_time = '12:00'
    slotForm.doctor_ids = []
  }
  slotDialog.value = true
}

async function saveSlot() {
  if (slotForm.start_time >= slotForm.end_time) {
    ElMessage.warning('结束时间须晚于开始时间')
    return
  }
  const payload = {
    start_time: slotForm.start_time,
    end_time: slotForm.end_time,
    doctor_ids: slotForm.doctor_ids,
  }
  // 编辑既有时段：直接更新
  if (slotForm.id) {
    savingSlot.value = true
    try {
      await updateSlotApi(slotForm.id, payload)
      ElMessage.success('已保存')
      slotDialog.value = false
      await loadMonth()
    } catch (err) {
      ElMessage.error(errorMessage(err))
    } finally {
      savingSlot.value = false
    }
    return
  }
  // 新增时段：与当天既有时段比对，避免 409 后再失败
  const exact = selectedSlots.value.find(
    (s) => s.start_time === slotForm.start_time && s.end_time === slotForm.end_time,
  )
  if (exact) {
    const existing = exact.doctors.map((d) => d.name).join('、') || '未安排医生'
    try {
      await ElMessageBox.confirm(
        `该时段 ${slotForm.start_time}–${slotForm.end_time} 已有排班（${existing}）。是否将所选医生加入该时段？`,
        '提示',
        { type: 'warning' },
      )
    } catch {
      return // 取消合并
    }
    savingSlot.value = true
    try {
      const doctor_ids = [...new Set([...exact.doctors.map((d) => d.id), ...slotForm.doctor_ids])]
      await updateSlotApi(exact.id, { ...payload, doctor_ids })
      ElMessage.success('已加入该时段')
      slotDialog.value = false
      await loadMonth()
    } catch (err) {
      ElMessage.error(errorMessage(err))
    } finally {
      savingSlot.value = false
    }
    return
  }
  savingSlot.value = true
  try {
    await createSlotApi(selectedDate.value, payload)
    ElMessage.success('已保存')
    slotDialog.value = false
    await loadMonth()
  } catch (err) {
    ElMessage.error(errorMessage(err))
  } finally {
    savingSlot.value = false
  }
}

async function deleteSlot(slotId: number) {
  const slot = selectedSlots.value.find((s) => s.id === slotId)
  if (!slot) return
  try {
    await ElMessageBox.confirm(
      `确认删除 ${slot.start_time}–${slot.end_time} 时段？`,
      '提示',
      { type: 'warning' },
    )
    await deleteSlotApi(slot.id)
    ElMessage.success('已删除')
    slotDialog.value = false
    await loadMonth()
  } catch (err) {
    if (err === 'cancel' || err === 'close') return
    ElMessage.error(errorMessage(err))
  }
}

onMounted(() => {
  loadMonth()
  loadTemplates()
  loadDoctors()
})
</script>

<style scoped>
.toolbar {
  display: flex;
  gap: 8px;
  margin-bottom: 16px;
}
.templates {
  margin-bottom: 16px;
}
.cal-cell {
  position: relative;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
}
.day-num {
  line-height: 1.4;
}
.sum {
  display: flex;
  flex-direction: column;
  align-items: center;
  font-size: 11px;
  color: #409eff;
  margin-top: 2px;
  line-height: 1.3;
}
.day-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}
.header-ops {
  display: flex;
  align-items: center;
  gap: 8px;
}
.hint {
  font-size: 12px;
  color: #999;
}
.sched-grid {
  display: grid;
  border: 1px solid #e4e7ed;
  border-radius: 4px;
  overflow: hidden;
}
.grid-corner,
.grid-head,
.grid-time,
.grid-cell {
  border-right: 1px solid #eee;
  border-bottom: 1px solid #eee;
  box-sizing: border-box;
  min-width: 0;
}
.grid-corner {
  background: #f5f7fa;
}
.grid-head {
  background: #f5f7fa;
  font-weight: 600;
  font-size: 12px;
  text-align: center;
  padding: 2px 4px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.grid-time {
  font-size: 11px;
  color: #999;
  text-align: right;
  padding-right: 6px;
  display: flex;
  align-items: center;
  justify-content: flex-end;
}
.grid-cell {
  background: #fff;
}
.grid-cell.on {
  cursor: pointer;
}
.grid-cell.on:hover {
  opacity: 0.75;
}
.doc-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 4px;
  vertical-align: middle;
}
.day-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}
.apply-alert {
  margin-bottom: 12px;
}
</style>
