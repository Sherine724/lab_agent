<template>
  <div>
    <el-container style="min-height: 100vh">
      <el-header style="display: flex; border-bottom: 1px solid #ddd; background-color: #fff">
        <div
          style="flex: 1; display: flex; align-items: center; font-size: 24px; font-weight: bold"
        >
          <img style="width: 40px" src="@/assets/imgs/logo.png" alt="" />
          <div style="margin-left: 5px">智能实验室预约系统</div>
        </div>
        <div style="display: flex; align-items: center">
          <el-dropdown @command="handleCommand">
            <div style="display: flex; align-items: center">
              <img :src="userInfo?.avatar" alt="" style="width: 30px; border-radius: 50%" />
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
      <el-container>
        <el-aside width="220px">
          <el-menu router style="height: 100%" :default-active="$route.path">
            <template v-if="userInfo?.role === 'admin'">
              <el-menu-item index="/manager/home">
                <el-icon><icon-menu /></el-icon>
                <span>系统首页</span>
              </el-menu-item>

              <el-menu-item index="/manager/lib">
                <el-icon><House /></el-icon>
                <span>实验室管理</span>
              </el-menu-item>

              <el-menu-item index="/manager/equ">
                <el-icon><Location /></el-icon>
                <span>设备管理列表</span>
              </el-menu-item>

              <el-menu-item index="/manager/user">
                <el-icon><Setting /></el-icon>
                <span>用户管理</span>
              </el-menu-item>
            </template>

            <template v-else>
              <el-menu-item index="/student/labs">
                <el-icon><House /></el-icon>
                <span>实验室预约</span>
              </el-menu-item>

              <el-menu-item index="/student/reservations">
                <el-icon><Clock /></el-icon>
                <span>我的预约</span>
              </el-menu-item>
            </template>
          </el-menu>
        </el-aside>
        <el-main>
          <router-view />
        </el-main>
      </el-container>
    </el-container>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { House, Menu as IconMenu, Location, Setting, Clock } from '@element-plus/icons-vue'
import { logout } from '@/utils/auth'
import { useUser } from '@/utils/user'

const router = useRouter()
const { userInfo } = useUser()

const handleCommand = (command) => {
  if (command === 'profile') {
    router.push('/manager/profile')
  } else if (command === 'password') {
    router.push('/manager/password')
  } else if (command === 'logout') {
    logout()
    router.push('/login')
  }

  ElMessage(`click on item ${command}`)
}
</script>
