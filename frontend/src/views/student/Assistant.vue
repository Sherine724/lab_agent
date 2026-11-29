<template>
  <div class="assistant-page">
    <el-card shadow="never" class="assistant-card">
      <template #header>
        <div class="assistant-header">
          <div class="assistant-title">
            <el-icon :size="20" color="var(--el-color-primary)"><ChatDotRound /></el-icon>
            <span>智能助手</span>
          </div>
          <el-button
            size="small"
            :disabled="messages.length === 0 || generating"
            @click="handleClear"
          >
            清空对话
          </el-button>
        </div>
      </template>

      <div ref="chatBodyRef" class="chat-body">
        <div v-if="messages.length === 0" class="chat-empty">
          <p>有问题尽管问我，比如：</p>
          <div v-for="q in suggestions" :key="q" class="chat-suggest" @click="handleSuggest(q)">
            {{ q }}
          </div>
        </div>
        <div
          v-for="(msg, i) in messages"
          :key="i"
          class="chat-msg"
          :class="msg.role === 'user' ? 'chat-msg-user' : 'chat-msg-ai'"
        >
          <div class="chat-bubble">
            <div v-if="msg.role === 'assistant' && msg.toolSteps?.length" class="chat-tools">
              <div v-for="(s, si) in msg.toolSteps" :key="si" class="chat-tool-step">
                <el-icon v-if="s.done" class="is-done"><CircleCheck /></el-icon>
                <el-icon v-else class="is-loading"><Loading /></el-icon>
                <span>{{ s.label }}</span>
              </div>
            </div>
            <div v-if="msg.role === 'assistant' && msg.sources?.length" class="chat-sources">
              <span>参考来源：</span>
              <el-tag
                v-for="(s, si) in msg.sources"
                :key="si"
                size="small"
                type="info"
                effect="plain"
              >
                {{ s.source }}（相关度 {{ s.score.toFixed(2) }}）
              </el-tag>
            </div>
            <div style="white-space: pre-wrap">{{ msg.content }}</div>
            <div
              v-if="msg.role === 'assistant' && msg.loading && !msg.toolSteps?.length"
              class="chat-loading"
            >
              思考中...
            </div>
            <div v-if="msg.error" class="chat-error">{{ msg.error }}</div>
          </div>
        </div>
      </div>

      <div class="chat-footer">
        <el-input
          v-model="inputText"
          type="textarea"
          :rows="3"
          maxlength="500"
          show-word-limit
          resize="none"
          placeholder="输入你的问题，Enter 发送，Shift+Enter 换行"
          @keydown.enter.exact.prevent="handleSend"
        />
        <div class="chat-actions">
          <el-button v-if="generating" type="danger" plain @click="handleStop">停止生成</el-button>
          <el-button type="primary" :disabled="generating || !inputText.trim()" @click="handleSend">
            发送
          </el-button>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ChatDotRound, CircleCheck, Loading } from '@element-plus/icons-vue'
import { ref, nextTick, onBeforeUnmount } from 'vue'
import { chatStream } from '@/api/assistant'

//空状态时展示的示例问题，点击直接发送
const suggestions = [
  '怎么取消已经提交的预约？',
  '物理实验室里有哪些设备？',
  '同一时段最多能约几个预约？'
]

const messages = ref([])
const inputText = ref('')
const generating = ref(false)
const chatBodyRef = ref()
let controller = null

const scrollToBottom = () => {
  nextTick(() => {
    const el = chatBodyRef.value
    if (el) el.scrollTop = el.scrollHeight
  })
}

const handleSuggest = (q) => {
  inputText.value = q
  handleSend()
}

