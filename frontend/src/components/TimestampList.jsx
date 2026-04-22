import { Play, Clock, Loader2 } from 'lucide-react'
import { useRef, useState, useEffect } from 'react'

function fmtTime(sec) {
  const m = Math.floor(sec / 60)
  const s = Math.floor(sec % 60)
  return `${m}:${s.toString().padStart(2, '0')}`
}

export default function TimestampList({ timestamps, docId, fileType }) {
  const mediaRef = useRef(null)
  const [blobUrl, setBlobUrl] = useState(null)
  const [loadingMedia, setLoadingMedia] = useState(false)

  // Fetch media with auth header and create a blob URL the browser can play
  useEffect(() => {
    if (!docId || fileType === 'pdf') return
    let objectUrl = null
    setLoadingMedia(true)
    const token = localStorage.getItem('token')
    fetch(`/api/documents/${docId}/media`, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then(r => r.blob())
      .then(blob => {
        objectUrl = URL.createObjectURL(blob)
        setBlobUrl(objectUrl)
      })
      .catch(() => {})
      .finally(() => setLoadingMedia(false))
    return () => { if (objectUrl) URL.revokeObjectURL(objectUrl) }
  }, [docId, fileType])

  if (!timestamps?.length) return null

  const handlePlay = (startSec) => {
    if (!mediaRef.current) return
    mediaRef.current.currentTime = startSec
    mediaRef.current.play()
  }

  const MediaTag = fileType === 'audio' ? 'audio' : 'video'

  return (
    <div className="card animate-fade-up">
      <h3 className="font-display font-semibold text-sm flex items-center gap-2 mb-3">
        <Clock size={14} className="text-accent" />
        Relevant Timestamps
      </h3>

      {/* Media player — loaded via authenticated blob URL */}
      {fileType !== 'pdf' && (
        <div className="mb-3">
          {loadingMedia ? (
            <div className="flex items-center gap-2 text-muted text-xs py-2">
              <Loader2 size={12} className="animate-spin" /> Loading media…
            </div>
          ) : blobUrl ? (
            <MediaTag
              ref={mediaRef}
              src={blobUrl}
              controls
              className="w-full rounded-lg max-h-40 bg-black"
            />
          ) : null}
        </div>
      )}

      <ul className="space-y-1.5">
        {timestamps.map((ts, i) => (
          <li key={i} className="flex items-start gap-2 group">
            <button
              onClick={() => handlePlay(ts.start_seconds)}
              disabled={!blobUrl}
              className="shrink-0 mt-0.5 w-6 h-6 rounded-full bg-accent/10 hover:bg-accent
                         flex items-center justify-center transition-colors group-hover:bg-accent
                         disabled:opacity-40 disabled:cursor-not-allowed"
              title={`Play from ${fmtTime(ts.start_seconds)}`}
            >
              <Play size={10} className="text-accent group-hover:text-white transition-colors" />
            </button>
            <div className="flex-1 min-w-0">
              <span className="font-mono text-xs text-accent">
                {fmtTime(ts.start_seconds)} – {fmtTime(ts.end_seconds)}
              </span>
              <p className="text-xs text-muted mt-0.5 leading-relaxed line-clamp-2">{ts.text}</p>
            </div>
          </li>
        ))}
      </ul>
    </div>
  )
}
