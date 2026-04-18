<script setup lang="ts">
import { h, ref, onMounted, computed, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { NLayout, NLayoutSider, NLayoutHeader, NLayoutContent, NMenu, NIcon, NDropdown, NAvatar, NSpace, NText, useMessage } from 'naive-ui'
// [新增] 引入 NewspaperOutline 图标
import { HomeOutline, BugOutline, SettingsOutline, LogOutOutline, PersonCircleOutline, CloudUploadOutline, BuildOutline, CodeSlashOutline, ImagesOutline, NewspaperOutline, ChevronBackOutline, ChevronForwardOutline, ServerOutline } from '@vicons/ionicons5'

// --- 用户信息 ---
const router = useRouter()
const route = useRoute() // [新增] 获取当前路由
const message = useMessage()
const username = ref('Admin')
const userRole = ref('guest') // 默认为游客

// --- 菜单配置 ---
const defaultExpandedKeys = ref<string[]>(['tools'])
const activeKey = ref<string | null>('dashboard')
const isCollapsed = ref(false) // [新增] 跟踪侧边栏折叠状态

function renderIcon(icon: any) {
  return () => h(NIcon, null, { default: () => h(icon) })
}

const allMenuOptions = [
  {
    label: '仪表盘',
    key: 'dashboard',
    icon: renderIcon(HomeOutline),
    roles: ['user', 'admin', 'superuser']
  },
  {
    label: '60s读懂世界',
    key: 'news60s',
    icon: renderIcon(NewspaperOutline),
    roles: ['user', 'admin', 'superuser']
  },
  {
    label: '模型图库',
    key: 'gallery',
    icon: renderIcon(ImagesOutline),
    roles: ['admin', 'superuser'] // 仅限管理员和超级管理员
  },
  {
    label: 'Bandai 爬虫',
    key: 'crawler',
    icon: renderIcon(BugOutline),
    roles: ['admin', 'superuser'] // 仅限管理员和超级管理员
  },
  {
    label: '文件上传',
    key: 'upload',
    icon: renderIcon(CloudUploadOutline),
    roles: ['admin', 'superuser'] // 仅限管理员和超级管理员
  },
  {
    label: '常用工具',
    key: 'tools',
    icon: renderIcon(BuildOutline),
    roles: ['user', 'admin', 'superuser'],
    children: [
      {
        label: 'JSON 格式化',
        key: 'tools-json',
        icon: renderIcon(CodeSlashOutline)
      },
      {
        label: 'SQL 格式化',
        key: 'tools-sql',
        icon: renderIcon(ServerOutline)
      }
    ]
  },
  {
    label: '系统设置',
    key: 'settings',
    icon: renderIcon(SettingsOutline),
    disabled: true,
    roles: ['superuser'] // 仅限超级管理员
  }
]

// [新增] 监听侧边栏折叠状态，折叠时自动收起所有子菜单
watch(isCollapsed, (newVal) => {
  if (newVal) {
    // 折叠时清空展开的菜单
    defaultExpandedKeys.value = []
  } else {
    // 展开时恢复默认展开的菜单
    defaultExpandedKeys.value = ['tools']
  }
})

// [新增] 根据用户角色动态过滤菜单
const menuOptions = computed(() => {
  return allMenuOptions.filter(option => {
    // 如果菜单项没有定义 roles，则默认所有人都可见
    if (!option.roles) return true
    // 否则检查当前用户角色是否在允许列表中
    return option.roles.includes(userRole.value)
  })
})

// --- 菜单跳转逻辑 ---
const handleUpdateValue = (key: string) => {
  activeKey.value = key
  router.push({ name: key })
}

// --- 用户头像下拉 ---
const userOptions = [
  { label: '退出登录', key: 'logout', icon: renderIcon(LogOutOutline) }
]

const handleUserSelect = (key: string) => {
  if (key === 'logout') {
    localStorage.removeItem('token')
    localStorage.removeItem('user')
    message.success('已退出登录')
    router.push('/login')
  }
}

onMounted(() => {
  const userStr = localStorage.getItem('user')
  if (userStr) {
    try {
      const user = JSON.parse(userStr)
      username.value = user.username || user.full_name || 'User'
      userRole.value = user.role || 'user' // 获取角色
    } catch (e) {
      console.error('Failed to parse user info', e)
    }
  }
  
  // [新增] 根据当前路由设置 activeKey
  updateActiveKey()
})

// [新增] 监听路由变化，同步 activeKey
watch(
  () => route.name,
  () => {
    updateActiveKey()
  }
)

// [新增] 更新 activeKey 的函数
const updateActiveKey = () => {
  const currentName = route.name as string
  if (currentName) {
    activeKey.value = currentName
  }
}
</script>

<template>
  <n-layout has-sider position="absolute">
    <n-layout-sider
      bordered
      collapse-mode="width"
      :collapsed-width="64"
      :width="240"
      :native-scrollbar="false"
      :collapsed="isCollapsed"
      @update:collapsed="isCollapsed = $event"
      style="height: 100vh; position: relative;"
    >
      <div class="logo">
        <n-icon size="30" color="#18a058"><BugOutline /></n-icon>
        <span class="title">MyToolbox</span>
      </div>
      <n-menu
        :collapsed-width="64"
        :collapsed-icon-size="22"
        :default-expanded-keys="defaultExpandedKeys"
        :options="menuOptions"
        :value="activeKey"
        @update:value="handleUpdateValue"
      />
      
      <!-- [新增] 折叠/展开按钮 -->
      <div 
        class="collapse-trigger" 
        @click="isCollapsed = !isCollapsed"
      >
        <n-icon size="18">
          <component :is="isCollapsed ? ChevronForwardOutline : ChevronBackOutline" />
        </n-icon>
      </div>
    </n-layout-sider>

    <n-layout>
      <n-layout-header bordered style="height: 64px; padding: 0 24px; display: flex; align-items: center; justify-content: space-between;">
        <div class="header-left">
           <n-text depth="3">个人全栈工具集 v1.2</n-text>
        </div>
        <div class="header-right">
          <n-space align="center">
            <n-dropdown :options="userOptions" @select="handleUserSelect">
              <n-space align="center" style="cursor: pointer">
                <n-avatar round size="small">
                  <n-icon><PersonCircleOutline /></n-icon>
                </n-avatar>
                <span>{{ username }}</span>
              </n-space>
            </n-dropdown>
          </n-space>
        </div>
      </n-layout-header>

      <n-layout-content content-style="padding: 24px; background-color: #f5f7f9; min-height: calc(100vh - 64px);">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </n-layout-content>
    </n-layout>
  </n-layout>
</template>

<style scoped>
.logo {
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  border-bottom: 1px solid #efeff5;
  font-weight: bold;
  font-size: 18px;
  color: #333;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

/* [新增] 折叠触发按钮样式 */
.collapse-trigger {
  position: absolute;
  top: 50%;
  right: -12px;
  transform: translateY(-50%);
  width: 24px;
  height: 48px;
  background: #fff;
  border: 1px solid #e0e0e6;
  border-radius: 0 8px 8px 0;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  z-index: 10;
  box-shadow: 2px 0 8px rgba(0, 0, 0, 0.08);
  color: #999;
}

.collapse-trigger:hover {
  background: #f5f7f9;
  color: #18a058;
  right: -14px;
  box-shadow: 2px 0 12px rgba(24, 160, 88, 0.15);
}
</style>