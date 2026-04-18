// --- START: Edge a11y bug workaround ---
// 详情: Edge 浏览器在页面不可见时，调用 history.replaceState 且 state 不为 null 会导致窗口被激活。
// 这是 Edge 的一个 bug，此补丁用于绕过该问题。
const originalReplaceState = window.history.replaceState;
window.history.replaceState = function(state: any, title: string, url?: string | null): void {
  if (document.visibilityState === 'hidden' && state !== null) {
    console.log('🚨 [Edge Workaround] Intercepted replaceState on hidden page. Forcing state to null to prevent window pop-up.');
    // 在页面隐藏时，强制将 state 设置为 null 来绕过 Edge 的 bug
    return originalReplaceState.call(this, null, title, url);
  }
  // 在其他情况下，正常调用
  return originalReplaceState.call(this, state, title, url);
};
// --- END: Edge a11y bug workaround ---

import { createApp } from 'vue'
import App from './App.vue'
import router from './router' // 必须导入 router

const app = createApp(App)

// 必须 use(router) 才能让 router-view 生效
app.use(router)

app.mount('#app')