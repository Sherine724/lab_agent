<template>
  <div>
    <el-container style="min-height: 100vh">
      <el-aside :width="collapsed ? '64px' : '220px'" class="app-aside">
        <div class="aside-logo">
          <img src="@/assets/imgs/logo.png" alt="logo" />
          <span v-show="!collapsed">智能实验室预约系统</span>
        </div>
        <el-menu
          router
          class="aside-menu"
          :collapse="collapsed"
          :collapse-transition="false"
          :default-active="$route.path"
        >
          <el-menu-item v-for="item in navItems" :key="item.path" :index="item.path">
            <el-icon><component :is="item.icon" /></el-icon>
            <template #title>
              <span>{{ item.title }}</span>
            </template>
          </el-menu-item>
        </el-menu>
      </el-aside>
      <el-container>
        <el-header class="app-header">
          <div class="header-left">
            <el-icon class="header-action" :size="18" @click="toggleCollapse">
              <Expand v-if="collapsed" />
              <Fold v-else />
            </el-icon>
            <el-breadcrumb separator="/">
              <el-breadcrumb-item>{{ sectionName }}</el-breadcrumb-item>
              <el-breadcrumb-item>{{ currentTitle }}</el-breadcrumb-item>
            </el-breadcrumb>
          </div>
          <div class="header-right">
            <el-tooltip content="搜索页面（Ctrl+K）" placement="bottom">
              <el-icon class="header-action" :size="18" @click="paletteVisible = true">
                <Search />
              </el-icon>
            </el-tooltip>
            <el-tooltip :content="isDark ? '切换亮色模式' : '切换暗色模式'" placement="bottom">
              <el-icon class="header-action" :size="18" @click="toggleDark">
                <Sunny v-if="isDark" />
                <Moon v-else />
              </el-icon>
            </el-tooltip>
            <el-dropdown @command="handleCommand">
              <div class="header-user">
                <img :src="userInfo?.avatar" alt="" class="header-avatar" />
                <div style="margin-left: 3px">{{ userInfo?.name || '管理员' }}</div>
              </div>

              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="profile">个人信息</el-dropdown-item>
                  <el-dropdown-item command="password">修改密码</el-dropdown-item>
                  <el-dropdown-item divided command="logout">退出登录</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </el-header>
        <el-main>
          <router-view v-slot="{ Component }">
            <transition name="fade-slide" mode="out-in">
              <component :is="Component" />
            </transition>
          </router-view>
        </el-main>
      </el-container>
    </el-container>
    <CommandPalette v-model="paletteVisible" :items="navItems" />
    <ChatAssistant />
  </div>
</template>

<script setup>
import { computed, markRaw, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  House,
  Menu as IconMenu,
  Location,
  Setting,
  Clock,
  Checked,
  ChatDotRound,
  Fold,
  Expand,
  Search,
  Sunny,
  Moon
} from '@element-plus/icons-vue'
import { logout } from '@/utils/auth'
import { useUser } from '@/utils/user'
import { useTheme } from '@/utils/theme'
import ChatAssistant from '@/components/ChatAssistant.vue'
import CommandPalette from '@/components/CommandPalette.vue'

const route = useRoute()
const router = useRouter()
const { userInfo } = useUser()
const { isDark, toggleDark } = useTheme()

//侧边栏折叠状态记忆在localStorage，刷新后保持
const collapsed = ref(localStorage.getItem('app_sidebar_collapsed') === '1')
const toggleCollapse = () => {
  collapsed.value = !collapsed.value
  localStorage.setItem('app_sidebar_collapsed', collapsed.value ? '1' : '0')
}

//Ctrl+K命令面板可见性（快捷键监听在CommandPalette组件内部）
const paletteVisible = ref(false)

