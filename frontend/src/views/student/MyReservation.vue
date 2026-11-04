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
          <el-option label="已预约" :value="1" />
          <el-option label="已取消" :value="0" />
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
        <el-table-column prop="lab_name" label="实验室" width="160" />
        <el-table-column label="设备" width="160">
          <template #default="{ row }">
            {{ row.equipment_name || '—' }}
          </template>
        </el-table-column>
        <el-table-column label="预约时段" min-width="300">
          <template #default="{ row }">
            {{ formatTime(row.start_time) }} ~ {{ formatTime(row.end_time) }}
          </template>
        </el-table-column>
        <el-table-column prop="purpose" label="用途" min-width="140">
          <template #default="{ row }">
            {{ row.purpose || '—' }}
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'info'">
              {{ row.status === 1 ? '已预约' : '已取消' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="90">
          <template #default="{ row }">
            <el-button
              v-if="row.status === 1"
              link
              type="danger"
              @click="handleCancel(row)"
              >取消</el-button
            >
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
import { getMyReservationPageApi, cancelReservationApi } from '@/api/reservation'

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
  ElMessageBox.confirm(
    `确定取消 ${row.start_time.replace('T', ' ').slice(0, 16)} 的预约吗？`,
    '提示',
    { type: 'warning' }
  )
    .then(async () => {
      await cancelReservationApi(row.id)
      ElMessage.success('取消预约成功')
      loadList()
    })
    .catch(() => {})
}

onMounted(() => {
  loadList()
})
</script>
