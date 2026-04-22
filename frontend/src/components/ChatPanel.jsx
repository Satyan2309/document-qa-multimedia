import { useState, useRef, useEffect } from 'react'
import { Send, Bot, User, Loader2, Sparkles } from 'lucide-react'
import { streamChat } from '../services/api'
import ReactMarkdown from 'react-markdown'

export default function ChatPanel({ doc, onTimestamps }) {
  const [messages, setMessages] = useState([])
  const [input, setInput]       = useState('')
  const [streaming, setStreaming] = useState(false)
  const bottomRef = useRef(null)

  useEffect(() => {
    setMessages([])
  }, [doc?.id])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const send = async () => {
    if (!input.trim() || !doc || streaming) return
    const question = input.trim()
    setInput('')

    const userMsg = { role: 'user', content: question, ts: Date.now() }
    setMessages(prev => [...prev, userMsg])

    const aiMsg = { role: 'assistant', content: '', ts: Date.now() + 1 }
    setMessages(prev => [...prev, aiMsg])
    setStreaming(true)

    try {
      await streamChat(
        {
          document_id: doc.id,
          question,
          history: messages.map(m => ({ role: m.role, content: m.content, timestamp: new Date().toISOString() })),
        },
        token => {
          setMessages(prev => {
            const copy = [...prev]
            copy[copy.length - 1] = { ...copy[copy.length - 1], content: copy[copy.length - 1].content + token }
            return copy
          })
        },
        ts => {
          if (ts?.length) onTimestamps(ts)
        }
      )
    } catch (err) {
      setMessages(prev => {
        const copy = [...prev]
        copy[copy.length - 1] = { ...copy[copy.length - 1], content: 'Sorry, something went wrong. Please try again.' }
        return copy
      })
    } finally {
      setStreaming(false)
    }
  }

  const handleKey = e => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() }
  }

  if (!doc) return (
    <div className="flex-1 flex flex-col items-center justify-center text-center gap-3 p-8 opacity-50">
      <Sparkles size={28} className="text-muted" />
      <p className="text-sm text-muted">Select a document to start asking questions</p>
    </div>
  )

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="px-5 py-3 border-b border-border flex items-center gap-2 shrink-0">
        <Bot size={15} className="text-accent" />
        <span className="font-display font-semibold text-sm">{doc.filename}</span>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-5 py-4 space-y-4">
        {messages.length === 0 && (
          <div className="text-center py-12">
            <p className="text-muted text-sm">Ask anything about this document…</p>
            <div className="flex flex-wrap gap-2 justify-center mt-4">
              {['Summarize the key points', 'What are the main topics?', 'List the conclusions'].map(q => (
                <button key={q} onClick={() => setInput(q)}
                  className="text-xs bg-surface border border-border hover:border-accent/40 rounded-full px-3 py-1.5 text-muted hover:text-paper transition-all">
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg, i) => (
          <div key={i} className={`flex gap-3 animate-fade-up ${msg.role === 'user' ? 'justify-end' : ''}`}>
            {msg.role === 'assistant' && (
              <div className="w-7 h-7 rounded-full bg-accent/10 border border-accent/30 flex items-center justify-center shrink-0 mt-0.5">
                <Bot size={13} className="text-accent" />
              </div>
            )}
            <div className={`max-w-[80%] rounded-xl px-4 py-3 text-sm leading-relaxed
              ${msg.role === 'user'
                ? 'bg-accent text-white rounded-tr-sm'
                : 'bg-surface border border-border rounded-tl-sm'}`}>
              {msg.role === 'assistant' && !msg.content && streaming ? (
                <span className="flex gap-1 items-center h-5">
                  {[0,1,2].map(n => (
                    <span key={n} className="w-1.5 h-1.5 rounded-full bg-muted animate-pulse-dot"
                      style={{ animationDelay: `${n * 0.2}s` }} />
                  ))}
                </span>
              ) : (
                <ReactMarkdown className="prose prose-invert prose-sm max-w-none">
                  {msg.content}
                </ReactMarkdown>
              )}
            </div>
            {msg.role === 'user' && (
              <div className="w-7 h-7 rounded-full bg-surface border border-border flex items-center justify-center shrink-0 mt-0.5">
                <User size={13} className="text-muted" />
              </div>
            )}
          </div>
        ))}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="px-5 py-4 border-t border-border shrink-0">
        <div className="flex gap-2">
          <textarea
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKey}
            placeholder="Ask a question… (Enter to send)"
            rows={1}
            disabled={streaming}
            className="input resize-none flex-1 min-h-[42px] max-h-[120px] py-2.5"
          />
          <button
            onClick={send}
            disabled={!input.trim() || streaming}
            className="btn-primary px-3.5 py-2.5 flex items-center justify-center disabled:opacity-40 disabled:cursor-not-allowed"
          >
            {streaming
              ? <Loader2 size={15} className="animate-spin" />
              : <Send size={15} />}
          </button>
        </div>
      </div>
    </div>
  )
}
