<template>
  <div class="auth-container">
    <div class="auth-box">
      <img class="auth-logo" src="@/assets/imgs/logo.png" alt="logo" />
      <h1 class="auth-title">欢迎注册实验室预约系统</h1>

      <el-form ref="formRef" :rules="rules" :model="form" label-width="0px" style="max-width: 100%">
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

        <el-form-item prop="confirmPassword">
          <el-input
            type="password"
            size="large"
            v-model="form.confirmPassword"
            placeholder="请确认密码"
            :prefix-icon="Lock"
            show-password
          />
        </el-form-item>

        <div>
          <el-button
            type="primary"
            size="large"
            class="auth-submit"
            @click="register"
            :loading="loadingValue"
            >注册</el-button
          >
          <div class="auth-links">
            已有账号？请<router-link to="/login">登录</router-link>
          </div>
        </div>
      </el-form>
    </div>
  </div>
</template>

<!-- const formRef=ref() const form = reactive({ username: '', password: '' }) const rules = { username:
[{ required: true, message: '请输入账号', trigger: 'blur' }], password: [{ required: true, message:
'请输入密码', trigger: 'blur'
}],confirmPassword:[{required:true,message:'请确认密码',trigger:'blur'}] } -->

<script setup>
import { reactive, ref } from 'vue'
import { User, Lock } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { useRouter } from 'vue-router'
import { registerApi } from '@/api/auth'
const router = useRouter()

const loadingValue = ref(false)

const form = reactive({
  username: '',
  password: '',
  confirmPassword: ''
})

const formRef = ref()
const validatePass = (rule, value, callback) => {
  if (value === '') {
    callback(new Error('请确认密码'))
  } else if (value != form.password) {
    callback(new Error('两次密码输入不一致'))
  } else {
    callback()
  }
}

const rules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
  confirmPassword: [
    { required: true, message: '请确认密码', trigger: 'blur' },
    { validator: validatePass, trigger: 'blur' }
  ]
}

const register = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  loadingValue.value = true
  try {
    const res = await registerApi({ username: form.username, password: form.password })
    ElMessage.success(res.message || '注册成功')
    router.push('/login')
  } catch (e) {
    // 4. 空 catch 是有意的：request.js 响应拦截器已经弹过 ElMessage.error 了
  } finally {
    loadingValue.value = false
  }
}
</script>

<style scoped>
/*注册页没有副标题，标题直接接表单，下边距放大一点和登录页视觉对齐*/
.auth-title {
  margin-bottom: 26px;
}
</style>
