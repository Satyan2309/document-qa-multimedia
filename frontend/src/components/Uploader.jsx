import { useCallback, useState } from 'react'
import { useDropzone } from 'react-dropzone'
import { Upload, FileText, Music, Video, X, Loader2, CheckCircle2 } from 'lucide-react'
import { uploadDocument } from '../services/api'

const TYPE_ICON = {
  pdf:   <FileText size={16} className="text-red-400" />,
  audio: <Music    size={16} className="text-green-400" />,
  video: <Video    size={16} className="text-blue-400" />,
}

const ACCEPT = {
  'application/pdf': ['.pdf'],
  'audio/mpeg': ['.mp3'], 'audio/wav': ['.wav'], 'audio/mp4': ['.m4a'], 'audio/ogg': ['.ogg'],
  'video/mp4': ['.mp4'], 'video/webm': ['.webm'], 'video/quicktime': ['.mov'],
}

export default function Uploader({ onUploaded }) {
  const [status, setStatus] = useState('idle') // idle | uploading | done | error
  const [msg, setMsg]       = useState('')

  const onDrop = useCallback(async ([file]) => {
    if (!file) return
    setStatus('uploading')
    setMsg('')
    try {
      const { data } = await uploadDocument(file)
      setStatus('done')
      setMsg(`"${data.filename}" uploaded successfully`)
      onUploaded(data)
      setTimeout(() => setStatus('idle'), 2500)
    } catch (err) {
      setStatus('error')
      setMsg(err.response?.data?.detail || 'Upload failed')
    }
  }, [onUploaded])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop, accept: ACCEPT, maxFiles: 1, disabled: status === 'uploading',
  })

  return (
    <div>
      <div
        {...getRootProps()}
        className={`
          border-2 border-dashed rounded-xl p-8 text-center cursor-pointer
          transition-all duration-200
          ${isDragActive ? 'border-accent bg-accent/5' : 'border-border hover:border-accent/40'}
          ${status === 'uploading' ? 'opacity-60 pointer-events-none' : ''}
        `}
      >
        <input {...getInputProps()} />
        <div className="flex flex-col items-center gap-3">
          {status === 'uploading'
            ? <Loader2 size={28} className="text-accent animate-spin" />
            : status === 'done'
            ? <CheckCircle2 size={28} className="text-green-400" />
            : <Upload size={28} className="text-muted" />
          }
          <div>
            <p className="font-display font-semibold text-sm">
              {isDragActive ? 'Drop it here' : status === 'uploading' ? 'Processing…' : 'Drop a file or click to browse'}
            </p>
            <p className="text-muted text-xs mt-1">PDF · MP3 · MP4 · WAV · MOV · WebM (max 100 MB)</p>
          </div>
        </div>
      </div>

      {msg && (
        <p className={`text-xs mt-2 px-1 ${status === 'error' ? 'text-accent' : 'text-green-400'}`}>
          {msg}
        </p>
      )}

      {/* File type legend */}
      <div className="flex gap-4 mt-3 px-1">
        {Object.entries(TYPE_ICON).map(([type, icon]) => (
          <span key={type} className="flex items-center gap-1 text-xs text-muted capitalize">
            {icon} {type}
          </span>
        ))}
      </div>
    </div>
  )
}
