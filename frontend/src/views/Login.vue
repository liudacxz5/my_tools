<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { NCard, NForm, NFormItem, NInput, NButton, NIcon, useMessage, NSpace } from 'naive-ui'
import { PersonOutline, LockClosedOutline, LogInOutline } from '@vicons/ionicons5'

const router = useRouter()
const message = useMessage()

const formRef = ref(null)
const loading = ref(false)
const model = ref({
  username: '',
  password: ''
})

const rules = {
  username: {
    required: true,
    message: '请输入用户名',
    trigger: ['input', 'blur']
  },
  password: {
    required: true,
    message: '请输入密码',
    trigger: ['input', 'blur']
  }
}

// 修改参数类型为 Event，兼容 MouseEvent 和 KeyboardEvent
const handleLogin = async (e?: Event) => {
  if (e) e.preventDefault()
  loading.value = true

  // 简单的表单验证
  if (!model.value.username || !model.value.password) {
    message.error('请输入用户名和密码')
    loading.value = false
    return
  }

  try {
    // 构建 x-www-form-urlencoded 数据
    const formData = new URLSearchParams()
    formData.append('username', model.value.username)
    formData.append('password', model.value.password)

    const res = await fetch('/api/v1/login/access-token', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded'
      },
      body: formData
    })

    if (!res.ok) {
      const errorData = await res.json()
      throw new Error(errorData.detail || '登录失败')
    }

    const data = await res.json()

    // 保存 Token
    localStorage.setItem('token', data.access_token)

    // 获取用户信息 (可选，为了显示用户名)
    const userRes = await fetch('/api/v1/users/me', {
      headers: {
        'Authorization': `Bearer ${data.access_token}`
      }
    })
    if (userRes.ok) {
      const userData = await userRes.json()
      localStorage.setItem('user', JSON.stringify(userData))
    }

    message.success('登录成功')
    router.push('/')

  } catch (err: any) {
    console.error(err)
    message.error(err.message || '登录失败，请检查用户名或密码')
  } finally {
    loading.value = false
  }
}

const goToRegister = () => {
  router.push('/register')
}
</script>

<template>
  <div class="login-container">
    <div class="login-content">
      <div class="login-header">
        <n-icon size="48" color="#18a058"><LogInOutline /></n-icon>
        <h1>MyToolbox</h1>
        <p>个人全栈工具集</p>
      </div>

      <n-card size="large" :bordered="false" class="login-card">
        <n-form ref="formRef" :model="model" :rules="rules" size="large">
          <n-form-item path="username" label="用户名">
            <n-input v-model:value="model.username" placeholder="请输入用户名" @keydown.enter.prevent>
              <template #prefix>
                <n-icon><PersonOutline /></n-icon>
              </template>
            </n-input>
          </n-form-item>
          <n-form-item path="password" label="密码">
            <n-input
              v-model:value="model.password"
              type="password"
              show-password-on="click"
              placeholder="请输入密码"
              @keydown.enter.prevent="handleLogin"
            >
              <template #prefix>
                <n-icon><LockClosedOutline /></n-icon>
              </template>
            </n-input>
          </n-form-item>
          <n-space vertical>
            <n-button
              type="primary"
              size="large"
              block
              :loading="loading"
              @click="handleLogin"
            >
              登录
            </n-button>
            <n-button
              size="large"
              block
              ghost
              @click="goToRegister"
            >
              注册账号
            </n-button>
          </n-space>
        </n-form>
      </n-card>
    </div>
  </div>
</template>

<style scoped>
.login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  background-color: #f0f2f5;
  background-image: url('https://gw.alipayobjects.com/zos/rmsportal/TVYTbAXWheQpRcWDaDMu.svg');
  background-repeat: no-repeat;
  background-position: center 110px;
  background-size: 100%;
}

.login-content {
  width: 100%;
  max-width: 400px;
  padding: 20px;
}

.login-header {
  text-align: center;
  margin-bottom: 40px;
}

.login-header h1 {
  margin: 10px 0 0;
  font-size: 32px;
  font-weight: 600;
  color: #333;
}

.login-header p {
  margin: 10px 0 0;
  color: #666;
  font-size: 14px;
}

.login-card {
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
  border-radius: 8px;
}
</style>