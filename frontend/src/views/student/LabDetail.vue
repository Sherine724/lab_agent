<template>
  <div v-loading="loading">
    <el-page-header style="margin-bottom: 16px" @back="router.back()">
      <template #content>
        <span style="font-size: 16px; font-weight: bold">{{ lab?.name || '实验室详情' }}</span>
      </template>
    </el-page-header>

    <el-card v-if="lab" style="margin-bottom: 16px">
      <div style="display: flex">
        <div class="lab-image-box">
          <img v-if="lab.image" :src="lab.image" class="lab-image" alt="" />
          <div v-else class="lab-image-placeholder">暂无图片</div>
        </div>
        <div style="flex: 1; margin-left: 20px">
          <div style="font-size: 20px; font-weight: bold">{{ lab.name }}</div>
          <div style="margin-top: 12px; color: #666">
            <el-icon style="vertical-align: -2px"><Location /></el-icon>
            位置：{{ lab.location || '位置待定' }}
          </div>
          <div style="margin-top: 8px; color: #666">
            <el-icon style="vertical-align: -2px"><User /></el-icon>
            学生容量：{{ lab.capacity ?? '—' }} 人
          </div>
          <div style="margin-top: 8px">
            <el-tag :type="lab.status === 1 ? 'success' : 'error'">
              {{ lab.status === 1 ? '开放中' : '已禁用' }}
            </el-tag>
          </div>
          <div style="margin-top: 16px">
            <el-button type="primary" :icon="Clock" @click="openDialog('lab')"
              >预约该实验室</el-button
            >
          </div>
        </div>
      </div>
    </el-card>

    <el-card v-if="lab">
      <template #header>
        <div style="font-size: 16px; font-weight: bold">
          <span>实验室设备</span>
        </div>
      </template>
      <el-table
        :header-cell-style="{ backgroundColor: '#f5f5f5', color: '#444' }"
        :data="equipments"
        style="width: 100%"
      >
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="image" label="图片" width="100">
          <template #default="{ row }">
            <div style="min-height: 40px">
              <img
                v-if="row.image"
                style="display: block; width: 60px; height: 40px; border-radius: 4px; object-fit: cover"
                :src="row.image"
                alt=""
              />
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="设备名称" width="200" />
        <el-table-column prop="model" label="型号" />
        <el-table-column prop="quantity" label="数量" width="100" />
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button link type="primary" @click="openDialog('equipment', row)">预约</el-button>
          </template>
        </el-table-column>
        <template #empty>
          <el-empty description="该实验室下暂无可预约的设备" />
        </template>
      </el-table>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="480">
      <el-form ref="formRef" :rules="rules" :model="form" label-width="90px">
        <el-form-item label="预约对象">
          <span>{{ form.targetName }}</span>
        </el-form-item>
        <el-form-item label="预约时段" prop="timeRange">
          <el-date-picker
            v-model="form.timeRange"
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
            v-model="form.purpose"
            type="textarea"
            :rows="3"
            maxlength="200"
            show-word-limit
            placeholder="请输入预约用途（选填）"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleSubmit">确定预约</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { Location, User, Clock } from '@element-plus/icons-vue'
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getLabDetailApi, createReservationApi } from '@/api/reservation'

const route = useRoute()
const router = useRouter()
const labId = route.params.id

const loading = ref(false)
const lab = ref(null)
const equipments = ref([])

const dialogVisible = ref(false)
const submitting = ref(false)
const formRef = ref()
const form = reactive({
  targetType: 'lab', //lab-预约实验室，equipment-预约设备
  targetName: '',
  equipmentId: null,
  timeRange: [],
  purpose: ''
})

const dialogTitle = computed(() =>
  form.targetType === 'lab' ? '预约实验室' : '预约设备'
)

const rules = {
  timeRange: [{ required: true, message: '请选择预约时段', trigger: 'change' }]
}

//今天之前的日期直接置灰不可选
const disabledDate = (date) => {
  return date.getTime() < Date.now() - 24 * 60 * 60 * 1000
}

const loadDetail = async () => {
  loading.value = true
  try {
    const res = await getLabDetailApi(labId)
    lab.value = res.data.lab
    equipments.value = res.data.equipments
  } catch (e) {
  } finally {
    loading.value = false
  }
}

const openDialog = (targetType, equipment = null) => {
  form.targetType = targetType
  form.equipmentId = equipment?.id ?? null
  form.targetName =
    targetType === 'lab' ? lab.value.name : `${equipment.name}（${equipment.model || '无型号'}）`
  form.timeRange = []
  form.purpose = ''
  dialogVisible.value = true
}

const handleSubmit = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) {
    return
  }
  submitting.value = true
  try {
    await createReservationApi({
      target_type: form.targetType,
      lab_id: Number(labId),
      equipment_id: form.equipmentId,
      start_time: form.timeRange[0],
      end_time: form.timeRange[1],
      purpose: form.purpose || null
    })
    ElMessage.success('预约申请已提交，等待管理员审核，可在"我的预约"中查看')
    dialogVisible.value = false
  } catch (e) {
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  loadDetail()
})
</script>

<style scoped>
.lab-image-box {
  width: 320px;
  height: 200px;
  flex-shrink: 0;
  overflow: hidden;
  border-radius: 8px;
  background-color: #f5f7fa;
}
.lab-image {
  width: 100%;
  height: 200px;
  object-fit: cover;
  display: block;
}
.lab-image-placeholder {
  height: 200px;
  display: flex;
  justify-content: center;
  align-items: center;
  color: #bbb;
  font-size: 14px;
}
</style>
