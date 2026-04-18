import { createRouter, createWebHistory, RouteRecordRaw } from 'vue-router'
import MainLayout from '@/layout/MainLayout.vue'

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/Login.vue'),
    meta: { title: '登录' }
  },
  {
    path: '/register',
    name: 'register',
    component: () => import('@/views/Register.vue'),
    meta: { title: '注册' }
  },
  {
    path: '/',
    component: MainLayout,
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'dashboard',
        component: () => import('@/views/Dashboard.vue'),
        meta: { title: '仪表盘' }
      },
      // [新增] 60s 新闻路由
      {
        path: 'news60s',
        name: 'news60s',
        component: () => import('@/views/News60s.vue'),
        meta: { title: '60s读懂世界' }
      },
      {
        path: 'gallery',
        name: 'gallery',
        component: () => import('@/views/Gallery.vue'),
        meta: { title: '模型图库' }
      },
      {
        path: 'model/:id',
        name: 'model-detail',
        component: () => import('@/views/ModelDetail.vue'),
        meta: { title: '模型详情' }
      },
      {
        path: 'crawler',
        name: 'crawler',
        component: () => import('@/views/Crawler.vue'),
        meta: { title: 'Bandai 爬虫' }
      },
      {
        path: 'upload',
        name: 'upload',
        component: () => import('@/views/UploadManager.vue'),
        meta: { title: '文件上传' }
      },
      {
        path: 'tools',
        name: 'tools',
        redirect: '/tools/json',
        children: [
          {
            path: 'json',
            name: 'tools-json',
            component: () => import('@/views/tools/JsonFormatter.vue'),
            meta: { title: 'JSON 格式化' }
          },
          {
            path: 'sql',
            name: 'tools-sql',
            component: () => import('@/views/tools/SqlFormatter.vue'),
            meta: { title: 'SQL 格式化' }
          }
        ]
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 路由守卫
router.beforeEach((to, _from, next) => {
  const token = localStorage.getItem('token')
  
  // 允许访问登录页和注册页
  if (to.name !== 'login' && to.name !== 'register' && !token) {
    // 如果没有 Token 且不是去登录/注册页，强制跳转登录
    next({ name: 'login' })
  } else if ((to.name === 'login' || to.name === 'register') && token) {
    // 如果已有 Token 且要去登录/注册页，直接去首页
    next({ name: 'dashboard' })
  } else {
    next()
  }
})

export default router