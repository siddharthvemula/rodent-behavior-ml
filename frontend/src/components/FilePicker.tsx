import { useId, useState } from 'react'
import { checkKeypointsFile } from '../lib/fileChecks'
import { DropZone } from './DropZone'

interface FilePickerProps {
  readonly label: string
  readonly hint?: string
  readonly onChange: (file: File | null) => void
  readonly disabled?: boolean
}

export function FilePicker({ label, hint, onChange, disabled = false }: FilePickerProps) {
  const inputId = useId()
  const hintId = `${inputId}-hint`
  const errorId = `${inputId}-error`
  const [problem, setProblem] = useState<string | null>(null)

  function handleFile(file: File | null) {
    const found = file ? checkKeypointsFile(file) : null
    setProblem(found)
    // A file that fails the quick checks is treated as "nothing selected", so the run button stays disabled.
    onChange(found ? null : file)
  }

  return (
    <div className="file-picker">
      <label htmlFor={inputId} className="file-picker__label">
        {label}
      </label>
      <DropZone
        id={inputId}
        accept=".json,application/json"
        onFile={handleFile}
        disabled={disabled}
        invalid={problem !== null}
        describedBy={[hint ? hintId : null, problem ? errorId : null].filter(Boolean).join(' ') || undefined}
      />
      {hint && (
        <span id={hintId} className="file-picker__hint">
          {hint}
        </span>
      )}
      {problem && (
        <span id={errorId} className="file-picker__error" role="alert">
          {problem}
        </span>
      )}
    </div>
  )
}
