<script setup lang="ts">
import { ref, onMounted, watch, computed, h } from 'vue'
import { useRouter } from 'vue-router'
import { useMessage } from 'naive-ui'
import {
  NCard, NGrid, NGridItem, NImage, NButton, NIcon, NTag, NEmpty, NSpin, NInput, NPagination,
  NDataTable, NSpace, NRadioGroup, NRadioButton
} from 'naive-ui'
import { SearchOutline, WarningOutline, GridOutline, ListOutline, DownloadOutline, CreateOutline } from '@vicons/ionicons5'

const router = useRouter()
const message = useMessage()

// 定义接口类型
interface GalleryItem {
  id: number
  name: string
  name_cn?: string  // [新增] 中文名称
  name_jp?: string  // [新增] 日文名称
  image_url: string
  manual_url: string | null
  file_path: string
  release_date?: string  // [新增] 发售日期
}

// 状态定义
const items = ref<GalleryItem[]>([])
const loading = ref(true)
const searchText = ref('')
const debugMode = ref(false)
const viewMode = ref<'grid' | 'list'>('grid') // [新增] 视图模式：grid 或 list

// [新增] 获取用户角色
const userRole = computed(() => {
  try {
    const userStr = localStorage.getItem('user')
    if (userStr) {
      const user = JSON.parse(userStr)
      return user.role || 'user'
    }
  } catch (e) {
    console.error('Failed to parse user info', e)
  }
  return 'user'
})

// [新增] 判断是否为管理员
const isAdmin = computed(() => {
  return userRole.value === 'admin' || userRole.value === 'superuser'
})

// 分页状态
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

// [优化] 使用 sessionStorage 持久化缓存（标签页关闭后失效）
const CACHE_KEY = 'gallery_page_cache'
const STATE_KEY = 'gallery_page_state' // [新增] 保存页面状态（搜索、分页等）

// 从 sessionStorage 恢复缓存
const loadCacheFromStorage = (): Map<number, { items: GalleryItem[], total: number }> => {
  try {
    const cached = sessionStorage.getItem(CACHE_KEY)
    if (cached) {
      const parsed = JSON.parse(cached)
      // [修复] 将字符串键转换为数字键
      const map = new Map<number, { items: GalleryItem[], total: number }>()
      Object.entries(parsed).forEach(([key, value]) => {
        map.set(Number(key), value as { items: GalleryItem[], total: number })
      })
      return map
    }
  } catch (e) {
    console.error('Failed to load cache from sessionStorage', e)
  }
  return new Map()
}

// 保存缓存到 sessionStorage
const saveCacheToStorage = (cache: Map<number, { items: GalleryItem[], total: number }>) => {
  try {
    const obj = Object.fromEntries(cache)
    sessionStorage.setItem(CACHE_KEY, JSON.stringify(obj))
  } catch (e) {
    console.error('Failed to save cache to sessionStorage', e)
  }
}

// [新增] 保存页面状态到 sessionStorage
const savePageState = () => {
  try {
    const state = {
      page: page.value,
      pageSize: pageSize.value,
      searchText: searchText.value,
      viewMode: viewMode.value,
      timestamp: Date.now()
    }
    sessionStorage.setItem(STATE_KEY, JSON.stringify(state))
  } catch (e) {
    console.error('Failed to save page state', e)
  }
}

// [新增] 从 sessionStorage 恢复页面状态
const loadPageState = (): { page: number, pageSize: number, searchText: string, viewMode: 'grid' | 'list' } | null => {
  try {
    const stateStr = sessionStorage.getItem(STATE_KEY)
    if (stateStr) {
      const state = JSON.parse(stateStr)
      // 如果状态超过 30 分钟，认为过期
      if (Date.now() - state.timestamp > 30 * 60 * 1000) {
        sessionStorage.removeItem(STATE_KEY)
        return null
      }
      return state
    }
  } catch (e) {
    console.error('Failed to load page state', e)
  }
  return null
}

