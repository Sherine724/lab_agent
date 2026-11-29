import { createRouter, createWebHistory } from 'vue-router'
import { getToken, getUserInfo } from '@/utils/auth'
import { startProgress, stopProgress } from '@/utils/progress'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  //要让页面不整个变化跳转，要使用嵌套路由，让左侧的菜单栏保持不动
  routes: [
    //根路径按角色跳转：学生去实验室预约页，管理员去后台首页
    {
      path: '/',
      redirect: () => (getUserInfo()?.role === 'student' ? '/student/labs' : '/manager/home')
    },
    {
      path: '/manager',
      name: 'Layout',
      component: () => import('@/layouts/Layout.vue'),
      children: [
        { path: 'home', name: 'Home', component: () => import('@/views/Home.vue') },
        { path: 'lib', name: 'Lib', component: () => import('@/views/Lib.vue') },
        { path: 'equ', name: 'Equ', component: () => import('@/views/Equ.vue') },
        { path: 'user', name: 'User', component: () => import('@/views/User.vue') },
        {
          path: 'reservation',
          name: 'Reservation',
          component: () => import('@/views/Reservation.vue')
        },
        {
          path: 'assistant',
          name: 'ManagerAssistant',
          //与学生端共用同一个对话页组件，页面本身不区分角色
          component: () => import('@/views/student/Assistant.vue')
        },
        { path: 'profile', name: 'Profile', component: () => import('@/views/Profile.vue') },
        { path: 'password', name: 'Password', component: () => import('@/views/password.vue') }
      ]
    },
    {
      //学生端：和管理端共用同一个Layout，菜单在Layout里按角色区分
      path: '/student',
      name: 'StudentLayout',
      component: () => import('@/layouts/Layout.vue'),
      children: [
        {
          path: 'labs',
          name: 'StudentLabList',
          component: () => import('@/views/student/LabList.vue')
        },
        {
          path: 'labs/:id',
          name: 'StudentLabDetail',
          component: () => import('@/views/student/LabDetail.vue')
        },
        {
          path: 'reservations',
          name: 'MyReservation',
          component: () => import('@/views/student/MyReservation.vue')
        },
        {
          path: 'assistant',
          name: 'StudentAssistant',
          component: () => import('@/views/student/Assistant.vue')
        }
      ]
    },
    { path: '/login', name: 'Login', component: () => import('@/views/Login.vue') },
    { path: '/register', name: 'Register', component: () => import('@/views/Register.vue') }
  ]
})

//全局前置守卫，未登录不允许进入 /manager 下的页面
router.beforeEach((to, from) => {
  startProgress()
  const token = getToken()
  //console.log('token:', token)
  if (to.path === '/login' || to.path === '/register') {
    return true
  }
  if (!token) {
    return '/login'
  }
  //学生角色不允许进入/manager管理端页面，统一跳回学生端
  if (to.path.startsWith('/manager') && getUserInfo()?.role !== 'admin') {
    return '/student/labs'
  }
  return true
  //   if (to.path.startsWith('/manager') && !token) {
  //     return '/login'
  //   }
})

//导航完成后结束顶部进度条（beforeEach里重定向后的最终导航也会触发这里）
router.afterEach(() => {
  stopProgress()
})

export default router
