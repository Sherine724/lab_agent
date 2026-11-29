<template>
  <div>
    <div class="chat-float-btn" title="智能助手" @click="drawerVisible = true">
      <el-icon :size="24"><ChatDotRound /></el-icon>
    </div>

    <el-drawer v-model="drawerVisible" title="智能助手" size="420px" :with-header="true">
      <div class="chat-body" ref="chatBodyRef">
        <div v-if="messages.length === 0" class="chat-empty">
          有问题尽管问我，比如：<br />· 怎么取消已经提交的预约？<br />· 物理实验室里有哪些设备？<br />· 同一时段最多能约几个预约？
        </div>
        <div
          v-for="(msg, i) in messages"
          :key="i"
          class="chat-msg"
          :class="msg.role === 'user' ? 'chat-msg-user' : 'chat-msg-ai'"
        >
          <div class="chat-bubble">
            <div v-if="msg.role === 'assistant' && msg.sources?.length" class="chat-sources">
              参考来源：{{ msg.sources.map((s) => s.source).join('、') }}
            </div>
            <div style="white-space: pre-wrap">{{ msg.content }}</div>
            <div v-if="msg.role === 'assistant' && msg.loading" class="chat-loading">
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
          :rows="2"
          maxlength="500"
          placeholder="输入你的问题，Enter 发送"
          @keydown.enter.exact.prevent="handleSend"
        />
        <div style="margin-top: 8px; text-align: right">
          <el-button v-if="generating" type="danger" plain size="small" @click="handleStop"
            >停止生成</el-button
          >
          <el-button
            type="primary"
            size="small"
            :disabled="generating || !inputText.trim()"
            @click="handleSend"
            >发送</el-button
          >
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { ChatDotRound } from '@element-plus/icons-vue'
import { ref, nextTick } from 'vue'
import { chatStream } from '@/api/assistant'

const drawerVisible = ref(false)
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

const handleSend = () => {
  const text = inputText.value.trim()
  if (!text || generating.value) return
  inputText.value = ''
  messages.value.push({ role: 'user', content: text })
  const aiMsg = { role: 'assistant', content: '', sources: [], loading: true, error: '' }
  messages.value.push(aiMsg)
  generating.value = true
  scrollToBottom()

  //只带最近10条历史，控制上下文长度
  const history = messages.value
    .slice(0, -1)
    .slice(-10)
    .filter((m) => m.content)
    .map((m) => ({ role: m.role, content: m.content }))

  controller = chatStream(text, history, {
    onSources: (sources) => {
      aiMsg.sources = sources
    },
    onToken: (token) => {
      aiMsg.loading = false
      aiMsg.content += token
      scrollToBottom()
    },
    onError: (err) => {
      aiMsg.loading = false
      aiMsg.error = err
    },
    onDone: () => {
      aiMsg.loading = false
      generating.value = false
      controller = null
    }
  })
}

const handleStop = () => {
  controller?.abort()
}
</script>

<style scoped>
/*抽屉body默认不是flex容器，改成纵向flex才能让消息区滚动、输入区固定在底部*/
:deep(.el-drawer__body) {
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.chat-float-btn {
  position: fixed;
  right: 28px;
  bottom: 48px;
  width: 52px;
  height: 52px;
  border-radius: 50%;
  background-color: var(--el-color-primary);
  color: #fff;
  display: flex;
  justify-content: center;
  align-items: center;
  cursor: pointer;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
  z-index: 100;
}
.chat-body {
  flex: 1;
  overflow-y: auto;
  padding-bottom: 12px;
}
.chat-empty {
  color: #999;
  font-size: 13px;
  line-height: 2;
  text-align: center;
  margin-top: 40px;
}
.chat-msg {
  margin-bottom: 12px;
  display: flex;
}
.chat-msg-user {
  justify-content: flex-end;
}
.chat-msg-ai {
  justify-content: flex-start;
}
.chat-bubble {
  max-width: 85%;
  padding: 8px 12px;
  border-radius: 8px;
  font-size: 14px;
  line-height: 1.6;
  background-color: var(--el-fill-color-light);
}
.chat-msg-user .chat-bubble {
  background-color: var(--el-color-primary-light-9);
}
.chat-sources {
  font-size: 12px;
  color: #999;
  margin-bottom: 6px;
  padding-bottom: 6px;
  border-bottom: 1px dashed var(--el-border-color);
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
</style>
