<script setup lang="ts">
import { ref, computed, onUnmounted } from 'vue'
import {
  NCard, NForm, NFormItem, NInput, NInputNumber,
  NCheckboxGroup, NCheckbox, NButton, NLog, NTag, NSpace,
  NProgress, NGrid, NGi, NStatistic, NDescriptions, NDescriptionsItem,
  NDivider, NAlert
} from 'naive-ui'

// --- 状态定义 ---
const keyword = ref('RG 1/144')
const startPage = ref(1)
const endPage = ref(1)
const downloadTypes = ref(['img', 'name'])
const loading = ref(false)
const taskId = ref('')
const taskStatus = ref('')
const logs = ref('')

// 统计与计时
const progress = ref(0)
const stats = ref({
  success: 0,
  fail: 0,
  total_found: 0
})
const startTime = ref(0)
const duration = ref('00:00:00')
let timerInterval: any = null

// --- 计算属性：技术信息展示 ---

// 1. 推测目标网站的 URL（方便用户确认爬取源）
const targetSourceUrl = computed(() => {
  const encodedKw = encodeURIComponent(keyword.value)
  return `https://manual.bandai-hobby.net/?sort=old&freeword=${encodedKw}&page=${startPage.value}`
})

// 2. 推测服务器端存储路径（基于 keyword）
const serverStoragePath = computed(() => {
  // 简单的路径清理模拟，与后端逻辑保持一致
  const cleanName = keyword.value.replace(/ /g, '_').replace(/\//g, '-')
  return `/app/static/downloads/${cleanName}`
})

// 3. Web 访问基础路径
const webAccessPath = computed(() => {
  const cleanName = keyword.value.replace(/ /g, '_').replace(/\//g, '-')
  return `/downloads/${cleanName}/`
})

// --- 方法 ---

// 计时器逻辑
const startTimer = () => {
  startTime.value = Date.now()
  duration.value = '00:00:00'
  if (timerInterval) clearInterval(timerInterval)

  timerInterval = setInterval(() => {
    const diff = Math.floor((Date.now() - startTime.value) / 1000)
    const h = Math.floor(diff / 3600).toString().padStart(2, '0')
    const m = Math.floor((diff % 3600) / 60).toString().padStart(2, '0')
    const s = (diff % 60).toString().padStart(2, '0')
    duration.value = `${h}:${m}:${s}`
  }, 1000)
}

const stopTimer = () => {
  if (timerInterval) clearInterval(timerInterval)
}

const startCrawl = async () => {
  loading.value = true
  logs.value = '' // 清空旧日志
  progress.value = 0
  stats.value = { success: 0, fail: 0, total_found: 0 }

  startTimer()

  try {
    const token = localStorage.getItem('token')
    const res = await fetch('/api/crawler/start', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({
        keyword: keyword.value,
        start_page: startPage.value,
        end_page: endPage.value,
        download_config: downloadTypes.value.join(',')
      })
    })
    const data = await res.json()
    taskId.value = data.task_id
    taskStatus.value = 'Submitted'
    logs.value += `[System] Task ID Generated: ${taskId.value}\n[System] Waiting for worker...\n`
    pollStatus()
  } catch (e) {
    logs.value += `[Error] Submission Failed: ${e}\n`
    loading.value = false
    stopTimer()
  }
}

const pollStatus = () => {
  const interval = setInterval(async () => {
    try {
      const token = localStorage.getItem('token')
      const res = await fetch(`/api/crawler/status/${taskId.value}`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      })
      const data = await res.json()
      taskStatus.value = data.status

      if (data.info) {
         if (data.info.progress !== undefined) progress.value = data.info.progress
         if (data.info.stats) stats.value = data.info.stats

         if (data.info.logs && Array.isArray(data.info.logs)) {
             const newLogs = data.info.logs.join('\n') + '\n'
             if (!logs.value.includes(newLogs.trim())) {
                logs.value += newLogs
             }
         }
      }

      if (data.status === 'SUCCESS' || data.status === 'FAILURE') {
        clearInterval(interval)
        stopTimer()
        loading.value = false
        logs.value += `[System] Process Finished with status: ${data.status}\n`
      }
    } catch (e) {
      clearInterval(interval)
      stopTimer()
      loading.value = false
    }
  }, 1000)
}

onUnmounted(() => {
  stopTimer()
})
</script>

