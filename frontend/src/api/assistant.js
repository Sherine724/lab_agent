import { getToken } from '@/utils/auth'

/*对话助手：SSE流式请求。axios不支持读取流式响应体，所以这里用原生fetch
handlers: { onSources, onTool, onToken, onError, onDone }
返回AbortController，可用于中断生成*/
export function chatStream(message, history, handlers) {
  const controller = new AbortController()
  let finished = false

  const finish = () => {
    if (!finished) {
      finished = true
      handlers.onDone?.()
    }
  }

  fetch(`${import.meta.env.VITE_API_BASE_URL}/api/assistant/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${getToken()}`
    },
    body: JSON.stringify({ message, history }),
    signal: controller.signal
  })
    .then(async (res) => {
      if (!res.ok) {
        handlers.onError?.(`请求失败（HTTP ${res.status}）`)
        finish()
        return
      }
      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        //SSE消息之间用空行分隔，最后一段可能不完整，留在buffer里等下一包
        const parts = buffer.split('\n\n')
        buffer = parts.pop()
        for (const part of parts) {
          const line = part.trim()
          if (!line.startsWith('data: ')) continue
          let payload
          try {
            payload = JSON.parse(line.slice(6))
          } catch (e) {
            continue
          }
          if (payload.sources) handlers.onSources?.(payload.sources)
          if (payload.tool) handlers.onTool?.(payload.tool)
          if (payload.content) handlers.onToken?.(payload.content)
          if (payload.error) handlers.onError?.(payload.error)
          if (payload.done) finish()
        }
      }
      finish()
    })
    .catch((err) => {
      if (err.name !== 'AbortError') {
        handlers.onError?.(err.message || '网络异常')
      }
      finish()
    })

  return controller
}
