import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
//Element Plus暗色CSS变量：由utils/theme.js切换<html class="dark">激活
import 'element-plus/theme-chalk/dark/css-vars.css'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import '@/assets/css/global.css'
//导入即生效：启动时立刻把localStorage里保存的主题应用到<html>，避免刷新后闪白
import '@/utils/theme'

const app = createApp(App)

/*滚动进场指令：元素先带.reveal-init（透明+下移），
  IntersectionObserver观察到进入视口时加.reveal-in触发过渡。
  v-reveal="index"的参数是错峰序号（每项延迟60ms，封顶8项防止长列表久等）*/
app.directive('reveal', {
  mounted(el, binding) {
    el.classList.add('reveal-init')
    if (binding.value) el.style.transitionDelay = `${Math.min(binding.value, 8) * 60}ms`
    const io = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting) {
          el.classList.add('reveal-in')
          io.disconnect()
        }
      },
      { threshold: 0.05 }
    )
    io.observe(el)
  }
})

app.use(router)
app.use(ElementPlus, {
  locale: zhCn
})
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}

app.mount('#app')