<template>
  <n-card title="🤖 Bandai 爬虫控制台" style="margin-top: 16px" size="medium">
    <template #header-extra>
      <n-tag type="info" size="small" round>v1.2 Pro</n-tag>
    </template>

    <!-- 顶部：紧凑型配置表单 -->
    <n-form label-placement="left" label-width="auto" size="small">
      <n-grid :cols="24" :x-gap="12">
        <n-gi :span="10">
          <n-form-item label="Target Keyword">
            <n-input v-model:value="keyword" placeholder="e.g. RG 1/144" />
          </n-form-item>
        </n-gi>
        <n-gi :span="7">
           <!-- 简单的页码范围输入 -->
          <n-form-item label="Page Range">
             <n-input-number v-model:value="startPage" :min="1" style="width: 100%" placeholder="Start" />
             <span style="margin: 0 8px">-</span>
             <n-input-number v-model:value="endPage" :min="1" style="width: 100%" placeholder="End" />
          </n-form-item>
        </n-gi>
        <n-gi :span="7">
           <n-form-item label="Options">
            <n-checkbox-group v-model:value="downloadTypes">
              <n-space>
                <n-checkbox value="img" label="Images" />
                <n-checkbox value="pdf" label="PDFs" />
              </n-space>
            </n-checkbox-group>
          </n-form-item>
        </n-gi>
      </n-grid>

      <!-- 操作栏 -->
      <n-button type="primary" :loading="loading" @click="startCrawl" block secondary strong>
        <template #icon>
          <span v-if="!loading">🚀</span>
          <span v-else>⏳</span>
        </template>
        {{ loading ? 'Running Task...' : 'Initialize & Start Task' }}
      </n-button>
    </n-form>

    <n-divider style="margin: 16px 0" />

    <!-- 监控仪表盘 (任务开始后显示) -->
    <div v-if="taskId">

      <!-- 1. 技术详情面板 -->
      <n-alert title="Task Metadata & Routing" type="info" :bordered="false" style="margin-bottom: 16px">
        <n-descriptions label-placement="left" size="small" :column="2" content-style="font-family: monospace;">
          <n-descriptions-item label="Task ID">
            {{ taskId }}
          </n-descriptions-item>
          <n-descriptions-item label="Runtime">
            <n-tag type="warning" size="small">{{ duration }}</n-tag>
          </n-descriptions-item>
          <n-descriptions-item label="Target Source">
            <a :href="targetSourceUrl" target="_blank" style="color: #2080f0; text-decoration: none;">
              {{ targetSourceUrl.length > 40 ? targetSourceUrl.substring(0, 40) + '...' : targetSourceUrl }} 🔗
            </a>
          </n-descriptions-item>
          <n-descriptions-item label="Iceberg Table">
            bandai_hobby.models
          </n-descriptions-item>
          <n-descriptions-item label="Server Path">
            {{ serverStoragePath }}
          </n-descriptions-item>
          <n-descriptions-item label="Web Access">
            <a :href="webAccessPath" target="_blank" style="color: #18a058; text-decoration: none;">
              {{ webAccessPath }} 🔗
            </a>
          </n-descriptions-item>
        </n-descriptions>
      </n-alert>

      <!-- 2. 核心指标统计 -->
      <n-grid :cols="4" style="margin-bottom: 16px; text-align: center; background: #f9f9f9; padding: 12px; border-radius: 6px;">
        <n-gi>
          <n-statistic label="Total Found" :value="stats.total_found">
          </n-statistic>
        </n-gi>
        <n-gi>
          <n-statistic label="Success" :value="stats.success">
            <template #prefix><span style="color: green">●</span></template>
          </n-statistic>
        </n-gi>
        <n-gi>
          <n-statistic label="Failed" :value="stats.fail">
             <template #prefix><span style="color: red">●</span></template>
          </n-statistic>
        </n-gi>
        <n-gi>
          <n-statistic label="Progress">
             <template #default>
               <span style="color: #2080f0">{{ progress }}%</span>
             </template>
          </n-statistic>
        </n-gi>
      </n-grid>

      <!-- 进度条 -->
      <n-progress
        type="line"
        :percentage="progress"
        :height="12"
        :border-radius="4"
        :processing="taskStatus === 'STARTED' || taskStatus === 'PROGRESS'"
        style="margin-bottom: 16px"
      />

      <!-- 3. 实时终端日志 -->
      <div style="background: #1e1e1e; padding: 12px; border-radius: 6px; color: #d4d4d4; font-family: 'Consolas', monospace; font-size: 12px;">
        <div style="margin-bottom: 8px; color: #888; border-bottom: 1px solid #333; padding-bottom: 4px;">
          > Terminal Output
        </div>
        <n-log
          :log="logs"
          :rows="12"
          style="color: #a9b7c6;"
        />
      </div>
    </div>

    <div v-else style="text-align: center; color: #ccc; padding: 20px;">
      Ready to start new scraping session.
    </div>
  </n-card>
</template>