<template>
  <teleport to="body">
    <transition name="palette-fade">
      <div v-if="visible" class="palette-mask" @click.self="close">
        <div class="palette-panel">
          <el-input
            ref="inputRef"
            v-model="keyword"
            size="large"
            placeholder="搜索页面，回车跳转"
            :prefix-icon="Search"
            @keydown.down.prevent="move(1)"
            @keydown.up.prevent="move(-1)"
            @keydown.enter.prevent="select"
            @keydown.esc="close"
          />
          <div class="palette-list">
            <div
              v-for="(item, i) in filtered"
              :key="item.path"
              class="palette-item"
              :class="{ active: i === activeIndex }"
              @mouseenter="activeIndex = i"
              @click="selectItem(item)"
            >
              <el-icon :size="16"><component :is="item.icon" /></el-icon>
              <span>{{ item.title }}</span>
              <span class="palette-path">{{ item.path }}</span>
            </div>
            <div v-if="filtered.length === 0" class="palette-empty">没有匹配的页面</div>
          </div>
          <div class="palette-footer">↑↓ 选择 · Enter 跳转 · Esc 关闭</div>
        </div>
      </div>
    </transition>
  </teleport>
</template>

<script setup>
/*Ctrl+K命令面板：全局快捷键唤起，模糊搜索页面标题/路径后回车直达。
items由Layout传入（侧边栏菜单同一份数据源），组件自己监听全局键盘事件。
零依赖手写，约等于一个极简版的IDE命令面板*/
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Search } from '@element-plus/icons-vue'

const props = defineProps({
  visible: Boolean,
  items: { type: Array, default: () => [] }
})
const emit = defineEmits(['update:visible'])

const router = useRouter()
const keyword = ref('')
const activeIndex = ref(0)
const inputRef = ref()

const filtered = computed(() => {
  const k = keyword.value.trim().toLowerCase()
  if (!k) return props.items
  return props.items.filter(
    (i) => i.title.toLowerCase().includes(k) || i.path.toLowerCase().includes(k)
  )
})

//每次打开时重置搜索词并把焦点送进输入框
watch(
  () => props.visible,
  (v) => {
    if (v) {
      keyword.value = ''
      activeIndex.value = 0
      nextTick(() => inputRef.value?.focus())
    }
  }
)
//搜索结果变化时高亮回到第一条，防止activeIndex越界
watch(filtered, () => {
  activeIndex.value = 0
})

const close = () => emit('update:visible', false)

const move = (d) => {
  const len = filtered.value.length
  if (!len) return
  activeIndex.value = (activeIndex.value + d + len) % len
}

const selectItem = (item) => {
  close()
  router.push(item.path)
}

const select = () => {
  const item = filtered.value[activeIndex.value]
  if (item) selectItem(item)
}

const onKeydown = (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault()
    emit('update:visible', true)
  }
}
onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>

<style scoped>
.palette-mask {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.45);
  backdrop-filter: blur(4px);
  z-index: 3000;
}
.palette-panel {
  width: 520px;
  max-width: calc(100vw - 32px);
  margin: 12vh auto 0;
  background: var(--el-bg-color-overlay);
  border-radius: 12px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  overflow: hidden;
}
.palette-list {
  max-height: 320px;
  overflow-y: auto;
  padding: 8px;
}
.palette-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 8px;
  cursor: pointer;
  color: var(--el-text-color-primary);
  font-size: 14px;
}
.palette-item.active {
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
}
.palette-path {
  margin-left: auto;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.palette-empty {
  padding: 24px;
  text-align: center;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
.palette-footer {
  padding: 8px 14px;
  border-top: 1px solid var(--el-border-color-lighter);
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
/*面板整体淡入+轻微上浮*/
.palette-fade-enter-active,
.palette-fade-leave-active {
  transition: opacity 0.2s ease;
}
.palette-fade-enter-active .palette-panel,
.palette-fade-leave-active .palette-panel {
  transition: transform 0.2s ease;
}
.palette-fade-enter-from,
.palette-fade-leave-to {
  opacity: 0;
}
.palette-fade-enter-from .palette-panel,
.palette-fade-leave-to .palette-panel {
  transform: translateY(-12px);
}
</style>
