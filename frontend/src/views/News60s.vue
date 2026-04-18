<script setup lang="ts">
import { ref, onMounted } from 'vue'
import {
  NCard, NGrid, NGi, NTabs, NTabPane, NList, NListItem, NThing, NTag,
  NSpin, NTimeline, NTimelineItem, NStatistic, NSpace, NIcon, NEmpty, NImage, NButton,
  NDataTable
} from 'naive-ui'
import {
  NewspaperOutline, HardwareChipOutline, TimeOutline,
  TrendingUpOutline, GameControllerOutline,
  CalendarOutline, LinkOutline, WalletOutline
} from '@vicons/ionicons5'

// --- 类型定义 ---

// 1. 60s 读懂世界
interface News60sData {
  date: string;
  news: string[];
  cover: string;
  tip: string;
  image: string;
  link: string;
  updated: string;
  day_of_week: string;
  lunar_date: string;
}

// 2. AI 资讯
interface NewsAIItem {
  title: string;
  detail: string;
  link: string;
  source: string;
  date: string;
}

// interface NewsAIData {
//   date: string;
//   news: NewsAIItem[];
// }

// 3. 历史上的今天
interface HistoryItem {
  title: string;
  year: string;
  description: string;
  event_type: string;
  link: string;
}

// interface HistoryData {
//   date: string;
//   items: HistoryItem[];
// }

// 4. 汇率
interface RateItem {
  currency: string;
  rate: number;
}

// interface ExchangeRateData {
//   base_code: string;
//   updated: string;
//   rates: RateItem[];
// }

// 5. Epic 游戏
interface EpicGame {
  id: string;
  title: string;
  cover: string;
  original_price_desc: string;
  description: string;
  is_free_now: boolean;
  free_start: string;
  free_end: string;
  link: string;
}

// 6. 黄金价格
interface MetalItem {
  name: string;
  sell_price: string;
  today_price: string;
  high_price: string;
  low_price: string;
  unit: string;
  updated: string;
}

interface StoreItem {
  brand: string;
  product: string;
  price: string;
  unit: string;
  formatted: string;
  updated: string;
}

interface BankItem {
  bank: string;
  product: string;
  price: string;
  unit: string;
  formatted: string;
  updated: string;
}

interface RecycleItem {
  type: string;
  price: string;
  unit: string;
  formatted: string;
  purity: string;
  updated: string;
}

interface GoldData {
  date: string;
  metals: MetalItem[];
  stores: StoreItem[];
  banks: BankItem[];
  recycle: RecycleItem[];
}

// --- 状态定义 ---
const loading = ref(true)
const news60s = ref<News60sData | null>(null)
const newsAI = ref<NewsAIItem[]>([])
const historyEvents = ref<HistoryItem[]>([])
const exchangeRates = ref<RateItem[]>([])
const epicGames = ref<EpicGame[]>([])
const goldData = ref<GoldData | null>(null)

// --- 数据获取函数 ---
const fetchData = async (url: string) => {
  try {
    const token = localStorage.getItem('token')
    const headers: HeadersInit = {}
    if (token) {
      headers['Authorization'] = `Bearer ${token}`
    }
    
    const res = await fetch(url, {
      headers
    })
    if (!res.ok) throw new Error(`HTTP error! status: ${res.status}`)
    const json = await res.json()
    return json.data
  } catch (e) {
    console.error(`Failed to fetch ${url}:`, e)
    return null
  }
}

const loadAllData = async () => {
  loading.value = true

  // 1. 获取 60s 新闻
  const data60s = await fetchData('/api/news60s/60s')
  if (data60s) {
    news60s.value = data60s
  }

  // 2. 获取 AI 新闻
  const dataAI = await fetchData('/api/news60s/ai-news')
  if (dataAI && dataAI.news) {
    newsAI.value = dataAI.news
  }

  // 3. 获取历史上的今天
  const dataHistory = await fetchData('/api/news60s/today-in-history')
  if (dataHistory && dataHistory.items) {
    historyEvents.value = dataHistory.items
  }

  // 4. 获取汇率
  const dataRate = await fetchData('/api/news60s/exchange-rate')
  if (dataRate && dataRate.rates) {
    // 过滤出一些常见货币，避免列表过长
    const commonCurrencies = ['USD', 'EUR', 'JPY', 'GBP', 'HKD', 'AUD', 'CAD', 'SGD', 'RUB', 'KRW']
    exchangeRates.value = (dataRate.rates as RateItem[]).filter(r => commonCurrencies.includes(r.currency))
  }

  // 5. 获取 Epic 游戏
  const dataEpic = await fetchData('/api/news60s/epic')
  if (dataEpic && Array.isArray(dataEpic)) {
    epicGames.value = dataEpic
  }

  // 6. 获取黄金价格
  const dataGold = await fetchData('/api/news60s/gold-price')
  if (dataGold) {
    goldData.value = dataGold
  }

  loading.value = false
}

