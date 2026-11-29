<template>
  <div class="dashboard">
    <!-- 欢迎横幅：问候语随时段变化，渐变品牌色 -->
    <div class="welcome-banner">
      <div class="welcome-text">
        <div class="welcome-title">{{ greeting }}，{{ userInfo?.name || '管理员' }}</div>
        <div class="welcome-sub">{{ todayText }} · 欢迎使用智能实验室预约系统管理后台</div>
      </div>
      <img class="welcome-logo" src="@/assets/imgs/logo.png" alt="logo" />
    </div>

    <!-- 统计卡片：数字滚动动画，点击直达对应管理页 -->
    <el-row :gutter="16">
      <el-col v-for="(s, si) in statCards" :key="s.key" :xs="12" :sm="12" :md="6">
        <div
          v-reveal="si"
          class="stat-card"
          :style="{ '--stat-color': s.color, '--stat-tint': s.tint }"
          @click="router.push(s.path)"
        >
          <div class="stat-icon">
            <el-icon :size="26"><component :is="s.icon" /></el-icon>
          </div>
          <div>
            <div class="stat-num">{{ shown[s.key] }}</div>
            <div class="stat-label">{{ s.label }}</div>
          </div>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="16">
      <!-- 待审核预约速览：只展示最新5条，完整审核去预约审核页 -->
      <el-col v-reveal :xs="24" :md="16">
        <el-card class="panel-card">
          <template #header>
            <div class="panel-header">
              <span>
                待审核预约
                <el-tag v-if="pendingTotal > 0" type="warning" size="small" round class="pending-badge">
                  {{ pendingTotal }}
                </el-tag>
              </span>
              <el-button link type="primary" @click="router.push('/manager/reservation')">
                全部审核 →
              </el-button>
            </div>
          </template>
          <el-skeleton :loading="loading" animated :rows="4">
            <el-empty
              v-if="pending.length === 0"
              description="太棒了，当前没有待审核的预约"
              :image-size="80"
            />
            <el-table v-else :data="pending" style="width: 100%">
              <el-table-column prop="user_name" label="用户" width="110" />
              <el-table-column label="类型" width="90">
                <template #default="{ row }">
                  <el-tag :type="row.target_type === 'lab' ? 'primary' : 'warning'">
                    {{ row.target_type === 'lab' ? '实验室' : '设备' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column label="预约对象" min-width="140">
                <template #default="{ row }">
                  {{ row.lab_name }}{{ row.equipment_name ? ' · ' + row.equipment_name : '' }}
                </template>
              </el-table-column>
              <el-table-column label="预约时段" min-width="250">
                <template #default="{ row }">
                  {{ fmtTime(row.start_time) }} ~ {{ fmtTime(row.end_time) }}
                </template>
              </el-table-column>
              <el-table-column label="操作" width="90" fixed="right">
                <template #default>
                  <el-button link type="primary" @click="router.push('/manager/reservation')">
                    去审核
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
          </el-skeleton>
        </el-card>
      </el-col>

      <!-- 快捷入口 -->
      <el-col v-reveal :xs="24" :md="8">
        <el-card class="panel-card">
          <template #header>
            <div class="panel-header"><span>快捷入口</span></div>
          </template>
          <div class="quick-grid">
            <div
              v-for="q in quickLinks"
              :key="q.label"
              class="quick-item"
              @click="router.push(q.path)"
            >
              <el-icon :size="24"><component :is="q.icon" /></el-icon>
              <span>{{ q.label }}</span>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { reactive, ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { House, Cpu, Clock, User, Checked, Setting, Location } from '@element-plus/icons-vue'
import { useUser } from '@/utils/user'
import { getLabPageList } from '@/api/lab'
import { getEquipmentPageList } from '@/api/equipment'
import { getUserPageList } from '@/api/user'
import { getAdminReservationPageApi } from '@/api/reservation'

const router = useRouter()
const { userInfo } = useUser()

const loading = ref(true)
const pending = ref([])
const pendingTotal = ref(0)
//数字滚动动画的显示值，与真实total分离，动画只改这里
const shown = reactive({ labs: 0, equipments: 0, pending: 0, users: 0 })

//按时段问候 + 今天的日期和星期
const now = new Date()
const hour = now.getHours()
const greeting =
  hour < 6 ? '夜深了' : hour < 12 ? '早上好' : hour < 14 ? '中午好' : hour < 18 ? '下午好' : '晚上好'
const todayText = now.toLocaleDateString('zh-CN', {
  year: 'numeric',
  month: 'long',
  day: 'numeric',
  weekday: 'long'
})

//统计卡片配置：tint是图标底色（主色12%透明度），避免依赖CSS的color-mix兼容性
const statCards = [
  { key: 'labs', label: '实验室总数', icon: House, color: '#4a6cf7', tint: 'rgba(74,108,247,.12)', path: '/manager/lib' },
  { key: 'equipments', label: '设备总数', icon: Cpu, color: '#10b981', tint: 'rgba(16,185,129,.12)', path: '/manager/equ' },
  { key: 'pending', label: '待审核预约', icon: Clock, color: '#f59e0b', tint: 'rgba(245,158,11,.14)', path: '/manager/reservation' },
  { key: 'users', label: '用户总数', icon: User, color: '#8b5cf6', tint: 'rgba(139,92,246,.12)', path: '/manager/user' }
]

const quickLinks = [
  { label: '预约审核', icon: Checked, path: '/manager/reservation' },
  { label: '实验室管理', icon: House, path: '/manager/lib' },
  { label: '设备管理', icon: Location, path: '/manager/equ' },
  { label: '用户管理', icon: Setting, path: '/manager/user' }
]

//"2026-11-29T14:00:00" → "2026-11-29 14:00"
const fmtTime = (s) => (s ? s.replace('T', ' ').slice(0, 16) : '—')

//数字从0滚到目标值，easeOutCubic缓动，800ms
const animateNum = (key, target) => {
  const duration = 800
  const start = performance.now()
  const step = (t) => {
    const p = Math.min((t - start) / duration, 1)
    shown[key] = Math.round(target * (1 - Math.pow(1 - p, 3)))
    if (p < 1) requestAnimationFrame(step)
  }
  requestAnimationFrame(step)
}

const loadDashboard = async () => {
  loading.value = true
  //四路并行取数，总数只需要total所以page_size=1；待审核列表取最新5条（后端按提交时间倒序）。
  //每路单独catch成null：一个接口挂了不影响其他卡片渲染，
  //错误提示由request.js拦截器统一弹出，这里不重复弹
  const [labs, equips, users, pendings] = await Promise.all([
    getLabPageList({ page: 1, page_size: 1 }).catch(() => null),
    getEquipmentPageList({ page: 1, page_size: 1 }).catch(() => null),
    getUserPageList({ page: 1, page_size: 1 }).catch(() => null),
    getAdminReservationPageApi({ page: 1, pageSize: 5, status: 1 }).catch(() => null)
  ])
  if (labs) animateNum('labs', labs.data.total)
  if (equips) animateNum('equipments', equips.data.total)
  if (users) animateNum('users', users.data.total)
  if (pendings) {
    pendingTotal.value = pendings.data.total
    pending.value = pendings.data.list
    animateNum('pending', pendings.data.total)
  }
  loading.value = false
}

onMounted(loadDashboard)
</script>

<style scoped>
/*===== 欢迎横幅 =====*/
.welcome-banner {
  border-radius: var(--app-radius);
  background: linear-gradient(120deg, #2b3a67 0%, #3b56c6 60%, #4a6cf7 100%);
  color: #fff;
  padding: 26px 30px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  position: relative;
  overflow: hidden;
  margin-bottom: 16px;
}
/*横幅右上角装饰光圈*/
.welcome-banner::before {
  content: '';
  position: absolute;
  width: 220px;
  height: 220px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.08);
  top: -110px;
  right: 80px;
}
.welcome-title {
  font-size: 22px;
  font-weight: 700;
}
.welcome-sub {
  margin-top: 8px;
  font-size: 13px;
  opacity: 0.85;
}
.welcome-logo {
  width: 52px;
  opacity: 0.9;
  position: relative;
  z-index: 1;
}

/*===== 统计卡片 =====*/
.stat-card {
  background: var(--el-bg-color-overlay);
  border-radius: var(--app-radius);
  box-shadow: var(--app-shadow);
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 14px;
  cursor: pointer;
  transition: all 0.25s;
  margin-bottom: 16px;
}
.stat-card:hover {
  transform: translateY(-3px);
  box-shadow: var(--app-shadow-hover);
}
.stat-icon {
  width: 52px;
  height: 52px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--stat-color);
  background: var(--stat-tint);
  flex-shrink: 0;
}
.stat-num {
  font-size: 26px;
  font-weight: 700;
  color: var(--el-text-color-primary);
  line-height: 1.2;
}
.stat-label {
  font-size: 13px;
  color: var(--el-text-color-secondary);
  margin-top: 2px;
}

/*===== 下方面板 =====*/
.panel-card {
  margin-bottom: 16px;
}
.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
}
.pending-badge {
  margin-left: 8px;
}

/*===== 快捷入口 =====*/
.quick-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}
.quick-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 18px 0;
  border-radius: 8px;
  background: var(--el-fill-color-light);
  color: var(--el-text-color-regular);
  cursor: pointer;
  transition: all 0.2s;
  font-size: 13px;
}
.quick-item:hover {
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
  transform: translateY(-2px);
}
</style>
