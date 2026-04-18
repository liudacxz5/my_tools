<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { NCard, NGrid, NGi, NStatistic, NIcon, NSpace, NTag, NDivider, NProgress, NSkeleton, NAlert, NCollapse, NCollapseItem } from 'naive-ui'
import { ServerOutline, GameControllerOutline, CloudDownloadOutline, CalendarOutline, CafeOutline, HourglassOutline, RocketOutline } from '@vicons/ionicons5'

// 定义摸鱼接口的数据类型
interface MoyuData {
  date: {
    gregorian: string
    weekday: string
    lunar: {
      yearCN: string
      monthCN: string
      dayCN: string
      zodiac: string
      yearGanZhi: string
    }
  }
  today: {
    isWorkday: boolean
    holidayName: string | null
  }
  progress: {
    week: { percentage: number }
    month: { percentage: number }
    year: { percentage: number }
  }
  nextHoliday: {
    name: string
    date: string
    until: number
    duration: number
    workdays: string[]
  }
  countdown: {
    toWeekEnd: number
    toFriday: number
    toMonthEnd: number
    toYearEnd: number
  }
  moyuQuote: string
}

const moyuData = ref<MoyuData | null>(null)
const loading = ref(true)
const error = ref(false)

const fetchMoyuData = async () => {
  try {
    const res = await fetch('/api/news60s/moyu')
    if (!res.ok) throw new Error('Network response was not ok')
    const json = await res.json()
    if (json.code === 200) {
      moyuData.value = json.data
    }
  } catch (e) {
    console.error('Failed to fetch moyu data:', e)
    error.value = true
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchMoyuData()
})
</script>