const handleSend = () => {
  const text = inputText.value.trim()
  if (!text || generating.value) return
  inputText.value = ''
  messages.value.push({ role: 'user', content: text })
  const aiMsg = {
    role: 'assistant',
    content: '',
    sources: [],
    toolSteps: [],
    loading: true,
    error: ''
  }
  messages.value.push(aiMsg)
  generating.value = true
  scrollToBottom()

  //只带最近10条历史（不含本条），控制上下文长度
  const history = messages.value
    .slice(0, -1)
    .slice(-10)
    .filter((m) => m.content)
    .map((m) => ({ role: m.role, content: m.content }))

  controller = chatStream(text, history, {
    onSources: (sources) => {
      aiMsg.sources = sources
    },
    onTool: (label) => {
      //后端只在"决定调用某工具"时推事件，没有单个工具的结束事件：
      //新步骤到达即把上一步标记完成，最后一步靠首个token/done/error收尾
      aiMsg.toolSteps.forEach((s) => (s.done = true))
      aiMsg.toolSteps.push({ label, done: false })
      scrollToBottom()
    },
    onToken: (token) => {
      //首个token到达说明工具阶段结束，全部步骤打勾，转入正文流式
      if (aiMsg.loading) aiMsg.toolSteps.forEach((s) => (s.done = true))
      aiMsg.loading = false
      aiMsg.content += token
      scrollToBottom()
    },
    onError: (err) => {
      aiMsg.toolSteps.forEach((s) => (s.done = true))
      aiMsg.loading = false
      aiMsg.error = err
    },
    onDone: () => {
      aiMsg.toolSteps.forEach((s) => (s.done = true))
      aiMsg.loading = false
      generating.value = false
      controller = null
    }
  })
}

const handleStop = () => {
  controller?.abort()
}

const handleClear = () => {
  if (generating.value) return
  messages.value = []
}

//生成中切走路由时中断请求，避免页面卸载后fetch还在后台继续跑
onBeforeUnmount(() => {
  controller?.abort()
})
</script>

<style scoped>
/*页面撑满el-main的可用高度：视口 - 顶栏60px - el-main上下padding各20px*/
.assistant-page {
  height: calc(100vh - 100px);
  display: flex;
}
.assistant-card {
  flex: 1;
  display: flex;
  flex-direction: column;
}
/*卡片body默认不是flex容器，改成纵向flex才能让消息区滚动、输入区固定在底部*/
:deep(.el-card__body) {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.assistant-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.assistant-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 16px;
  font-weight: bold;
}
.chat-body {
  flex: 1;
  overflow-y: auto;
  padding: 4px 8px 12px;
}
.chat-empty {
  color: #999;
  font-size: 14px;
  text-align: center;
  margin-top: 48px;
}
.chat-suggest {
  display: inline-block;
  margin: 6px;
  padding: 6px 14px;
  border: 1px solid var(--el-border-color);
  border-radius: 16px;
  cursor: pointer;
  color: var(--el-color-primary);
  background-color: var(--el-color-primary-light-9);
}
.chat-suggest:hover {
  border-color: var(--el-color-primary);
}
.chat-msg {
  margin-bottom: 14px;
  display: flex;
}
.chat-msg-user {
  justify-content: flex-end;
}
.chat-msg-ai {
  justify-content: flex-start;
}
.chat-bubble {
  max-width: 75%;
  padding: 10px 14px;
  border-radius: 8px;
  font-size: 14px;
  line-height: 1.7;
  background-color: var(--el-fill-color-light);
}
.chat-msg-user .chat-bubble {
  background-color: var(--el-color-primary-light-9);
}
.chat-sources {
  font-size: 12px;
  color: #999;
  margin-bottom: 8px;
  padding-bottom: 8px;
  border-bottom: 1px dashed var(--el-border-color);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px;
}
.chat-tools {
  margin-bottom: 6px;
}
.chat-tool-step {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #999;
  line-height: 1.8;
}
/*进行中的步骤用Element Plus内置的is-loading旋转动画*/
.chat-tool-step .is-loading {
  color: var(--el-color-primary);
}
.chat-tool-step .is-done {
  color: var(--el-color-success);
}
.chat-loading {
  color: #999;
  font-size: 12px;
}
.chat-error {
  color: var(--el-color-danger);
  font-size: 12px;
  margin-top: 4px;
}
.chat-footer {
  border-top: 1px solid var(--el-border-color-lighter);
  padding-top: 12px;
}
.chat-actions {
  margin-top: 8px;
  text-align: right;
}
</style>
