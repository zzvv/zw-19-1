<template>
  <div>
    <div class="toolbar">
      <el-button
        type="primary"
        @click="openCreateDialog()"
        v-if="userStore.isAdmin || userStore.userInfo?.role === 'manager' || userStore.userInfo?.role === 'receptionist'"
      >
        <el-icon><Plus /></el-icon> 新建清洁任务
      </el-button>
      <el-select v-model="filterStatus" placeholder="状态筛选" clearable style="width: 140px; margin-left: 12px;">
        <el-option label="待打扫" value="pending" />
        <el-option label="打扫中" value="cleaning" />
        <el-option label="已完成" value="completed" />
        <el-option label="已查房" value="inspected" />
      </el-select>
      <el-select
        v-if="userStore.userInfo?.role !== 'housekeeper'"
        v-model="filterCleaner"
        placeholder="保洁员筛选"
        clearable
        style="width: 160px; margin-left: 12px;"
      >
        <el-option v-for="c in cleaners" :key="c.id" :label="c.real_name || c.username" :value="c.id" />
      </el-select>
      <el-button style="margin-left: 12px;" @click="load">
        <el-icon><Refresh /></el-icon> 刷新
      </el-button>
    </div>

    <el-row :gutter="16" class="stats">
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card pending">
          <div class="stat-num">{{ stats.pending }}</div>
          <div class="stat-label">待打扫</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card cleaning">
          <div class="stat-num">{{ stats.cleaning }}</div>
          <div class="stat-label">打扫中</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card completed">
          <div class="stat-num">{{ stats.completed }}</div>
          <div class="stat-label">已完成</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card inspected">
          <div class="stat-num">{{ stats.inspected }}</div>
          <div class="stat-label">已查房</div>
        </el-card>
      </el-col>
    </el-row>

    <el-table :data="filteredList" size="small" border>
      <el-table-column prop="room.room_no" label="房间号" width="100" />
      <el-table-column prop="room.room_type.name" label="房型" width="120" />
      <el-table-column prop="room.floor" label="楼层" width="80" />
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" size="small">{{ statusText(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="负责保洁员" width="120">
        <template #default="{ row }">
          {{ row.cleaner ? (row.cleaner.real_name || row.cleaner.username) : '-' }}
        </template>
      </el-table-column>
      <el-table-column label="开始时间" width="160">
        <template #default="{ row }">{{ fmtDateTime(row.start_time) }}</template>
      </el-table-column>
      <el-table-column label="完成时间" width="160">
        <template #default="{ row }">{{ fmtDateTime(row.end_time) }}</template>
      </el-table-column>
      <el-table-column label="查房人" width="100">
        <template #default="{ row }">
          {{ row.inspector ? (row.inspector.real_name || row.inspector.username) : '-' }}
        </template>
      </el-table-column>
      <el-table-column label="查房时间" width="160">
        <template #default="{ row }">{{ fmtDateTime(row.inspect_time) }}</template>
      </el-table-column>
      <el-table-column prop="remark" label="备注" min-width="120" show-overflow-tooltip />
      <el-table-column label="操作" width="280" fixed="right">
        <template #default="{ row }">
          <template v-if="canAssign(row)">
            <el-button size="small" text type="primary" @click="openAssignDialog(row)">指派</el-button>
          </template>
          <template v-if="canStart(row)">
            <el-button size="small" text type="primary" @click="doStart(row)">开始打扫</el-button>
          </template>
          <template v-if="canComplete(row)">
            <el-button size="small" text type="primary" @click="doComplete(row)">完成打扫</el-button>
          </template>
          <template v-if="canInspect(row)">
            <el-button size="small" text type="success" @click="doPass(row)">查房通过</el-button>
            <el-button size="small" text type="danger" @click="openFailDialog(row)">查房不通过</el-button>
          </template>
          <el-button
            v-if="userStore.isAdmin || userStore.userInfo?.role === 'manager'"
            size="small"
            text
            type="danger"
            @click="remove(row.id)"
          >
            删除
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="createDialogVisible" title="新建清洁任务" width="480px">
      <el-form :model="createForm" label-width="80px">
        <el-form-item label="房间">
          <el-select v-model="createForm.room_id" filterable style="width: 100%">
            <el-option v-for="r in availableRooms" :key="r.id" :label="r.room_no + ' ' + (r.room_type?.name || '')" :value="r.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="保洁员">
          <el-select v-model="createForm.cleaner_id" clearable style="width: 100%">
            <el-option v-for="c in cleaners" :key="c.id" :label="c.real_name || c.username" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="createForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitCreate">创建</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="assignDialogVisible" title="指派保洁员" width="400px">
      <el-form :model="assignForm" label-width="80px">
        <el-form-item label="保洁员">
          <el-select v-model="assignForm.cleaner_id" style="width: 100%">
            <el-option v-for="c in cleaners" :key="c.id" :label="c.real_name || c.username" :value="c.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="assignDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitAssign">确认</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="failDialogVisible" title="查房不通过" width="400px">
      <el-form :model="failForm" label-width="80px">
        <el-form-item label="原因">
          <el-input v-model="failForm.remark" type="textarea" :rows="3" placeholder="请填写不合格原因" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="failDialogVisible = false">取消</el-button>
        <el-button type="danger" @click="submitFail">确认不通过</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  listCleaningTasks,
  listCleaners,
  createCleaningTask,
  assignCleaner,
  startCleaning,
  completeCleaning,
  passInspection,
  failInspection,
  deleteCleaningTask
} from '../api/cleaning.js'
import { listRooms } from '../api/room.js'
import { useUserStore } from '../stores/user.js'

