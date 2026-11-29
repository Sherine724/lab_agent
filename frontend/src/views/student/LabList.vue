<template>
  <div>
    <el-card>
      <template #header>
        <div style="font-size: 16px; font-weight: bold">
          <span>实验室预约</span>
        </div>
      </template>
      <div style="margin-bottom: 16px">
        <el-input
          placeholder="请输入实验室名称查询"
          v-model="params.keywords"
          style="width: 220px; margin-right: 8px"
          clearable
          @keyup.enter="handleSearch"
        >
        </el-input>
        <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
      </div>

      <div v-loading="loading">
        <el-empty v-if="!loading && labList.length === 0" description="暂无可预约的实验室" />
        <el-row :gutter="16">
          <el-col
            v-for="(lab, i) in labList"
            :key="lab.id"
            v-reveal="i"
            :span="8"
            style="margin-bottom: 16px"
          >
            <el-card
              shadow="hover"
              :body-style="{ padding: '0' }"
              class="lab-card"
              @click="goDetail(lab.id)"
            >
              <div class="lab-image-box">
                <img v-if="lab.image" :src="lab.image" class="lab-image" alt="" />
                <div v-else class="lab-image-placeholder">暂无图片</div>
              </div>
              <div style="padding: 12px">
                <div style="font-size: 16px; font-weight: bold">{{ lab.name }}</div>
                <div style="margin-top: 8px; color: #888; font-size: 13px">
                  <el-icon style="vertical-align: -2px"><Location /></el-icon>
                  {{ lab.location || '位置待定' }}
                </div>
                <div style="margin-top: 6px; color: #888; font-size: 13px">
                  <el-icon style="vertical-align: -2px"><User /></el-icon>
                  可容纳 {{ lab.capacity ?? '—' }} 人
                </div>
                <div style="margin-top: 12px; text-align: right">
                  <el-button type="primary" size="small" @click.stop="goDetail(lab.id)"
                    >查看详情 / 预约</el-button
                  >
                </div>
              </div>
            </el-card>
          </el-col>
        </el-row>
      </div>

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
import { Search, Location, User } from '@element-plus/icons-vue'
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getBookableLabPageApi } from '@/api/reservation'

const router = useRouter()

const loading = ref(false)
const labList = ref([])
const total = ref(0)
const params = reactive({
  page: 1,
  pageSize: 9,
  keywords: ''
})

const loadLabList = async () => {
  loading.value = true
  try {
    const res = await getBookableLabPageApi(params)
    labList.value = res.data.list
    total.value = res.data.total
  } catch (e) {
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  params.page = 1
  loadLabList()
}

const handlePageChange = (page) => {
  params.page = page
  loadLabList()
}

const goDetail = (labId) => {
  router.push(`/student/labs/${labId}`)
}

onMounted(() => {
  loadLabList()
})
</script>

<style scoped>
.lab-card {
  cursor: pointer;
}
.lab-image-box {
  height: 160px;
  overflow: hidden;
  background-color: var(--el-fill-color-light);
}
.lab-image {
  width: 100%;
  height: 160px;
  object-fit: cover;
  display: block;
}
.lab-image-placeholder {
  height: 160px;
  display: flex;
  justify-content: center;
  align-items: center;
  color: #bbb;
  font-size: 14px;
}
</style>
