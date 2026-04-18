<template>
  <div class="model-detail">
    <n-card title="模型详情" :bordered="false">
      <template #header-extra>
        <n-space>
          <n-button v-if="!isEditing" type="primary" @click="startEdit">
            编辑
          </n-button>
          <n-button v-else type="success" @click="saveEdit" :loading="saving">
            保存
          </n-button>
          <n-button v-if="isEditing" @click="cancelEdit">
            取消
          </n-button>
          <n-button @click="goBack">
            返回
          </n-button>
        </n-space>
      </template>

      <n-card v-if="!isEditing" title="基本信息" :bordered="false" style="margin-bottom: 16px;">
        <n-descriptions :column="1" bordered>
          <n-descriptions-item label="ID">
            {{ model.id }}
          </n-descriptions-item>
          <n-descriptions-item label="日文名称">
            {{ model.name_jp || '-' }}
          </n-descriptions-item>
          <n-descriptions-item label="英文名称">
            {{ model.name_en || '-' }}
          </n-descriptions-item>
          <n-descriptions-item label="中文名称">
            <n-tag v-if="model.name_cn" type="success">{{ model.name_cn }}</n-tag>
            <span v-else style="color: #999;">未设置</span>
          </n-descriptions-item>
          <n-descriptions-item label="发布日期">
            {{ model.release_date || '-' }}
          </n-descriptions-item>
          <n-descriptions-item label="格式化名称">
            {{ model.formatted_name || '-' }}
          </n-descriptions-item>
        </n-descriptions>
      </n-card>

      <n-card v-if="!isEditing" title="相关链接" :bordered="false">
        <n-space vertical>
          <div>
            <strong>图片URL：</strong>
            <n-ellipsis :line-clamp="1" style="max-width: 100%;">
              <a :href="model.image_url" target="_blank" style="color: #1890ff;">{{ model.image_url || '-' }}</a>
            </n-ellipsis>
          </div>
          <div>
            <strong>说明书URL：</strong>
            <n-ellipsis :line-clamp="1" style="max-width: 100%;">
              <a :href="model.manual_url" target="_blank" style="color: #1890ff;">{{ model.manual_url || '-' }}</a>
            </n-ellipsis>
          </div>
          <div v-if="model.manual_url" style="margin-top: 8px;">
            <n-button type="primary" dashed @click="downloadPDF" block>
              📥 下载/查看说明书 (PDF)
            </n-button>
          </div>
        </n-space>
      </n-card>

      <n-form v-else ref="formRef" :model="editForm" :rules="rules">
        <n-form-item label="ID" path="id">
          <n-input v-model:value="editForm.id" disabled />
        </n-form-item>
        
        <n-form-item label="日文名称" path="name_jp">
          <n-input v-model:value="editForm.name_jp" placeholder="输入日文名称" />
        </n-form-item>
        
        <n-form-item label="英文名称" path="name_en">
          <n-input v-model:value="editForm.name_en" placeholder="输入英文名称" />
        </n-form-item>
        
        <n-form-item label="中文名称" path="name_cn">
          <n-input v-model:value="editForm.name_cn" placeholder="输入中文名称（手工维护）" />
        </n-form-item>
        
        <n-form-item label="发布日期" path="release_date">
          <n-input v-model:value="editForm.release_date" placeholder="例如: 2024-01-01" />
        </n-form-item>
        
        <n-form-item label="格式化名称" path="formatted_name">
          <n-input v-model:value="editForm.formatted_name" placeholder="格式化名称" />
        </n-form-item>
        
        <n-form-item label="图片URL" path="image_url">
          <n-input v-model:value="editForm.image_url" placeholder="Bandai官网图片URL" />
        </n-form-item>
        
        <n-form-item label="说明书URL" path="manual_url">
          <n-input v-model:value="editForm.manual_url" placeholder="Bandai官网说明书URL" />
        </n-form-item>
        
        <!-- [新增] 图片上传 -->
        <n-form-item label="替换图片">
          <n-upload
            :custom-request="handleImageUpload"
            :show-file-list="false"
            accept="image/jpeg,image/png,image/webp"
          >
            <n-button type="info" dashed block>
              📤 选择并上传图片
            </n-button>
          </n-upload>
          <div style="margin-top: 8px; font-size: 12px; color: #999;">
            支持 JPG、PNG、WEBP 格式，最大 10MB
          </div>
        </n-form-item>
      </n-form>

      <!-- 图片预览 -->
      <n-divider />
      <div class="preview-section">
        <h3>图片预览</h3>
        <n-image
          width="300"
          :src="getImageUrl()"
          fallback-src="/placeholder.png"
          object-fit="contain"
        />
        <div v-if="isEditing" style="margin-top: 8px; font-size: 12px; color: #999;">
          {{ editForm.image_url ? '当前显示的是数据库中的图片 URL' : '尚未设置图片' }}
        </div>
      </div>
    </n-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { NCard, NDescriptions, NDescriptionsItem, NButton, NSpace, NForm, NFormItem, NInput, NEllipsis, NImage, NDivider, NUpload, useMessage } from 'naive-ui'
