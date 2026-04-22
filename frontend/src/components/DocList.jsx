import { FileText, Music, Video, Trash2, Clock } from 'lucide-react'
import { deleteDocument } from '../services/api'

const ICON = {
  pdf:   <FileText size={14} className="text-red-400 shrink-0" />,
  audio: <Music    size={14} className="text-green-400 shrink-0" />,
  video: <Video    size={14} className="text-blue-400 shrink-0" />,
}

function fmtSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

export default function DocList({ docs, selected, onSelect, onDeleted }) {
  const handleDelete = async (e, id) => {
    e.stopPropagation()
    await deleteDocument(id)
    onDeleted(id)
  }

  if (!docs.length) return (
    <p className="text-muted text-xs text-center py-8 px-4">
      No documents yet.<br />Upload a file to get started.
    </p>
  )

  return (
    <ul className="space-y-1">
      {docs.map(doc => (
        <li
          key={doc.id}
          onClick={() => onSelect(doc)}
          className={`
            group flex items-start gap-2.5 p-3 rounded-lg cursor-pointer
            transition-all duration-150
            ${selected?.id === doc.id
              ? 'bg-accent/10 border border-accent/30'
              : 'hover:bg-surface border border-transparent'}
          `}
        >
          <div className="mt-0.5">{ICON[doc.file_type]}</div>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium truncate leading-snug">{doc.filename}</p>
            <p className="text-muted text-xs mt-0.5 flex items-center gap-1">
              <span>{fmtSize(doc.size_bytes)}</span>
              {doc.duration_seconds && (
                <>
                  <span>·</span>
                  <Clock size={10} />
                  <span>{Math.round(doc.duration_seconds)}s</span>
                </>
              )}
            </p>
          </div>
          <button
            onClick={e => handleDelete(e, doc.id)}
            className="opacity-0 group-hover:opacity-100 transition-opacity text-muted hover:text-accent p-0.5"
          >
            <Trash2 size={13} />
          </button>
        </li>
      ))}
    </ul>
  )
}