const userStore = useUserStore()
const list = ref([])
const cleaners = ref([])
const rooms = ref([])
const filterStatus = ref('')
const filterCleaner = ref('')

const createDialogVisible = ref(false)
const createForm = ref({ room_id: null, cleaner_id: null, remark: '' })

const assignDialogVisible = ref(false)
const assignForm = ref({ cleaner_id: null })
const assignTarget = ref(null)

const failDialogVisible = ref(false)
const failForm = ref({ remark: '' })
const failTarget = ref(null)

const availableRooms = computed(() => {
  const usedRoomIds = list.value
    .filter(t => ['pending', 'cleaning', 'completed'].includes(t.status))
    .map(t => t.room_id)
  return rooms.value.filter(r => !usedRoomIds.includes(r.id) || r.status === 'cleaning')
})

const roleScopedList = computed(() => {
  if (userStore.userInfo?.role === 'housekeeper') {
    return list.value.filter(t => t.cleaner_id === userStore.userInfo.id)
  }
  return list.value
})

const filteredList = computed(() => {
  let res = roleScopedList.value
  if (filterStatus.value) res = res.filter(t => t.status === filterStatus.value)
  if (filterCleaner.value) res = res.filter(t => t.cleaner_id === filterCleaner.value)
  return res
})

const stats = computed(() => {
  const s = { pending: 0, cleaning: 0, completed: 0, inspected: 0 }
  roleScopedList.value.forEach(t => { if (s[t.status] !== undefined) s[t.status]++ })
  return s
})

function statusText(s) {
  const map = { pending: '待打扫', cleaning: '打扫中', completed: '已完成', inspected: '已查房' }
  return map[s] || s
}
function statusType(s) {
  const map = { pending: 'info', cleaning: 'warning', completed: 'primary', inspected: 'success' }
  return map[s] || 'info'
}
function fmtDateTime(d) {
  if (!d) return '-'
  return d.replace('T', ' ').substring(0, 16)
}

