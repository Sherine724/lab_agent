<template>
  <div>
    <el-card>
      <template #header>
        <div style="font-size: 16px; font-weight: bold">
          <span>我的预约</span>
        </div>
      </template>
      <div style="margin-bottom: 10px">
        <el-select
          v-model="params.status"
          placeholder="按状态筛选"
          clearable
          style="width: 160px; margin-right: 8px"
          @change="handleSearch"
        >
          <el-option
            v-for="(item, value) in STATUS_MAP"
            :key="value"
            :label="item.text"
            :value="Number(value)"
          />
        </el-select>
        <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
      </div>
      <el-table
        :header-cell-style="{ backgroundColor: '#f5f5f5', color: '#444' }"
        :data="tableData"
        style="width: 100%"
        v-loading="loading"
      >
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column label="类型" width="90">
          <template #default="{ row }">
            <el-tag :type="row.target_type === 'lab' ? 'primary' : 'warning'">
              {{ row.target_type === 'lab' ? '实验室' : '设备' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="lab_name" label="实验室" width="150" />
        <el-table-column label="设备" width="150">
          <template #default="{ row }">
            {{ row.equipment_name || '—' }}
          </template>
        </el-table-column>
        <el-table-column label="预约时段" min-width="280">
          <template #default="{ row }">
            {{ formatTime(row.start_time) }} ~ {{ formatTime(row.end_time) }}
          </template>
        </el-table-column>
        <el-table-column prop="purpose" label="用途" min-width="120">
          <template #default="{ row }">
            {{ row.purpose || '—' }}
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="STATUS_MAP[row.status]?.type">
              {{ STATUS_MAP[row.status]?.text }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="审核意见" min-width="120">
          <template #default="{ row }">
            {{ row.review_comment || '—' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="row.status === 1 || row.status === 2"
              link
              type="primary"
              @click="openEditDialog(row)"
              >修改</el-button
            >
            <el-button
              v-if="row.status === 1 || row.status === 2"
              link
              type="warning"
              @click="handleCancel(row)"
              >取消</el-button
            >
            <el-button link type="danger" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div>
        <el-pagination
          background
          layout="prev,pager,next,total"
          :total="total"
          :page-size="params.pageSize"
          :current-page="params.page"
          @current-change="handlePageChange"
        ></el-pagination>
      </div>
    </el-card>

    <el-dialog v-model="editDialogVisible" title="修改预约" width="480">
      <el-alert
        title="修改后预约将重新进入待审核状态"
        type="info"
        :closable="false"
        style="margin-bottom: 16px"
      />
      <el-form ref="editFormRef" :rules="editRules" :model="editForm" label-width="90px">
        <el-form-item label="预约对象">
          <span>{{ editForm.targetName }}</span>
        </el-form-item>
        <el-form-item label="预约时段" prop="timeRange">
          <el-date-picker
            v-model="editForm.timeRange"
            type="datetimerange"
            range-separator="至"
            start-placeholder="开始时间"
            end-placeholder="结束时间"
            value-format="YYYY-MM-DD HH:mm:ss"
            :disabled-date="disabledDate"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="预约用途" prop="purpose">
          <el-input
            v-model="editForm.purpose"
            type="textarea"
            :rows="3"
            maxlength="200"
            show-word-limit
            placeholder="请输入预约用途（选填）"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleEditSubmit"
          >保存修改</el-button
        >
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { Search } from '@element-plus/icons-vue'
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  getMyReservationPageApi,
  cancelReservationApi,
  updateReservationApi,
  deleteReservationApi
} from '@/api/reservation'

//状态字典：0-已取消，1-待审核，2-已通过，3-已拒绝
const STATUS_MAP = {
  0: { text: '已取消', type: 'info' },
  1: { text: '待审核', type: 'warning' },
  2: { text: '已通过', type: 'success' },
  3: { text: '已拒绝', type: 'danger' }
}

const loading = ref(false)
const tableData = ref([])
const total = ref(0)
const params = reactive({
  page: 1,
  pageSize: 10,
  status: null
})

//后端返回ISO格式（2026-11-03T10:00:00），替换T方便阅读
const formatTime = (time) => {
  return time ? time.replace('T', ' ').slice(0, 16) : ''
}

//今天之前的日期直接置灰不可选
const disabledDate = (date) => {
  return date.getTime() < Date.now() - 24 * 60 * 60 * 1000
}

const loadList = async () => {
  loading.value = true
  try {
    const res = await getMyReservationPageApi(params)
    tableData.value = res.data.list
    total.value = res.data.total
  } catch (e) {
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  params.page = 1
  loadList()
}

const handlePageChange = (page) => {
  params.page = page
  loadList()
}

const handleCancel = (row) => {
  ElMessageBox.confirm(`确定取消 ${formatTime(row.start_time)} 的预约吗？`, '提示', {
    type: 'warning'
  })
    .then(async () => {
      await cancelReservationApi(row.id)
      ElMessage.success('取消预约成功')
      loadList()
    })
    .catch(() => {})
}

const handleDelete = (row) => {
  ElMessageBox.confirm('删除后记录不可恢复，确定删除这条预约吗？', '提示', {
    type: 'warning'
  })
    .then(async () => {
      await deleteReservationApi(row.id)
      ElMessage.success('删除预约成功')
      loadList()
    })
    .catch(() => {})
}

//----------修改预约----------
const editDialogVisible = ref(false)
const submitting = ref(false)
const editFormRef = ref()
const editForm = reactive({
  id: null,
  targetName: '',
  timeRange: [],
  purpose: ''
})

const editRules = {
  timeRange: [{ required: true, message: '请选择预约时段', trigger: 'change' }]
}

const openEditDialog = (row) => {
  editForm.id = row.id
  editForm.targetName =
    row.target_type === 'lab'
      ? `${row.lab_name}（实验室）`
      : `${row.lab_name} - ${row.equipment_name}`
  //回填时把ISO格式的T换成空格，和value-format保持一致
  editForm.timeRange = [
    row.start_time.replace('T', ' '),
    row.end_time.replace('T', ' ')
  ]
  editForm.purpose = row.purpose || ''
  editDialogVisible.value = true
}

const handleEditSubmit = async () => {
  const valid = await editFormRef.value.validate().catch(() => false)
  if (!valid) {
    return
  }
  submitting.value = true
  try {
    await updateReservationApi(editForm.id, {
      start_time: editForm.timeRange[0].replace(' ', 'T'),
      end_time: editForm.timeRange[1].replace(' ', 'T'),
      purpose: editForm.purpose || null
    })
    ElMessage.success('修改成功，等待管理员重新审核')
    editDialogVisible.value = false
    loadList()
  } catch (e) {
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  loadList()
})
</script>
