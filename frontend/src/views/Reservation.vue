<template>
  <div>
    <el-card>
      <template #header>
        <div style="font-size: 16px; font-weight: bold">
          <span>预约审核</span>
        </div>
      </template>
      <div style="margin-bottom: 10px">
        <el-select
          v-model="params.status"
          placeholder="按状态筛选"
          clearable
          style="width: 150px; margin-right: 8px"
          @change="handleSearch"
        >
          <el-option
            v-for="(item, value) in STATUS_MAP"
            :key="value"
            :label="item.text"
            :value="Number(value)"
          />
        </el-select>
        <el-select
          v-model="params.targetType"
          placeholder="按类型筛选"
          clearable
          style="width: 150px; margin-right: 8px"
          @change="handleSearch"
        >
          <el-option label="实验室" value="lab" />
          <el-option label="设备" value="equipment" />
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
        <el-table-column prop="user_name" label="预约人" width="110" />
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
        <el-table-column label="操作" width="130" fixed="right">
          <template #default="{ row }">
            <template v-if="row.status === 1">
              <el-button link type="success" @click="handleApprove(row)">通过</el-button>
              <el-button link type="danger" @click="handleReject(row)">驳回</el-button>
            </template>
            <span v-else style="color: #999">已处理</span>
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
  </div>
</template>

<script setup>
import { Search } from '@element-plus/icons-vue'
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getAdminReservationPageApi, reviewReservationApi } from '@/api/reservation'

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
  status: null,
  targetType: null
})

//后端返回ISO格式（2026-11-03T10:00:00），替换T方便阅读
const formatTime = (time) => {
  return time ? time.replace('T', ' ').slice(0, 16) : ''
}

const loadList = async () => {
  loading.value = true
  try {
    const res = await getAdminReservationPageApi(params)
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

const handleApprove = (row) => {
  ElMessageBox.confirm(
    `确定通过 ${row.user_name} 对「${row.equipment_name || row.lab_name}」的预约吗？`,
    '审核确认',
    { type: 'warning' }
  )
    .then(async () => {
      await reviewReservationApi(row.id, { approve: true, review_comment: null })
      ElMessage.success('已通过该预约')
      loadList()
    })
    .catch(() => {})
}

const handleReject = (row) => {
  //驳回时用prompt收集审核意见，允许留空
  ElMessageBox.prompt(`驳回 ${row.user_name} 的预约，可填写审核意见告知原因`, '驳回预约', {
    inputPlaceholder: '请输入驳回原因（选填）',
    inputValidator: (value) => (value && value.length > 200 ? '意见不能超过200字' : true),
    type: 'warning'
  })
    .then(async ({ value }) => {
      await reviewReservationApi(row.id, { approve: false, review_comment: value || null })
      ElMessage.success('已驳回该预约')
      loadList()
    })
    .catch(() => {})
}

onMounted(() => {
  loadList()
})
</script>