// 初始化缓存
const pageCache = loadCacheFromStorage()

// [新增] 组件挂载时恢复页面状态
const restoreState = () => {
  // [修复] 只在当前路由是 /gallery 时才恢复状态
  if (router.currentRoute.value.path !== '/gallery') {
    console.log('⚠️ 当前不在图库页面，跳过状态恢复')
    return
  }
  
  const savedState = loadPageState()
  if (savedState) {
    page.value = savedState.page
    pageSize.value = savedState.pageSize
    searchText.value = savedState.searchText
    viewMode.value = savedState.viewMode
    console.log('🔄 恢复页面状态:', savedState)
  } else {
    // [修复] 如果没有保存的状态，确保重置为默认值
    page.value = 1
    pageSize.value = 20
    searchText.value = ''
    viewMode.value = 'grid'
  }
}

const fetchGallery = async () => {
  // [新增] 检查缓存
  const cacheKey = page.value
  if (pageCache.has(cacheKey) && !searchText.value.trim()) {
    const cached = pageCache.get(cacheKey)!
    items.value = cached.items
    total.value = cached.total
    loading.value = false // [修复] 使用缓存时也要关闭 loading
    return
  }

  loading.value = true
  try {
    // 构建查询参数
    const params = new URLSearchParams({
      page: page.value.toString(),
      size: pageSize.value.toString()
    })
    if (searchText.value.trim()) {
      params.append('keyword', searchText.value.trim())
    }

    // 获取 Token
    const token = localStorage.getItem('token')
    const res = await fetch(`/api/gallery/list?${params.toString()}`, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    })

    // 处理 401 未授权
    if (res.status === 401) {
      message.error('登录已过期，请重新登录')
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      setTimeout(() => {
        window.location.href = '/login'
      }, 1500)
      return
    }

    const data = await res.json()

    // [调试] 打印第一条数据，检查 release_date 字段
    if (debugMode.value && data.items && data.items.length > 0) {
      console.log('📊 API 返回的第一条数据:', data.items[0])
      console.log('📅 release_date 值:', data.items[0].release_date)
      console.log('📅 release_date 类型:', typeof data.items[0].release_date)
    }

    // 更新数据和总数
    items.value = data.items
    total.value = data.total

    // [优化] 存入缓存并持久化（仅在没有搜索关键词时缓存）
    if (!searchText.value.trim()) {
      pageCache.set(cacheKey, { items: data.items, total: data.total })
      saveCacheToStorage(pageCache) // 同步到 sessionStorage
    }
    
    // [新增] 每次请求后保存页面状态
    savePageState()

  } catch (e) {
    console.error("Failed to fetch gallery", e)
    message.error('加载失败')
  } finally {
    loading.value = false
  }
}

// [新增] 跳转到详情页
const goToDetail = (id: number) => {
  router.push(`/model/${id}`)
}

// [新增] 下载图片
const downloadImage = (item: GalleryItem) => {
  window.open(item.image_url, '_blank')
}

// [新增] 下载说明书
const downloadManual = (item: GalleryItem) => {
  if (item.manual_url) {
    window.open(item.manual_url, '_blank')
  } else {
    message.warning('暂无说明书')
  }
}

// [新增] 编辑模型（仅管理员）
const editModel = (item: GalleryItem) => {
  if (!isAdmin.value) {
    message.error('只有管理员才能编辑')
    return
  }
  router.push(`/model/${item.id}`)
}

// [新增] 获取显示名称（优先级：中文名 > 日文名 > 英文名）
const getDisplayName = (item: GalleryItem): string => {
  if (item.name_cn && item.name_cn.trim()) {
    return item.name_cn
  }
  if (item.name_jp && item.name_jp.trim()) {
    return item.name_jp
  }
  return item.name || `Model ${item.id}`
}

