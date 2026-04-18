<script setup lang="ts">
import { ref } from 'vue'
import {
  NCard, NInput, NButton, NSpace, NRadioGroup, NRadioButton,
  NAlert, useMessage, NIcon, NGrid, NGi
} from 'naive-ui'
import { CodeSlashOutline, CopyOutline, TrashOutline } from '@vicons/ionicons5'

const message = useMessage()

// 输入的原始 SQL
const rawSql = ref('')
// 格式化后的 SQL
const formattedSql = ref('')

const keywordCase = ref('upper') // upper, lower, capitalize
const indentStyle = ref('standard') // standard, tabular
const reindent = ref(true)
const loading = ref(false)
const errorMsg = ref('')

const handleFormat = async () => {
  if (!rawSql.value.trim()) {
    message.warning('SQL 内容为空')
    return
  }

  loading.value = true
  errorMsg.value = ''
  formattedSql.value = ''

  try {
    const res = await fetch('/api/tools/sql/format', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        sql: rawSql.value,
        keyword_case: keywordCase.value,
        indent_style: indentStyle.value,
        reindent: reindent.value
      })
    })
    
    const data = await res.json()

    if (data.status === 'success') {
      formattedSql.value = data.result
      message.success('格式化成功')
    } else {
      errorMsg.value = data.message
      message.error('格式化失败')
    }
  } catch (e: any) {
    errorMsg.value = `请求异常: ${e.message}`
    message.error('格式化失败')
  } finally {
    loading.value = false
  }
}

const copyContent = async () => {
  if (!formattedSql.value) return
  try {
    await navigator.clipboard.writeText(formattedSql.value)
    message.success('已复制到剪贴板')
  } catch (err) {
    message.error('复制失败')
  }
}

const clearAll = () => {
  rawSql.value = ''
  formattedSql.value = ''
  errorMsg.value = ''
}
</script>

<template>
  <div class="tool-container">
    <n-card title="🗄️ SQL 格式化">
      <template #header-extra>
        <n-space align="center">
          <span>关键字:</span>
          <n-radio-group v-model:value="keywordCase" size="small">
            <n-radio-button value="upper">大写</n-radio-button>
            <n-radio-button value="lower">小写</n-radio-button>
            <n-radio-button value="capitalize">首字母大写</n-radio-button>
          </n-radio-group>
          <n-divider vertical />
          <span>缩进:</span>
          <n-radio-group v-model:value="indentStyle" size="small">
            <n-radio-button value="standard">标准</n-radio-button>
            <n-radio-button value="tabular">表格</n-radio-button>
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

        <n-button @click="copyContent" :disabled="!formattedSql">
          <template #icon>
            <n-icon><CopyOutline /></n-icon>
          </template>
          复制结果
        </n-button>

        <n-button type="error" ghost @click="clearAll">
          <template #icon>
            <n-icon><TrashOutline /></n-icon>
          </template>
          清空
        </n-button>
      </n-space>

      <n-grid :x-gap="12" :cols="2" style="height: 600px">
        <!-- 左侧：原始 SQL -->
        <n-gi>
          <div class="editor-pane">
            <div class="pane-title">原始 SQL</div>
            <n-input
              v-model:value="rawSql"
              type="textarea"
              placeholder="在此粘贴 SQL 语句..."
              class="sql-input"
            />
          </div>
        </n-gi>

        <!-- 右侧：格式化结果 -->
        <n-gi>
          <div class="editor-pane">
            <div class="pane-title">格式化结果</div>
            <n-input
              v-model:value="formattedSql"
              type="textarea"
              placeholder="格式化后的 SQL 将显示在这里..."
              class="sql-input"
              readonly
            />
          </div>
        </n-gi>
      </n-grid>

      <!-- 错误提示 -->
      <n-alert v-if="errorMsg" type="error" title="格式化错误" style="margin-top: 12px">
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

.editor-pane {
  height: 100%;
  border: 1px solid #efeff5;
  border-radius: 4px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.pane-title {
  padding: 8px 12px;
  background: #f5f7f9;
  font-size: 13px;
  font-weight: 600;
  color: #666;
  border-bottom: 1px solid #efeff5;
}

.sql-input {
  height: 100%;
  font-family: 'Fira Code', 'Consolas', monospace;
  font-size: 13px;
  border: none;
}

/* 强制让 n-input 的 textarea 填满容器 */
:deep(.n-input-wrapper), :deep(.n-input__textarea-el) {
  height: 100%;
}
</style>