function canAssign(row) {
  if (userStore.userInfo?.role === 'housekeeper') return false
  return ['pending', 'completed'].includes(row.status)
}
function canStart(row) {
  if (row.status !== 'pending') return false
  if (!row.cleaner_id) return false
  if (userStore.userInfo?.role === 'housekeeper') {
    return userStore.userInfo.id === row.cleaner_id
  }
  return userStore.isAdmin || userStore.userInfo?.role === 'manager'
}
function canComplete(row) {
  if (row.status !== 'cleaning') return false
  if (userStore.userInfo?.role === 'housekeeper') {
    return userStore.userInfo.id === row.cleaner_id
  }
  return userStore.isAdmin || userStore.userInfo?.role === 'manager'
}
function canInspect(row) {
  if (row.status !== 'completed') return false
  return userStore.isAdmin || userStore.userInfo?.role === 'manager'
}

async function load() {
  list.value = await listCleaningTasks()
  cleaners.value = await listCleaners()
  rooms.value = await listRooms()
}

function openCreateDialog() {
  createForm.value = { room_id: null, cleaner_id: null, remark: '' }
  createDialogVisible.value = true
}
async function submitCreate() {
  if (!createForm.value.room_id) {
    ElMessage.warning('请选择房间')
    return
  }
  await createCleaningTask(createForm.value)
  createDialogVisible.value = false
  ElMessage.success('创建成功')
  await load()
}

function openAssignDialog(row) {
  assignTarget.value = row
  assignForm.value = { cleaner_id: row.cleaner_id || null }
  assignDialogVisible.value = true
}
async function submitAssign() {
  if (!assignForm.value.cleaner_id) {
    ElMessage.warning('请选择保洁员')
    return
  }
  await assignCleaner(assignTarget.value.id, assignForm.value.cleaner_id)
  assignDialogVisible.value = false
  ElMessage.success('指派成功')
  await load()
}

async function doStart(row) {
  await ElMessageBox.confirm(`确认开始打扫 ${row.room?.room_no} 房间？`, '提示', { type: 'warning' })
  await startCleaning(row.id)
  ElMessage.success('已开始打扫')
  await load()
}

async function doComplete(row) {
  await ElMessageBox.confirm(`确认完成 ${row.room?.room_no} 房间的打扫？`, '提示', { type: 'warning' })
  await completeCleaning(row.id)
  ElMessage.success('打扫已完成，等待查房')
  await load()
}

async function doPass(row) {
  await ElMessageBox.confirm(`确认 ${row.room?.room_no} 房间查房通过？房间将恢复可售状态。`, '提示', { type: 'warning' })
  await passInspection(row.id)
  ElMessage.success('查房通过，房间已恢复可售')
  await load()
}

function openFailDialog(row) {
  failTarget.value = row
  failForm.value = { remark: '' }
  failDialogVisible.value = true
}
async function submitFail() {
  if (!failForm.value.remark) {
    ElMessage.warning('请填写不合格原因')
    return
  }
  await failInspection(failTarget.value.id, failForm.value.remark)
  failDialogVisible.value = false
  ElMessage.success('已标记不合格，任务退回待打扫')
  await load()
}

async function remove(id) {
  await ElMessageBox.confirm('确认删除该清洁任务？', '提示', { type: 'warning' })
  await deleteCleaningTask(id)
  ElMessage.success('已删除')
  await load()
}

onMounted(load)
</script>

<style scoped>
.toolbar { margin-bottom: 12px; display: flex; align-items: center; flex-wrap: wrap; gap: 8px; }
.stats { margin-bottom: 16px; }
.stat-card { text-align: center; cursor: default; }
.stat-card .stat-num { font-size: 28px; font-weight: 700; line-height: 1.2; }
.stat-card .stat-label { font-size: 14px; color: #666; margin-top: 4px; }
.stat-card.pending .stat-num { color: #909399; }
.stat-card.cleaning .stat-num { color: #e6a23c; }
.stat-card.completed .stat-num { color: #409eff; }
.stat-card.inspected .stat-num { color: #67c23a; }
</style>