// [优化] 查看缓存状态（调试用）
const showCacheStatus = () => {
  console.log('📦 当前缓存状态:')
  console.log('  - 内存缓存页数:', pageCache.size)
  console.log('  - 缓存的页码:', Array.from(pageCache.keys()))
  
  const storageData = sessionStorage.getItem(CACHE_KEY)
  if (storageData) {
    const parsed = JSON.parse(storageData)
    console.log('  - sessionStorage 缓存页数:', Object.keys(parsed).length)
    console.log('  - sessionStorage 大小:', (storageData.length / 1024).toFixed(2), 'KB')
  } else {
    console.log('  - sessionStorage: 空')
  }
}

// 搜索处理：回车或失去焦点时触发
const handleSearch = () => {
  page.value = 1 // 搜索时重置回第一页
  pageCache.clear() // [优化] 清空内存缓存
  sessionStorage.removeItem(CACHE_KEY) // [优化] 清空持久化缓存
  fetchGallery()
  savePageState() // [新增] 保存搜索状态
}

// 监听分页变化
watch([page, pageSize], () => {
  fetchGallery()
  savePageState() // [新增] 保存分页状态
})

// [优化] 监听路由变化，从详情页返回时保持状态
watch(
  () => router.currentRoute.value.path,
  (newPath, oldPath) => {
    // 如果从详情页返回（/model/:id -> /gallery）
    if (oldPath?.startsWith('/model/') && newPath === '/gallery') {
      console.log('🔄 从详情页返回，保持当前页面状态')
      // [优化] 不清除缓存，直接使用缓存数据
      // 如果需要强制刷新，可以在详情页编辑后清除特定页码的缓存
      fetchGallery()
    }
    // [新增] 从其他页面切换到图库时，确保 loading 状态正确
    else if (newPath === '/gallery') {
      console.log('🔄 切换到图库页面')
      // 如果已经有数据，不需要重新请求
      if (items.value.length === 0) {
        fetchGallery()
      } else {
        loading.value = false // [修复] 确保 loading 关闭
      }
    }
  }
)

// [新增] 列表视图的列定义
const columns = computed(() => [
  {
    title: 'ID',
    key: 'id',
    width: 70,
    align: 'center' as const
  },
  {
    title: '中文名称',
    key: 'name_cn',
    minWidth: 200,
    ellipsis: {
      tooltip: true
    },
    render: (row: GalleryItem) => {
      const displayName = row.name_cn || row.name_jp || row.name || '-'
      return h('span', {
        style: {
          color: '#1890ff',
          cursor: 'pointer',
          textDecoration: 'underline',
          textDecorationStyle: 'dotted'
        },
        onClick: () => goToDetail(row.id),
        onMouseenter: (e: MouseEvent) => {
          (e.target as HTMLElement).style.color = '#40a9ff'
        },
        onMouseleave: (e: MouseEvent) => {
          (e.target as HTMLElement).style.color = '#1890ff'
        }
      }, displayName)
    }
  },
  {
    title: '发售日期',
    key: 'release_date',
    width: 120,
    align: 'center' as const,
    render: (row: GalleryItem) => {
      // 处理空字符串和 null/undefined 的情况
      const date = row.release_date?.trim()
      return date || '-'
    }
  },
  {
    title: '操作',
    key: 'actions',
    width: 180,
    fixed: 'right' as const,
    render: (row: GalleryItem) => {
      return h(NSpace, { size: 'small', wrap: false }, {
        default: () => [
          // 下载图片按钮
          h(NButton, { 
            size: 'tiny',
            type: 'default',
            secondary: true,
            onClick: () => downloadImage(row),
            style: { minWidth: '32px' }
          }, {
            icon: () => h(NIcon, null, { default: () => h(DownloadOutline) }),
            default: () => undefined
          }),
          // 下载PDF按钮
          h(NButton, { 
            size: 'tiny', 
            type: 'info',
            secondary: true,
            disabled: !row.manual_url,
            onClick: () => downloadManual(row),
            style: { minWidth: '32px' }
          }, {
            icon: () => h(NIcon, null, { default: () => h(DownloadOutline) }),
            default: () => undefined
          }),
          // 编辑按钮（仅管理员）
          isAdmin.value ? h(NButton, { 
            size: 'tiny', 
            type: 'primary',
            secondary: true,
            onClick: () => editModel(row),
            style: { minWidth: '32px' }
          }, {
            icon: () => h(NIcon, null, { default: () => h(CreateOutline) }),
            default: () => undefined
          }) : null
        ]
      })
    }
  }
])

