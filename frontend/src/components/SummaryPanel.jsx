import { ChevronDown, ChevronUp, FileText, AlignLeft } from 'lucide-react'
import { useState } from 'react'
import ReactMarkdown from 'react-markdown'

export default function SummaryPanel({ doc }) {
  const [open, setOpen] = useState(true)

  if (!doc) return null

  return (
    <div className="card animate-fade-up">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center justify-between gap-2 text-left"
      >
        <span className="flex items-center gap-2 font-display font-semibold text-sm">
          <AlignLeft size={14} className="text-accent" />
          Summary
        </span>
        {open ? <ChevronUp size={14} className="text-muted" /> : <ChevronDown size={14} className="text-muted" />}
      </button>

      {open && (
        <div className="mt-3 pt-3 border-t border-border">
          {doc.summary ? (
            <p className="text-sm text-paper/80 leading-relaxed">{doc.summary}</p>
          ) : (
            <p className="text-sm text-muted italic">No summary available for this document.</p>
          )}
        </div>
      )}
    </div>
  )
}