const openLink = (url: string) => {
  if (url) window.open(url, '_blank')
}

// --- 表格列定义 ---
const storeColumns = [
  { title: '品牌', key: 'brand' },
  { title: '产品', key: 'product' },
  { title: '价格', key: 'formatted', render: (row: StoreItem) => h('span', { style: 'color: #d03050; font-weight: bold' }, row.formatted) },
  { title: '更新时间', key: 'updated' }
]

const bankColumns = [
  { title: '银行', key: 'bank' },
  { title: '产品', key: 'product' },
  { title: '价格', key: 'formatted', render: (row: BankItem) => h('span', { style: 'color: #d03050; font-weight: bold' }, row.formatted) },
  { title: '更新时间', key: 'updated' }
]

const recycleColumns = [
  { title: '类型', key: 'type' },
  { title: '纯度', key: 'purity' },
  { title: '回收价', key: 'formatted', render: (row: RecycleItem) => h('span', { style: 'color: #18a058; font-weight: bold' }, row.formatted) },
  { title: '更新时间', key: 'updated' }
]

import { h } from 'vue'

onMounted(() => {
  loadAllData()
})
</script>

<template>
  <div class="news-page">
    <div class="page-header">
      <h2>🌍 每日资讯聚合</h2>
      <p class="subtitle">汇聚全球动态，掌握历史瞬间</p>
    </div>

    <n-spin :show="loading">
      <n-grid :x-gap="16" :y-gap="16" cols="1 m:2 l:3" responsive="screen">

        <!-- 1. 新闻聚合模块 (占据较大空间) -->
        <n-gi span="1 m:2 l:2">
          <n-card content-style="padding: 0;">
            <n-tabs type="line" size="large" :tabs-padding="20" animated>

              <!-- Tab 1: 60s 读懂世界 -->
              <n-tab-pane name="60s" tab="60s读懂世界">
                <template #tab>
                  <n-space align="center" :size="6">
                    <n-icon><NewspaperOutline /></n-icon>
                    <span>60s读懂世界</span>
                  </n-space>
                </template>

                <div class="news-container" v-if="news60s">
                  <!-- 顶部头图和日期 -->
                  <div class="news-header-banner" :style="{ backgroundImage: `url(${news60s.cover})` }">
                    <div class="banner-overlay">
                      <div class="banner-date">
                        <span class="day">{{ news60s.date.split('-')[2] }}</span>
                        <span class="ym">{{ news60s.date.split('-')[0] }}.{{ news60s.date.split('-')[1] }}</span>
                      </div>
                      <div class="banner-info">
                        <div class="weekday">{{ news60s.day_of_week }}</div>
                        <div class="lunar">{{ news60s.lunar_date }}</div>
                      </div>
                    </div>
                  </div>

                  <!-- 每日寄语 -->
                  <div class="daily-tip">
                    <n-icon size="20" color="#f0a020"><CalendarOutline /></n-icon>
                    <span>{{ news60s.tip }}</span>
                  </div>

                  <!-- 新闻列表 -->
                  <n-list>
                    <n-list-item v-for="(item, index) in news60s.news" :key="index">
                      <div class="news-item">
                        <span class="news-index">{{ index + 1 }}</span>
                        <span class="news-content">{{ item }}</span>
                      </div>
                    </n-list-item>
                  </n-list>

                  <!-- 底部链接 -->
                  <div class="news-footer" v-if="news60s.link">
                    <n-button text type="primary" @click="openLink(news60s.link)">
                      <template #icon><n-icon><LinkOutline /></n-icon></template>
                      查看原文
                    </n-button>
                  </div>
                </div>
                <n-empty v-else description="暂无新闻数据" style="padding: 40px" />
              </n-tab-pane>

              <!-- Tab 2: AI 资讯 -->
              <n-tab-pane name="ai" tab="科技资讯快报">
                <template #tab>
                  <n-space align="center" :size="6">
                    <n-icon><HardwareChipOutline /></n-icon>
                    <span>科技资讯快报</span>
                  </n-space>
                </template>
                <div class="news-container">
                  <n-list v-if="newsAI.length > 0">
                    <n-list-item v-for="(item, index) in newsAI" :key="index">
                      <n-thing>
                        <template #header>
                          <span class="ai-title" @click="openLink(item.link)">{{ item.title }}</span>
                        </template>
                        <template #header-extra>
                          <n-tag size="small" :bordered="false">{{ item.source }}</n-tag>
                        </template>
                        <template #description>
                          <div class="ai-detail">{{ item.detail }}</div>
                        </template>
                      </n-thing>
                    </n-list-item>
                  </n-list>
                  <n-empty v-else description="暂无 AI 资讯" style="padding: 40px" />
                </div>
              </n-tab-pane>

              <!-- Tab 3: 今日金价 -->
              <n-tab-pane name="gold" tab="今日金价">
                <template #tab>
                  <n-space align="center" :size="6">
                    <n-icon><WalletOutline /></n-icon>
                    <span>今日金价</span>
                  </n-space>
                </template>
                <div class="news-container" v-if="goldData">
                  <!-- 核心指标 -->
                  <n-grid :x-gap="12" :y-gap="12" cols="2 s:3 m:4" style="margin-bottom: 20px">
                    <n-gi v-for="metal in goldData.metals.slice(0, 4)" :key="metal.name">
                      <n-card size="small" :title="metal.name">
                        <n-statistic>
                          <template #prefix>
                            <span style="font-size: 20px; font-weight: bold; color: #d03050">{{ metal.today_price }}</span>
                          </template>
                          <template #suffix>
                            <span style="font-size: 12px; color: #999">{{ metal.unit }}</span>
                          </template>
                        </n-statistic>
                        <div style="font-size: 12px; color: #666; margin-top: 4px">
                          最高: {{ metal.high_price }}
                        </div>
                      </n-card>
                    </n-gi>
                  </n-grid>

                  <n-tabs type="segment" animated>
                    <n-tab-pane name="store" tab="品牌金价">
                      <n-data-table :columns="storeColumns" :data="goldData.stores" :pagination="{ pageSize: 5 }" size="small" />
                    </n-tab-pane>
                    <n-tab-pane name="bank" tab="银行金条">
                      <n-data-table :columns="bankColumns" :data="goldData.banks" :pagination="{ pageSize: 5 }" size="small" />
                    </n-tab-pane>
                    <n-tab-pane name="recycle" tab="回收价格">
                      <n-data-table :columns="recycleColumns" :data="goldData.recycle" :pagination="{ pageSize: 5 }" size="small" />
                    </n-tab-pane>
                  </n-tabs>
                </div>
                <n-empty v-else description="暂无金价数据" style="padding: 40px" />
              </n-tab-pane>

            </n-tabs>
          </n-card>
        </n-gi>

        <!-- 右侧/下方 小模块区域 -->
        <n-gi span="1 m:2 l:1">
          <n-space vertical :size="16">

            <!-- 2. 实时汇率 -->
            <n-card title="实时汇率 (CNY 基准)" size="small">
              <template #header-extra><n-icon><TrendingUpOutline /></n-icon></template>
              <div v-if="exchangeRates.length > 0" class="rate-grid">
                <div v-for="rate in exchangeRates" :key="rate.currency" class="rate-item">
                  <div class="rate-name">{{ rate.currency }}</div>
                  <div class="rate-value">{{ (1 / rate.rate).toFixed(4) }}</div>
                  <div class="rate-desc">1 {{ rate.currency }} ≈</div>
                </div>
              </div>
              <n-empty v-else description="暂无汇率数据" />
            </n-card>

            <!-- 3. Epic 喜加一 -->
            <n-card title="Epic 喜加一" size="small">
              <template #header-extra><n-icon><GameControllerOutline /></n-icon></template>
              <n-list v-if="epicGames.length > 0">
                <n-list-item v-for="(game, idx) in epicGames" :key="idx">
                  <n-thing>
                    <template #avatar>
                      <n-image width="60" :src="game.cover" object-fit="cover" style="border-radius: 4px" />
                    </template>
                    <template #header>
                      <span class="game-title" @click="openLink(game.link)">{{ game.title }}</span>
                    </template>
                    <template #description>
                      <n-space size="small" style="margin-top: 4px">
                        <n-tag type="success" size="small" v-if="game.is_free_now">免费领取中</n-tag>
                        <n-tag type="warning" size="small" v-else>即将免费</n-tag>
                        <span style="text-decoration: line-through; color: #999; font-size: 12px">{{ game.original_price_desc }}</span>
                      </n-space>
                    </template>
                  </n-thing>
                </n-list-item>
              </n-list>
              <n-empty v-else description="暂无免费游戏" />
            </n-card>

            <!-- 4. 历史上的今天 -->
            <n-card title="历史上的今天" size="small" style="max-height: 500px; overflow-y: auto;">
              <template #header-extra><n-icon><TimeOutline /></n-icon></template>
              <n-timeline v-if="historyEvents.length > 0">
                <n-timeline-item
                  v-for="(event, idx) in historyEvents"
                  :key="idx"
                  type="info"
                  :title="event.year"
                  :time="event.event_type === 'birth' ? '出生' : (event.event_type === 'death' ? '逝世' : '事件')"
                >
                  <div class="history-content">
                    <div class="history-title" @click="openLink(event.link)">{{ event.title }}</div>
                    <div class="history-desc">{{ event.description }}</div>
                  </div>
                </n-timeline-item>
              </n-timeline>
              <n-empty v-else description="暂无历史数据" />
            </n-card>

          </n-space>
        </n-gi>

      </n-grid>
    </n-spin>
  </div>