// [新增] 监听视图模式变化
watch(viewMode, () => {
  savePageState() // [新增] 保存视图模式
})

onMounted(() => {
  restoreState() // [新增] 恢复页面状态
  fetchGallery()
})
</script>

<template>
  <div class="gallery-container">
    <div class="gallery-header">
      <h2>📦 模型收藏库 <span style="font-size: 0.8em; color: #666">({{ total }})</span></h2>
      <div class="header-actions">
        <!-- [新增] 视图切换按钮 -->
        <n-radio-group v-model:value="viewMode" size="small" style="margin-right: 16px">
          <n-radio-button value="grid">
            <template #icon>
              <n-icon><GridOutline /></n-icon>
            </template>
            网格
          </n-radio-button>
          <n-radio-button value="list">
            <template #icon>
              <n-icon><ListOutline /></n-icon>
            </template>
            列表
          </n-radio-button>
        </n-radio-group>
        
        <div class="search-box">
          <n-input
            v-model:value="searchText"
            placeholder="搜索模型名称 (回车确认)..."
            round
            @keydown.enter="handleSearch"
            @blur="handleSearch"
          >
            <template #prefix>
              <n-icon :component="SearchOutline" />
            </template>
          </n-input>
        </div>
      </div>
    </div>

    <div style="margin-bottom: 16px; font-size: 12px; color: #666; cursor: pointer" @click="debugMode = !debugMode">
      [ {{ debugMode ? '关闭调试' : '开启调试模式' }} ]
      <span v-if="debugMode" style="margin-left: 16px; cursor: pointer; color: #1890ff" @click.stop="showCacheStatus">
        [ 查看缓存状态 ]
      </span>
    </div>

    <n-spin :show="loading">
      <div v-if="items.length === 0 && !loading" class="empty-state">
        <n-empty description="暂无模型数据">
          <template #extra>
             <n-button size="small" type="primary" @click="$router.push('/upload')">
                去上传图片
              </n-button>
          </template>
        </n-empty>
      </div>

      <div v-else>
        <!-- 网格视图 -->
        <div v-if="viewMode === 'grid'">
          <n-grid :x-gap="16" :y-gap="16" cols="2 s:3 m:4 l:5" responsive="screen">
            <n-grid-item v-for="(item) in items" :key="item.id">
              <n-card content-style="padding: 0;" class="model-card" hoverable>
                <div class="image-wrapper">
                  <n-image
                    :src="item.image_url"
                    object-fit="contain"
                    class="model-image"
                    :lazy="false"
                    :preview-disabled="false"
                  >
                    <template #placeholder>
                      <div class="placeholder loading"><n-spin size="small" /></div>
                    </template>
                    <template #error>
                       <div class="placeholder error">
                         <n-icon size="30" color="#ff4d4f"><WarningOutline /></n-icon>
                         <span style="font-size: 12px; color: #ff4d4f; margin-top: 4px">加载失败</span>
                         <div v-if="debugMode" style="font-size: 10px; color: #666; word-break: break-all; padding: 4px;">
                           {{ item.image_url }}
                         </div>
                       </div>
                    </template>
                  </n-image>

                  <div class="overlay">
                    <n-button color="#1890ff" secondary round @click.stop="goToDetail(item.id)">
                      <template #icon><n-icon><SearchOutline /></n-icon></template>
                      查看详情
                    </n-button>
                  </div>
                </div>

                <div class="card-footer" @click="goToDetail(item.id)" style="cursor: pointer;">
                  <div class="model-name" :title="getDisplayName(item)" @click="goToDetail(item.id)" style="cursor: pointer; color: #1890ff;">
                    {{ getDisplayName(item) }}
                  </div>
                  <n-space justify="space-between" align="center" style="margin-top: 8px">
                     <n-tag size="small" :type="item.manual_url ? 'success' : 'default'" bordered :round="true">
                       {{ item.manual_url ? 'PDF Ready' : '无说明书' }}
                     </n-tag>
                     <span style="font-size: 10px; color: #999">ID: {{ item.id }}</span>
                  </n-space>
                </div>
              </n-card>
            </n-grid-item>
          </n-grid>
        </div>

        <!-- [新增] 列表视图 -->
        <div v-else>
          <n-data-table
            :columns="columns"
            :data="items"
            :bordered="false"
            :single-line="false"
            striped
          />
        </div>

        <!-- 分页组件 -->
        <div class="pagination-wrapper">
          <n-pagination
            v-model:page="page"
            v-model:page-size="pageSize"
            :item-count="total"
            :page-sizes="[10, 20, 50, 100]"
            show-size-picker
            show-quick-jumper
          />
        </div>
      </div>
    </n-spin>
  </div>