<template>
  <div class="dashboard">
    <h2>👋 欢迎回来，Master</h2>
    <p style="color: #666; margin-bottom: 24px">这里是您的个人全栈工具集控制中心。</p>

    <!-- 摸鱼日报卡片 -->
    <n-card title="🐟 摸鱼办提醒您" style="margin-bottom: 24px" :segmented="{ content: true }">
      <template #header-extra>
        <n-tag type="success" v-if="moyuData?.today.isWorkday">💼 工作日</n-tag>
        <n-tag type="warning" v-else>🏖️ 休息日</n-tag>
      </template>

      <div v-if="loading">
        <n-space vertical>
          <n-skeleton text :repeat="2" />
          <n-skeleton height="100px" width="100%" />
          <n-skeleton height="40px" width="60%" />
        </n-space>
      </div>

      <div v-else-if="error">
        <n-alert type="warning">摸鱼数据加载失败，请稍后再试。</n-alert>
      </div>

      <div v-else-if="moyuData">
        <!-- 1. 日期头部信息 (始终显示) -->
        <div class="date-section">
          <n-grid :cols="1" :y-gap="8">
            <n-gi>
              <div class="date-row">
                <span class="date-icon">📆</span>
                <span class="date-text">{{ moyuData.date.gregorian }} {{ moyuData.date.weekday }}</span>
              </div>
            </n-gi>
            <n-gi>
              <div class="date-row">
                <span class="date-icon">🌙</span>
                <span class="lunar-text">农历 {{ moyuData.date.lunar.yearCN }} {{ moyuData.date.lunar.monthCN }}{{ moyuData.date.lunar.dayCN }}</span>
              </div>
            </n-gi>
            <n-gi>
              <div class="date-row">
                <span class="date-icon">🐯</span>
                <span class="lunar-text">{{ moyuData.date.lunar.zodiac }}年 {{ moyuData.date.lunar.yearGanZhi }}</span>
              </div>
            </n-gi>
          </n-grid>

          <div class="work-tip" v-if="moyuData.today.isWorkday">
            💼 今天是工作日，低调摸鱼，注意老板！
          </div>
          <div class="work-tip rest" v-else>
            🏖️ 今天是休息日，尽情享受生活吧！
          </div>
        </div>

        <!-- 可折叠区域 -->
        <n-collapse :default-expanded-names="[]">
          <n-collapse-item title="查看详细摸鱼数据" name="details">
            <n-divider style="margin-top: 0" />

            <!-- 2. 倒计时区域 -->
            <div class="section-title">
              <n-icon><HourglassOutline /></n-icon> 摸鱼倒计时
            </div>
            <n-grid :x-gap="12" :y-gap="12" cols="2 s:3 m:5" style="margin-bottom: 20px">
              <n-gi>
                <n-statistic label="距离周末" :value="moyuData.countdown.toWeekEnd">
                  <template #suffix>天</template>
                </n-statistic>
              </n-gi>
              <n-gi>
                <n-statistic label="距离周五" :value="moyuData.countdown.toFriday">
                  <template #suffix>天</template>
                </n-statistic>
              </n-gi>
              <n-gi>
                <n-statistic label="距离月底" :value="moyuData.countdown.toMonthEnd">
                  <template #suffix>天</template>
                </n-statistic>
              </n-gi>
              <n-gi>
                <n-statistic label="距离年底" :value="moyuData.countdown.toYearEnd">
                  <template #suffix>天</template>
                </n-statistic>
              </n-gi>
              <n-gi>
                <n-statistic :label="`距离${moyuData.nextHoliday.name}`" :value="moyuData.nextHoliday.until" class="highlight-stat">
                  <template #suffix>天</template>
                </n-statistic>
              </n-gi>
            </n-grid>

            <!-- 3. 进度条区域 -->
            <div class="section-title">
              <n-icon><RocketOutline /></n-icon> 摸鱼进度条
            </div>
            <div class="progress-container">
              <div class="progress-item">
                <div class="progress-label">本周</div>
                <n-progress type="line" :percentage="moyuData.progress.week.percentage" :height="18" :border-radius="4" :fill-border-radius="0" status="success">
                  {{ moyuData.progress.week.percentage }}%
                </n-progress>
              </div>
              <div class="progress-item">
                <div class="progress-label">本月</div>
                <n-progress type="line" :percentage="moyuData.progress.month.percentage" :height="18" :border-radius="4" :fill-border-radius="0" status="warning">
                  {{ moyuData.progress.month.percentage }}%
                </n-progress>
              </div>
              <div class="progress-item">
                <div class="progress-label">本年</div>
                <n-progress type="line" :percentage="moyuData.progress.year.percentage" :height="18" :border-radius="4" :fill-border-radius="0" status="error">
                  {{ moyuData.progress.year.percentage }}%
                </n-progress>
              </div>
            </div>

            <n-divider />

            <!-- 4. 下一个假期详情 -->
            <div class="section-title">
              <n-icon><CalendarOutline /></n-icon> 下一个带薪摸鱼日
            </div>
            <n-grid :cols="1" :y-gap="8" class="holiday-info">
              <n-gi>🎊 节日：<b>{{ moyuData.nextHoliday.name }}</b></n-gi>
              <n-gi>📅 日期：{{ moyuData.nextHoliday.date }}</n-gi>
              <n-gi>⏱️ 时长：{{ moyuData.nextHoliday.duration }} 天</n-gi>
              <n-gi>
                💼 调休：
                <span v-if="moyuData.nextHoliday.workdays && moyuData.nextHoliday.workdays.length > 0" style="color: #d03050">
                  需要调休 ({{ moyuData.nextHoliday.workdays.join(', ') }})
                </span>
                <span v-else style="color: #18a058">无需调休，爽！</span>
              </n-gi>
            </n-grid>

            <n-divider />

            <!-- 5. 语录 -->
            <div class="quote-box">
              <n-icon size="20" color="#f0a020" style="margin-right: 8px"><CafeOutline /></n-icon>
              <span class="quote-text">{{ moyuData.moyuQuote }}</span>
            </div>
          </n-collapse-item>
        </n-collapse>
      </div>
    </n-card>

    <!-- 原有的统计卡片 -->
    <n-grid :x-gap="12" :y-gap="12" cols="1 s:2 m:3">
      <n-gi>
        <n-card>
          <n-statistic label="系统状态" value="在线">
            <template #prefix>
              <n-icon color="green"><ServerOutline /></n-icon>
            </template>
          </n-statistic>
        </n-card>
      </n-gi>
      <n-gi>
        <n-card>
          <n-statistic label="已集成工具" value="2">
            <template #prefix>
              <n-icon color="#2080f0"><GameControllerOutline /></n-icon>
            </template>
            <template #suffix>个</template>
          </n-statistic>
        </n-card>
      </n-gi>
      <n-gi>
        <n-card>
          <n-statistic label="累计爬取资源" value="0">
            <template #prefix>
              <n-icon color="#f0a020"><CloudDownloadOutline /></n-icon>
            </template>
          </n-statistic>
        </n-card>
      </n-gi>
    </n-grid>

    <n-card title="快速开始" style="margin-top: 24px">
      请点击左侧菜单栏的 <b>Bandai 爬虫</b> 开始您的第一个任务。
    </n-card>
  </div>
</template>

<style scoped>
.dashboard {
  max-width: 1200px;
  margin: 0 auto;
}

.date-section {
  margin-bottom: 16px;
}

.date-row {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  color: #333;
}

.date-text {
  font-weight: bold;
  font-size: 16px;
}

.lunar-text {
  color: #666;
}

.work-tip {
  margin-top: 12px;
  padding: 8px 12px;
  background-color: #f0f9eb;
  color: #18a058;
  border-radius: 4px;
  font-size: 14px;
}

.work-tip.rest {
  background-color: #fdf6ec;
  color: #e6a23c;
}

.section-title {
  font-weight: bold;
  font-size: 15px;
  margin-bottom: 12px;
  display: flex;
  align-items: center;
  gap: 6px;
  color: #333;
}

.highlight-stat :deep(.n-statistic-value__content) {
  color: #d03050;
}

.progress-container {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.progress-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.progress-label {
  width: 40px;
  font-size: 13px;
  color: #666;
}

.holiday-info {
  background-color: #f9f9f9;
  padding: 12px;
  border-radius: 6px;
  font-size: 14px;
  color: #333;
}

.quote-box {
  background-color: #fff7e6;
  padding: 12px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  color: #d48806;
  border: 1px solid #ffe7ba;
}

.quote-text {
  font-style: italic;
}
</style>