</template>

<style scoped>
.news-page {
  padding: 0;
  max-width: 1400px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 20px;
}

.page-header h2 {
  margin: 0;
  font-size: 24px;
  color: #333;
}

.subtitle {
  margin: 4px 0 0 0;
  color: #666;
  font-size: 14px;
}

.news-container {
  padding: 0 20px 20px 20px;
  max-height: 800px;
  overflow-y: auto;
}

/* 60s 样式优化 */
.news-header-banner {
  height: 120px;
  background-size: cover;
  background-position: center;
  border-radius: 8px;
  margin-bottom: 16px;
  position: relative;
  overflow: hidden;
}

.banner-overlay {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: linear-gradient(to right, rgba(0,0,0,0.7), rgba(0,0,0,0.3));
  display: flex;
  align-items: center;
  padding: 0 24px;
  color: white;
}

.banner-date {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-right: 20px;
  padding-right: 20px;
  border-right: 1px solid rgba(255,255,255,0.3);
}

.banner-date .day {
  font-size: 32px;
  font-weight: bold;
  line-height: 1;
}

.banner-date .ym {
  font-size: 12px;
  opacity: 0.8;
}

.banner-info .weekday {
  font-size: 18px;
  font-weight: bold;
}

.banner-info .lunar {
  font-size: 14px;
  opacity: 0.9;
}

