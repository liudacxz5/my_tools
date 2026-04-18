<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { NCard, NForm, NFormItem, NInput, NButton, NIcon, useMessage, NSpace } from 'naive-ui'
import { PersonOutline, LockClosedOutline, PersonAddOutline, MailOutline, IdCardOutline } from '@vicons/ionicons5'

const router = useRouter()
const message = useMessage()

const formRef = ref(null)
const loading = ref(false)
const model = ref({
  username: '',
  password: '',
  confirmPassword: '',
  full_name: '',
  email: ''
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
  },
  confirmPassword: {
    required: true,
    validator: (_rule: any, value: string) => {
      if (!value) return new Error('请再次输入密码')
      if (value !== model.value.password) return new Error('两次密码输入不一致')
      return true
    },
    trigger: ['input', 'blur']
  }
}

const handleRegister = async (e?: Event) => {
  if (e) e.preventDefault()

  // 简单的表单验证
  if (!model.value.username || !model.value.password || model.value.password !== model.value.confirmPassword) {
    message.error('请检查表单填写是否正确')
    return
  }

  loading.value = true

  try {
    const res = await fetch('/api/v1/users/', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        username: model.value.username,
        password: model.value.password,
        full_name: model.value.full_name || undefined,
        email: model.value.email || undefined,
        is_superuser: false // 默认注册为普通用户
      })
    })

    if (!res.ok) {
      const errorData = await res.json()
      throw new Error(errorData.detail || '注册失败')
    }

    message.success('注册成功，请登录')
    router.push('/login')

  } catch (err: any) {
    console.error(err)
    message.error(err.message || '注册失败')
  } finally {
    loading.value = false
  }
}

const goToLogin = () => {
  router.push('/login')
}
</script>

<template>
  <div class="register-container">
    <div class="register-content">
      <div class="register-header">
        <n-icon size="48" color="#18a058"><PersonAddOutline /></n-icon>
        <h1>注册账号</h1>
        <p>加入 MyToolbox</p>
      </div>

      <n-card size="large" :bordered="false" class="register-card">
        <n-form ref="formRef" :model="model" :rules="rules" size="large">
          <n-form-item path="username" label="用户名">
            <n-input v-model:value="model.username" placeholder="请输入用户名">
              <template #prefix>
                <n-icon><PersonOutline /></n-icon>
              </template>
            </n-input>
          </n-form-item>

          <n-form-item path="full_name" label="昵称 (可选)">
            <n-input v-model:value="model.full_name" placeholder="请输入昵称">
              <template #prefix>
                <n-icon><IdCardOutline /></n-icon>
              </template>
            </n-input>
          </n-form-item>

          <n-form-item path="email" label="邮箱 (可选)">
            <n-input v-model:value="model.email" placeholder="请输入邮箱">
              <template #prefix>
                <n-icon><MailOutline /></n-icon>
              </template>
            </n-input>
          </n-form-item>

          <n-form-item path="password" label="密码">
            <n-input
              v-model:value="model.password"
              type="password"
              show-password-on="click"
              placeholder="请输入密码"
            >
              <template #prefix>
                <n-icon><LockClosedOutline /></n-icon>
              </template>
            </n-input>
          </n-form-item>

          <n-form-item path="confirmPassword" label="确认密码">
            <n-input
              v-model:value="model.confirmPassword"
              type="password"
              show-password-on="click"
              placeholder="请再次输入密码"
              @keydown.enter.prevent="handleRegister"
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
              @click="handleRegister"
            >
              注册
            </n-button>
            <n-button
              size="large"
              block
              ghost
              @click="goToLogin"
            >
              已有账号？去登录
            </n-button>
          </n-space>
        </n-form>
      </n-card>
    </div>
  </div>
</template>

<style scoped>
.register-container {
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

.register-content {
  width: 100%;
  max-width: 400px;
  padding: 20px;
}

.register-header {
  text-align: center;
  margin-bottom: 40px;
}

.register-header h1 {
  margin: 10px 0 0;
  font-size: 32px;
  font-weight: 600;
  color: #333;
}

.register-header p {
  margin: 10px 0 0;
  color: #666;
  font-size: 14px;
}

.register-card {
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
  border-radius: 8px;
}
</style>