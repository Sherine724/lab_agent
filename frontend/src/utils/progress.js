//顶部路由进度条：手写零依赖（比nprogress轻得多），由router的导航钩子驱动。
//原理：一个固定在顶部的div，开始时用慢速缓动爬升宽度模拟"加载进度"，
//导航结束时冲到100%并淡出。懒加载路由chunk下载期间用户就有视觉反馈了

let bar = null
let timer = null

const ensureBar = () => {
  if (!bar) {
    bar = document.createElement('div')
    bar.className = 'route-progress'
    document.body.appendChild(bar)
  }
  return bar
}

export function startProgress() {
  const el = ensureBar()
  clearTimeout(timer)
  //强制回流，保证连续两次导航时宽度过渡能重新从0开始
  el.classList.remove('active', 'done')
  void el.offsetWidth
  el.classList.add('active')
}

export function stopProgress() {
  const el = ensureBar()
  el.classList.add('done')
  //淡出动画结束后清掉状态类，为下一次导航做准备
  timer = setTimeout(() => {
    el.classList.remove('active', 'done')
  }, 500)
}
