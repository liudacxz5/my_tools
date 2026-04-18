<script setup lang="ts">
import { ref, h } from 'vue'
import {
  NCard, NUpload, NUploadDragger, NIcon, NText, NP,
  NDataTable, NTag, NButton, useMessage, NTooltip
} from 'naive-ui'
import { CloudUploadOutline, InformationCircleOutline } from '@vicons/ionicons5'
import type { UploadCustomRequestOptions, UploadFileInfo } from 'naive-ui'

const message = useMessage()
const fileList = ref<UploadFileInfo[]>([])
const uploadedData = ref<any[]>([])

const columns = [
  { title: '文件名', key: 'name' },
  { title: '状态', key: 'status', render: (row: any) => {
      return row.status === 'finished'
        ? h(NTag, { type: 'success', size: 'small' }, { default: () => '上传成功' })
        : h(NTag, { type: 'warning', size: 'small' }, { default: () => '处理中...' })
    }
  },
  // [修改] 使用真实的后端匹配结果
  { title: '数据库关联', key: 'db_updated', render: (row: any) => {
      if (row.db_updated) {
        return h(NTag, { type: 'success', bordered: false }, { default: () => '✅ 已更新数据库' })
      } else {
        return h(NTooltip, { trigger: 'hover' }, {
          trigger: () => h(NTag, { type: 'warning', bordered: false }, { default: () => '⚠️ 未匹配到模型' }),
          default: () => `原因: ${row.db_message || '文件名与 formatted_name 不一致'}`
        })
      }
    }
  },
  { title: '操作', key: 'action', render: (_: any) => {
      return h(NButton, { size: 'small', disabled: true }, { default: () => '查看详情' })
    }
  }
]

const customRequest = ({
  file,
  data,
  action,
  onFinish,
  onError,
  onProgress
}: UploadCustomRequestOptions) => {
  const formData = new FormData()
  if (data) {
    Object.keys(data).forEach((key) => {
      formData.append(key, data[key as keyof UploadCustomRequestOptions['data']])
    })
  }
  formData.append('file', file.file as File)

  const token = localStorage.getItem('token')
  const xhr = new XMLHttpRequest()
  xhr.open('POST', action as string)
  
  // 添加 Authorization 请求头
  if (token) {
    xhr.setRequestHeader('Authorization', `Bearer ${token}`)
  }

  xhr.upload.onprogress = (e) => {
    if (e.lengthComputable) {
      const percent = Math.ceil((e.loaded / e.total) * 100)
      onProgress({ percent })
    }
  }

  xhr.onload = () => {
    if (xhr.status < 300 && xhr.status >= 200) {
      const response = JSON.parse(xhr.responseText)

      // [修改] 将后端返回的真实匹配信息推入表格
      uploadedData.value.push({
        id: file.id,
        name: file.name,
        status: 'finished',
        url: response.url,
        db_updated: response.db_updated, // 核心字段：是否更新了数据库
        db_message: response.db_message  // 核心字段：未更新的原因
      })

      onFinish()
      const matchMsg = response.db_updated ? '并成功关联数据' : '(未关联数据)'
      message.success(`${file.name} 上传成功 ${matchMsg}`)
    } else {
      onError()
      message.error(`${file.name} 上传失败`)
    }
  }

  xhr.onerror = () => {
    onError()
    message.error(`${file.name} 网络错误`)
  }

  xhr.send(formData)
}
</script>

<template>
  <div class="upload-manager">
    <n-card title="📂 文件资源上传中心" style="margin-bottom: 20px">
      <n-upload
        multiple
        directory-dnd
        action="/api/upload/manual"
        :custom-request="customRequest"
        :default-file-list="fileList"
        list-type="image"
      >
        <n-upload-dragger>
          <div style="margin-bottom: 12px">
            <n-icon size="48" :depth="3">
              <CloudUploadOutline />
            </n-icon>
          </div>
          <n-text style="font-size: 16px">
            点击或者拖拽文件到该区域来上传
          </n-text>
          <n-p depth="3" style="margin: 8px 0 0 0">
            支持 PDF 说明书、图片素材。
            <br />
            上传后文件将自动同步到图库，并尝试根据文件名更新数据库。
          </n-p>
        </n-upload-dragger>
      </n-upload>
    </n-card>

    <n-card title="📊 上传记录与数据关联">
      <template #header-extra>
        <n-text depth="3" style="font-size: 12px">
          <n-icon><InformationCircleOutline /></n-icon>
          文件名需与数据库 formatted_name 一致才能自动关联
        </n-text>
      </template>
      <n-data-table
        :columns="columns"
        :data="uploadedData"
        :pagination="{ pageSize: 10 }"
        :bordered="false"
      />
    </n-card>
  </div>
</template>

<style scoped>
.upload-manager {
  max-width: 1200px;
  margin: 0 auto;
}
</style>