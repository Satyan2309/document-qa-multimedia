import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { listDocuments } from '../services/api'
import Uploader from '../components/Uploader'
import DocList from '../components/DocList'
import ChatPanel from '../components/ChatPanel'
import SummaryPanel from '../components/SummaryPanel'
import TimestampList from '../components/TimestampList'
import { FileText, LogOut, ChevronLeft, ChevronRight, Menu, X } from 'lucide-react'

export default function Dashboard() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [docs, setDocs] = useState([])
  const [selectedDoc, setSelectedDoc] = useState(null)
  const [timestamps, setTimestamps] = useState([])
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [rightOpen, setRightOpen] = useState(true)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    listDocuments()
      .then(r => setDocs(r.data.documents))
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [])

  const handleLogout = () => { logout(); navigate('/login') }

  const handleUploaded = (doc) => {
    setDocs(prev => [doc, ...prev])
    setSelectedDoc(doc)
    setTimestamps([])
  }

  const handleDeleted = (id) => {
    setDocs(prev => prev.filter(d => d.id !== id))
    if (selectedDoc?.id === id) { setSelectedDoc(null); setTimestamps([]) }
  }

  const handleSelectDoc = (doc) => {
    setSelectedDoc(doc)
    setTimestamps([])
  }

  return (
    <div className="h-screen flex flex-col overflow-hidden">
      {/* Top nav */}
      <header className="shrink-0 h-12 border-b border-border flex items-center px-4 gap-3">
        <div className="flex items-center gap-2 mr-auto">
          <div className="w-6 h-6 bg-accent rounded flex items-center justify-center">
            <FileText size={12} className="text-white" />
          </div>
          <span className="font-display font-bold text-sm tracking-tight">DocQA</span>
        </div>
        <span className="text-muted text-xs hidden sm:block">
          Hi, <span className="text-paper">{user?.username}</span>
        </span>
        <button onClick={handleLogout} className="btn-ghost py-1.5 px-3 flex items-center gap-1.5 text-xs">
          <LogOut size={12} /> Sign out
        </button>
      </header>

      {/* Body */}
      <div className="flex-1 flex overflow-hidden">

        {/* Left sidebar — docs */}
        <aside className={`shrink-0 border-r border-border flex flex-col transition-all duration-300 ${sidebarOpen ? 'w-64' : 'w-0 overflow-hidden'}`}>
          <div className="p-4 space-y-4 overflow-y-auto flex-1">
            <Uploader onUploaded={handleUploaded} />
            <div>
              <h2 className="font-display font-semibold text-xs text-muted uppercase tracking-widest mb-2 px-1">
                Documents ({docs.length})
              </h2>
              {loading
                ? <p className="text-muted text-xs px-1">Loading…</p>
                : <DocList docs={docs} selected={selectedDoc} onSelect={handleSelectDoc} onDeleted={handleDeleted} />}
            </div>
          </div>
        </aside>

        {/* Toggle left */}
        <button
          onClick={() => setSidebarOpen(o => !o)}
          className="shrink-0 w-5 border-r border-border flex items-center justify-center hover:bg-surface transition-colors text-muted hover:text-paper"
        >
          {sidebarOpen ? <ChevronLeft size={12} /> : <ChevronRight size={12} />}
        </button>

        {/* Center — chat */}
        <main className="flex-1 flex flex-col overflow-hidden">
          <ChatPanel doc={selectedDoc} onTimestamps={setTimestamps} />
        </main>

        {/* Toggle right */}
        <button
          onClick={() => setRightOpen(o => !o)}
          className="shrink-0 w-5 border-l border-border flex items-center justify-center hover:bg-surface transition-colors text-muted hover:text-paper"
        >
          {rightOpen ? <ChevronRight size={12} /> : <ChevronLeft size={12} />}
        </button>

        {/* Right panel — summary + timestamps */}
        <aside className={`shrink-0 border-l border-border flex flex-col transition-all duration-300 ${rightOpen ? 'w-72' : 'w-0 overflow-hidden'}`}>
          <div className="p-4 space-y-3 overflow-y-auto flex-1">
            <SummaryPanel doc={selectedDoc} />
            <TimestampList
              timestamps={timestamps}
              docId={selectedDoc?.id}
              fileType={selectedDoc?.file_type}
            />
            {!selectedDoc && (
              <p className="text-muted text-xs text-center py-8">
                Select a document to see its summary and timestamps here.
              </p>
            )}
          </div>
        </aside>
      </div>
    </div>
  )
}