import type { UploadCustomRequestOptions } from 'naive-ui'

const route = useRoute()
const router = useRouter()
const message = useMessage()

const model = ref<any>({})
const isEditing = ref(false)
const saving = ref(false)
const editForm = ref<any>({})
const formRef = ref()

const rules = {
  name_en: { required: true, message: '请输入英文名称', trigger: 'blur' }
}

// 获取模型详情
const fetchModelDetail = async () => {
  const modelId = route.params.id
  try {
    const token = localStorage.getItem('token')
    const response = await fetch(`/api/v1/bandai/${modelId}`, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    })
    
    if (!response.ok) {
      throw new Error('获取失败')
    }
    
    model.value = await response.json()
  } catch (error) {
    message.error('获取模型详情失败')
    console.error(error)
  }
}

// 开始编辑
const startEdit = () => {
  editForm.value = { ...model.value }
  isEditing.value = true
}

// 取消编辑
const cancelEdit = () => {
  isEditing.value = false
  editForm.value = {}
}

// 保存编辑
const saveEdit = async () => {
  try {
    await formRef.value?.validate()
    saving.value = true
    
    const modelId = route.params.id
    const token = localStorage.getItem('token')
    
    const response = await fetch(`/api/v1/bandai/${modelId}`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify(editForm.value)
    })
    
    if (!response.ok) {
      if (response.status === 401) {
        throw new Error('没有权限')
      }
      throw new Error('保存失败')
    }
    
    message.success('✅ 保存成功！')
    isEditing.value = false
    
    // [优化] 清除 Gallery 页面缓存和状态，确保返回时看到最新数据
    sessionStorage.removeItem('gallery_page_cache')
    sessionStorage.removeItem('gallery_page_state')
    
    await fetchModelDetail() // 重新加载数据
  } catch (error: any) {
    if (error.message === '没有权限') {
      message.error('❌ 没有权限，请登录')
    } else {
      message.error('❌ 保存失败')
    }
    console.error(error)
  } finally {
    saving.value = false
  }
}

// 下载 PDF
const downloadPDF = () => {
  window.open(`/api/gallery/content/manuals/${model.value.id}.pdf`, '_blank')
}

// [新增] 处理图片上传
const handleImageUpload = async (options: UploadCustomRequestOptions) => {
  const { file, onFinish, onError } = options
  
  try {
    const modelId = route.params.id
    const token = localStorage.getItem('token')
    
    // 创建 FormData
    const formData = new FormData()
    formData.append('file', file.file as File)
    
    // 上传图片
    const response = await fetch(`/api/v1/bandai/${modelId}/upload-image`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${token}`
      },
      body: formData
    })
    
    if (!response.ok) {
      const errorData = await response.json()
      throw new Error(errorData.detail || '上传失败')
    }
    
    // 等待响应完成（不需要使用 result）
    await response.json()
    
    message.success('✅ 图片替换成功！')
    
    // [注意] 不需要更新 model.value.image_url
    // 因为数据库的 image_url 存储的是 Bandai 官网链接
    // 前端直接使用 /api/gallery/content/images/{id}.jpg 访问 MinIO
    
    onFinish()
  } catch (error: any) {
    message.error(`❌ 上传失败: ${error.message}`)
    onError()
  }
}

// [新增] 智能获取图片 URL
const getImageUrl = () => {
  const modelId = model.value.id || route.params.id
  
  if (!modelId) return ''
  
  // [优化] 直接使用 MinIO 代理路由，不依赖数据库的 image_url
  // 因为数据库的 image_url 存储的是 Bandai 官网链接，不是 MinIO 路径
  return `/api/gallery/content/images/${modelId}.jpg`
}

// 返回
const goBack = () => {
  router.back()
}

// [新增] 监听路由参数变化，当 ID 改变时重新获取数据
watch(
  () => route.params.id,
  (newId, oldId) => {
    if (newId && newId !== oldId) {
      console.log('🔄 模型 ID 变化，重新获取数据:', newId)
      fetchModelDetail()
    }
  }
)

onMounted(() => {
  fetchModelDetail()
})
</script>

<style scoped>
.model-detail {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
  position: relative;
}

.preview-section {
  text-align: center;
}

.preview-section h3 {
  margin-bottom: 16px;
}
</style>
