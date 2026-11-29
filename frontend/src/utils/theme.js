import { ref } from 'vue'

//模块级单例：isDark状态在所有组件间共享（和utils/user.js同一套路）
const isDark = ref(localStorage.getItem('app_theme') === 'dark')

//切换<html>的dark类：Element Plus的暗色变量体系靠这个类激活，
//global.css里html.dark的自定义变量覆盖也挂在这上面
const apply = () => {
  document.documentElement.classList.toggle('dark', isDark.value)
}

//本模块被import时立即应用已保存的主题，避免刷新后先白屏再变暗的闪烁
apply()

export function useTheme() {
  const toggleDark = () => {
    isDark.value = !isDark.value
    localStorage.setItem('app_theme', isDark.value ? 'dark' : 'light')
    apply()
  }
  return { isDark, toggleDark }
}
