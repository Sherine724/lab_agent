<template>
  <div class="auth-container">
    <div class="auth-box">
      <img class="auth-logo" src="@/assets/imgs/logo.png" alt="logo" />
      <h1 class="auth-title">实验室预约系统</h1>
      <div class="auth-subtitle">基于AI Agent智能预约系统</div>

      <el-form ref="formRef" :rules="rules" :model="form">
        <el-form-item prop="username">
          <el-input
            size="large"
            v-model="form.username"
            placeholder="请输入账号"
            :prefix-icon="User"
          />
        </el-form-item>

        <el-form-item prop="password">
          <el-input
            type="password"
            size="large"
            v-model="form.password"
            placeholder="请输入密码"
            :prefix-icon="Lock"
            show-password
          />
        </el-form-item>

        <div>
          <el-button
            type="primary"
            size="large"
            class="auth-submit"
            @click="login"
            :loading="loadingValue"
            >登录</el-button
          >
          <div class="auth-links">
            还没有账号？请<router-link to="/register">注册</router-link>
          </div>
        </div>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { User, Lock } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { loginApi } from '@/api/auth'
import { useUser } from '@/utils/user'

const router = useRouter()
const { saveLoginData } = useUser()
const formRef = ref()

const form = reactive({
  username: '',
  password: ''
})

const loadingValue = ref(false)

const rules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

const login = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) {
    return
  }
  loadingValue.value = true
  try {
    const res = await loginApi(form)
    //loadingValue.value = false
    console.log(res)
    if (res.code == 200) {
      ElMessage.success('登录成功')
      saveLoginData(res.data)
      //按角色跳转：学生去实验室预约页，管理员去后台首页
      const target = res.data.user?.role === 'student' ? '/student/labs' : '/manager/home'
      await router.push(target)
    }
    //
  } catch (e) {
  } finally {
    loadingValue.value = false
  }
}
</script>
