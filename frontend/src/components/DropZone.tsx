import { useState, type ChangeEvent } from 'react'

interface DropZoneProps {
  readonly id: string
  readonly accept: string
  readonly disabled?: boolean
  readonly invalid?: boolean
  readonly describedBy?: string
  readonly onFile: (file: File | null) => void
}

const size = (bytes: number) => (bytes < 1_000_000 ? `${Math.max(1, Math.round(bytes / 1000))} KB` : `${(bytes / 1_000_000).toFixed(1)} MB`)

/**
 * A native file input stretched over a drop area, so clicking, the keyboard and dropping a file are all the
 * browser's own. The words inside are decoration: the input announces its file itself.
 */
export function DropZone({ id, accept, disabled = false, invalid = false, describedBy, onFile }: DropZoneProps) {
  const [file, setFile] = useState<File | null>(null)
  const [over, setOver] = useState(false)

  function change(event: ChangeEvent<HTMLInputElement>) {
    const next = event.target.files?.[0] ?? null
    setFile(next)
    setOver(false)
    onFile(next)
  }

  const state = invalid ? 'invalid' : file ? 'chosen' : over ? 'over' : 'empty'
  return (
    <div className="dropzone" data-state={state} data-disabled={disabled || undefined}>
      <input
        id={id}
        type="file"
        accept={accept}
        disabled={disabled}
        aria-invalid={invalid || undefined}
        aria-describedby={describedBy}
        onChange={change}
        onDragEnter={() => setOver(true)}
        onDragLeave={() => setOver(false)}
        onDrop={() => setOver(false)}
      />
      <span className="dropzone__icon" aria-hidden="true">
        {state === 'chosen' ? '✓' : state === 'invalid' ? '!' : '↑'}
      </span>
      <span className="dropzone__text" aria-hidden="true">
        <strong>{file ? file.name : over ? 'Drop to choose this file' : 'Drag a file here, or click to choose'}</strong>
        <small>{file ? `${size(file.size)} · click or drop to replace` : 'No file chosen'}</small>
      </span>
    </div>
  )
}
