<script setup lang="ts">
import { ref } from 'vue'
import {
  NCard, NInput, NButton, NSpace, NRadioGroup, NRadioButton,
  NAlert, useMessage, NIcon, NGrid, NGi, NSwitch
} from 'naive-ui'
import { CodeSlashOutline, CopyOutline, TrashOutline, EyeOutline } from '@vicons/ionicons5'
import VueJsonPretty from 'vue-json-pretty'
import 'vue-json-pretty/lib/styles.css'

const message = useMessage()

// 输入的原始字符串
const rawContent = ref('')
// 格式化后的 JSON 对象 (用于 VueJsonPretty 展示)
const jsonObj = ref<any>(null)
// 是否展示树状视图
const showTree = ref(true)

const indent = ref(4)
const loading = ref(false)
const errorMsg = ref('')

const handleFormat = async () => {
  if (!rawContent.value.trim()) {
    message.warning('内容为空')
    return
  }

  loading.value = true
  errorMsg.value = ''
  jsonObj.value = null

  try {
    // 1. 尝试前端直接解析 (速度快)
    try {
      jsonObj.value = JSON.parse(rawContent.value)
      // 同时更新输入框为格式化后的文本
      rawContent.value = JSON.stringify(jsonObj.value, null, indent.value)
      message.success('格式化成功')
    } catch (e) {
      // 2. 如果前端解析失败，尝试调用后端 (后端可能有更强的容错或修复能力，比如 json5)
      // 这里暂时保留调用后端的逻辑，如果你后端有特殊处理的话
      const res = await fetch('/api/tools/json/format', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          raw_data: rawContent.value,
          indent: indent.value,
          sort_keys: false
        })
      })
      const data = await res.json()

      if (data.status === 'success') {
        rawContent.value = data.result
        jsonObj.value = JSON.parse(data.result)
        message.success('格式化成功 (后端修复)')
      } else {
        errorMsg.value = data.message
        message.error('格式化失败，请检查 JSON 语法')
      }
    }
  } catch (e: any) {
    errorMsg.value = `请求异常: ${e.message}`
  } finally {
    loading.value = false
  }
}

const copyContent = async () => {
  if (!rawContent.value) return
  try {
    await navigator.clipboard.writeText(rawContent.value)
    message.success('已复制到剪贴板')
  } catch (err) {
    message.error('复制失败')
  }
}

const clearAll = () => {
  rawContent.value = ''
  jsonObj.value = null
  errorMsg.value = ''
}
</script>

<template>
  <div class="tool-container">
    <n-card title="🛠️ JSON 格式化">
      <template #header-extra>
        <n-space align="center">
          <span>树状视图:</span>
          <n-switch v-model:value="showTree" size="small" />
          <n-divider vertical />
          <span>缩进:</span>
          <n-radio-group v-model:value="indent" size="small">
            <n-radio-button :value="2">2空格</n-radio-button>
            <n-radio-button :value="4">4空格</n-radio-button>
          </n-radio-group>
        </n-space>
      </template>

      <!-- 顶部操作栏 -->
      <n-space style="margin-bottom: 12px">
        <n-button type="primary" :loading="loading" @click="handleFormat">
          <template #icon>
            <n-icon><CodeSlashOutline /></n-icon>
          </template>
          格式化
        </n-button>

        <n-button @click="copyContent">
          <template #icon>
            <n-icon><CopyOutline /></n-icon>
          </template>
          复制
        </n-button>

        <n-button type="error" ghost @click="clearAll">
          <template #icon>
            <n-icon><TrashOutline /></n-icon>
          </template>
          清空
        </n-button>
      </n-space>

      <n-grid :x-gap="12" :cols="showTree ? 2 : 1" style="height: 600px">
        <!-- 左侧：源码编辑 -->
        <n-gi>
          <div class="editor-pane">
            <n-input
              v-model:value="rawContent"
              type="textarea"
              placeholder="在此粘贴 JSON..."
              class="json-input"
              :status="errorMsg ? 'error' : undefined"
            />
          </div>
        </n-gi>

        <!-- 右侧：树状预览 -->
        <n-gi v-if="showTree">
          <div class="preview-pane">
            <div v-if="jsonObj" class="json-tree-wrapper">
              <vue-json-pretty
                :data="jsonObj"
                :deep="3"
                :show-length="true"
                :show-line="true"
                :show-icon="true"
                :show-select-controller="true"
              />
            </div>
            <div v-else class="empty-tip">
              <n-icon size="48" color="#ccc"><EyeOutline /></n-icon>
              <p>点击“格式化”查看树状视图</p>
            </div>
          </div>
        </n-gi>
      </n-grid>

      <!-- 错误提示 -->
      <n-alert v-if="errorMsg" type="error" title="解析错误" style="margin-top: 12px">
        <pre style="white-space: pre-wrap; margin: 0;">{{ errorMsg }}</pre>
      </n-alert>
    </n-card>
  </div>
</template>

<style scoped>
.tool-container {
  max-width: 1400px;
  margin: 0 auto;
}

.editor-pane, .preview-pane {
  height: 100%;
  border: 1px solid #efeff5;
  border-radius: 4px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.json-input {
  height: 100%;
  font-family: 'Fira Code', 'Consolas', monospace;
  font-size: 13px;
  border: none;
}

/* 强制让 n-input 的 textarea 填满容器 */
:deep(.n-input-wrapper), :deep(.n-input__textarea-el) {
  height: 100%;
}

.preview-pane {
  background-color: #f9f9f9;
  overflow: auto; /* 允许滚动 */
}

.json-tree-wrapper {
  padding: 16px;
  font-size: 13px;
}

.empty-tip {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #999;
}
</style>