.daily-tip {
  background-color: #fff7e6;
  padding: 12px 16px;
  border-radius: 6px;
  color: #d48806;
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 16px;
  font-size: 14px;
}

.news-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 8px 0;
}

.news-index {
  display: flex;
  align-items: center;
  justify-content: center;
  min-width: 24px;
  height: 24px;
  background-color: #f0f9eb;
  color: #18a058;
  border-radius: 4px;
  font-size: 12px;
  font-weight: bold;
  flex-shrink: 0;
}

.news-content {
  font-size: 15px;
  line-height: 1.6;
  color: #333;
}

.news-footer {
  margin-top: 16px;
  text-align: right;
}

/* AI News 样式 */
.ai-title {
  font-weight: bold;
  cursor: pointer;
  transition: color 0.2s;
}
.ai-title:hover {
  color: #2080f0;
}
.ai-detail {
  font-size: 13px;
  color: #666;
  margin-top: 4px;
  line-height: 1.5;
}

/* 汇率样式 */
.rate-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

.rate-item {
  background-color: #f9f9f9;
  padding: 10px;
  border-radius: 6px;
  text-align: center;
}

.rate-name {
  font-size: 14px;
  font-weight: bold;
  color: #333;
}

.rate-value {
  font-size: 18px;
  font-weight: bold;
  color: #18a058;
  margin: 4px 0;
}

.rate-desc {
  font-size: 12px;
  color: #999;
}

/* Epic 样式 */
.game-title {
  font-weight: bold;
  cursor: pointer;
}
.game-title:hover {
  color: #2080f0;
}

/* 历史上的今天样式 */
.history-title {
  font-weight: bold;
  color: #333;
  cursor: pointer;
  margin-bottom: 4px;
}
.history-title:hover {
  color: #2080f0;
}
.history-desc {
  font-size: 12px;
  color: #666;
  line-height: 1.5;
}
</style>