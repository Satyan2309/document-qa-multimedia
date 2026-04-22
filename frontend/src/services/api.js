import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

api.interceptors.request.use(cfg => {
  const token = localStorage.getItem('token')
  if (token) cfg.headers.Authorization = `Bearer ${token}`
  return cfg
})

api.interceptors.response.use(
  r => r,
  err => {
    if (err.response?.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      window.location.href = '/login'
    }
    return Promise.reject(err)
  }
)

// Auth
export const register = d => api.post('/auth/register', d)
export const login    = d => api.post('/auth/login', d)

// Documents
export const uploadDocument  = f  => { const fd = new FormData(); fd.append('file', f); return api.post('/documents/upload', fd) }
export const listDocuments   = () => api.get('/documents/')
export const deleteDocument  = id => api.delete(`/documents/${id}`)

// Chat
export const chatQuery = body => api.post('/chat/', body)

export const streamChat = async (body, onToken, onDone) => {
  const token = localStorage.getItem('token')
  const resp = await fetch('/api/chat/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
    body: JSON.stringify(body),
  })
  const reader = resp.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split('\n')
    buffer = lines.pop()
    for (const line of lines) {
      if (!line.startsWith('data: ')) continue
      try {
        const data = JSON.parse(line.slice(6))
        if (data.token) onToken(data.token)
        if (data.done)  onDone(data.timestamps || [])
      } catch {}
    }
  }
}

export default api