</template>

<style scoped>
.gallery-container {
  max-width: 1400px;
  margin: 0 auto;
  min-height: 80vh;
  display: flex;
  flex-direction: column;
}
.gallery-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}
.header-actions {
  display: flex;
  align-items: center;
  gap: 16px;
}
.search-box {
  width: 300px;
}
.empty-state {
  padding: 60px 0;
  display: flex;
  justify-content: center;
}

.model-card {
  border-radius: 8px;
  overflow: hidden;
  transition: transform 0.2s;
  background: #fff;
}
.model-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 4px 12px rgba(0,0,0,0.1);
}

.image-wrapper {
  position: relative;
  width: 100%;
  padding-top: 100%;
  background: #f5f5f5;
  overflow: hidden;
}

.model-image {
  position: absolute !important;
  top: 0;
  left: 0;
  width: 100% !important;
  height: 100% !important;
  display: flex;
  align-items: center;
  justify-content: center;
}
.model-image :deep(img) {
  width: 100% !important;
  height: 100% !important;
  object-fit: contain;
}

.placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: #f9f9f9;
}
.placeholder.error {
  background: #fff0f0;
}

.overlay {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0;
  transition: opacity 0.3s;
  z-index: 2;
}
.model-card:hover .overlay {
  opacity: 1;
}

.card-footer {
  padding: 12px;
}
.model-name {
  font-weight: 600;
  font-size: 14px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  color: #333;
}

.pagination-wrapper {
  margin-top: 24px;
  padding: 16px 0;
  display: flex;
  justify-content: center;
}

/* [新增] 列表视图优化样式 */
:deep(.n-data-table) {
  border-radius: 8px;
  overflow: hidden;
}

:deep(.n-data-table-th) {
  font-weight: 600;
  background-color: #fafafa;
}

:deep(.n-data-table-td) {
  padding: 12px 16px;
}

/* 操作列按钮悬停效果 */
:deep(.n-button--tiny-type) {
  transition: all 0.2s ease;
}

:deep(.n-button--tiny-type:hover) {
  transform: scale(1.05);
}

/* [新增] 列表名称链接样式 */
.list-name-link {
  color: #1890ff;
  cursor: pointer;
  text-decoration: underline;
  text-decoration-style: dotted;
  transition: color 0.2s ease;
}

.list-name-link:hover {
  color: #40a9ff;
}
</style>