//菜单配置：侧边栏菜单、面包屑、命令面板共用这一份数据源，加页面只改这里。
//icon用markRaw标记：组件对象被computed包进响应式系统会触发Vue警告，且没有代理的必要
const ADMIN_NAV = [
  { path: '/manager/home', title: '系统首页', icon: markRaw(IconMenu) },
  { path: '/manager/lib', title: '实验室管理', icon: markRaw(House) },
  { path: '/manager/equ', title: '设备管理列表', icon: markRaw(Location) },
  { path: '/manager/user', title: '用户管理', icon: markRaw(Setting) },
  { path: '/manager/reservation', title: '预约审核', icon: markRaw(Checked) },
  { path: '/manager/assistant', title: '智能助手', icon: markRaw(ChatDotRound) }
]
const STUDENT_NAV = [
  { path: '/student/labs', title: '实验室预约', icon: markRaw(House) },
  { path: '/student/reservations', title: '我的预约', icon: markRaw(Clock) },
  { path: '/student/assistant', title: '智能助手', icon: markRaw(ChatDotRound) }
]
//不在菜单里的页面（个人信息/修改密码从头像下拉进入，实验室详情带路径参数）面包屑标题在这里补
const EXTRA_TITLES = {
  '/manager/profile': '个人信息',
  '/manager/password': '修改密码'
}

const navItems = computed(() => (userInfo.value?.role === 'admin' ? ADMIN_NAV : STUDENT_NAV))
const sectionName = computed(() => (route.path.startsWith('/manager') ? '管理端' : '学生端'))
const currentTitle = computed(() => {
  if (/^\/student\/labs\/.+/.test(route.path)) return '实验室详情'
  return EXTRA_TITLES[route.path] || navItems.value.find((i) => i.path === route.path)?.title || ''
})

const handleCommand = (command) => {
  if (command === 'profile') {
    router.push('/manager/profile')
  } else if (command === 'password') {
    router.push('/manager/password')
  } else if (command === 'logout') {
    logout()
    router.push('/login')
  }
}
</script>

<style scoped>
/*深色侧边栏：与管理后台的浅色内容区形成经典对比布局，
  亮/暗模式下都保持深色，不需要额外适配*/
.app-aside {
  background: linear-gradient(180deg, #1d2942 0%, #16203a 100%);
  transition: width 0.25s ease;
  overflow-x: hidden;
}
.aside-logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 0 12px;
  color: #fff;
  font-size: 15px;
  font-weight: 700;
  white-space: nowrap;
  overflow: hidden;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}
.aside-logo img {
  width: 30px;
  flex-shrink: 0;
}
/*菜单深色化：Element Plus菜单的颜色全部走CSS变量注入，
  选中项用品牌色做成圆角"胶囊"，是现代后台的常见样式*/
.aside-menu {
  border-right: none;
  --el-menu-bg-color: transparent;
  --el-menu-text-color: #9aa7c7;
  --el-menu-hover-bg-color: rgba(255, 255, 255, 0.06);
  --el-menu-active-color: #ffffff;
}
.aside-menu :deep(.el-menu-item) {
  margin: 4px 10px;
  border-radius: 8px;
  height: 46px;
  line-height: 46px;
}
.aside-menu :deep(.el-menu-item.is-active) {
  background: var(--app-brand);
  box-shadow: 0 4px 12px rgba(74, 108, 247, 0.35);
}
/*毛玻璃顶栏：半透明+背景模糊，内容滚动时sticky钉在顶部*/
.app-header {
  background: var(--app-header-bg);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--el-border-color-lighter);
  display: flex;
  align-items: center;
  justify-content: space-between;
  position: sticky;
  top: 0;
  z-index: 100;
}
.header-left {
  display: flex;
  align-items: center;
  gap: 14px;
}
.header-right {
  display: flex;
  align-items: center;
  gap: 18px;
}
.header-action {
  cursor: pointer;
  color: var(--el-text-color-regular);
  transition: color 0.2s;
}
.header-action:hover {
  color: var(--el-color-primary);
}
.header-user {
  display: flex;
  align-items: center;
  cursor: pointer;
  color: var(--el-text-color-primary);
}
.header-avatar {
  width: 30px;
  border-radius: 50%;
}
</style>
