import { useState, useRef, useCallback } from 'react'
import './UploadZone.css'

const ACCEPTED = ['.pdf', '.docx', '.txt']
const MAX_FILES = 5
const MAX_TOTAL_MB = 20

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

const STATUS_TEXT = {
  idle: null,
  parsing: 'Parsing documents…',
  embedding: 'Embedding content…',
  ready: 'Ready',
  error: null,
}

export default function UploadZone({
  onUpload,
  uploadStatus,
  uploadError,
  uploadedFiles,
  collapsed,
}) {
  const [stagedFiles, setStagedFiles] = useState([])
  const [dragOver, setDragOver] = useState(false)
  const [fileErrors, setFileErrors] = useState([])
  const inputRef = useRef(null)
  const [expanded, setExpanded] = useState(false)

  const validateAndStage = useCallback((incoming) => {
    const errors = []
    const valid = []
    let totalSize = stagedFiles.reduce((s, f) => s + f.size, 0)

    for (const file of incoming) {
      const ext = '.' + file.name.split('.').pop().toLowerCase()
      if (!ACCEPTED.includes(ext)) {
        errors.push(`${file.name}: Unsupported type. Use PDF, DOCX, or TXT.`)
        continue
      }
      if (stagedFiles.length + valid.length >= MAX_FILES) {
        errors.push(`${file.name}: Maximum ${MAX_FILES} files allowed.`)
        continue
      }
      totalSize += file.size
      if (totalSize > MAX_TOTAL_MB * 1024 * 1024) {
        errors.push(`${file.name}: Total size exceeds ${MAX_TOTAL_MB}MB.`)
        continue
      }
      valid.push(file)
    }
    setFileErrors(errors)
    if (valid.length > 0) {
      setStagedFiles(prev => [...prev, ...valid])
    }
  }, [stagedFiles])

  const handleDrop = useCallback((e) => {
    e.preventDefault()
    setDragOver(false)
    const files = Array.from(e.dataTransfer.files)
    validateAndStage(files)
  }, [validateAndStage])

  const handleFileInput = useCallback((e) => {
    const files = Array.from(e.target.files)
    validateAndStage(files)
    e.target.value = ''
  }, [validateAndStage])

  const removeStaged = useCallback((index) => {
    setStagedFiles(prev => prev.filter((_, i) => i !== index))
  }, [])

  const handleSubmit = useCallback(async () => {
    if (stagedFiles.length === 0) return
    const filesToUpload = [...stagedFiles]
    setStagedFiles([])
    setFileErrors([])
    const failedFiles = await onUpload(filesToUpload)
    if (failedFiles && failedFiles.length > 0) {
      setFileErrors(failedFiles.map(f => `${f.filename}: ${f.error}`))
    }
  }, [stagedFiles, onUpload])

  const isUploading = uploadStatus === 'parsing' || uploadStatus === 'embedding'
  const statusText = STATUS_TEXT[uploadStatus]

  // Collapsed view for after documents are uploaded
  if (collapsed && !expanded) {
    return (
      <div className="upload-collapsed">
        <div className="upload-collapsed-files">
          {uploadedFiles.map((f, i) => (
            <span key={i} className="upload-file-tag">📄 {f.filename}</span>
          ))}
        </div>
        <button className="btn-upload-more" onClick={() => setExpanded(true)}>
          + Upload more files
        </button>
      </div>
    )
  }

  return (
    <div className="upload-section">
      {collapsed && (
        <button className="btn-collapse" onClick={() => setExpanded(false)}>
          ✕ Close
        </button>
      )}

      <div
        className={`upload-zone${dragOver ? ' drag-over' : ''}`}
        onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        onClick={() => !isUploading && inputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => e.key === 'Enter' && !isUploading && inputRef.current?.click()}
        aria-label="Upload files"
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.docx,.txt"
          multiple
          onChange={handleFileInput}
          style={{ display: 'none' }}
        />
        <div className="upload-zone-icon">📁</div>
        <p className="upload-zone-text">
          Drag & drop files here, or <span className="upload-zone-link">browse</span>
        </p>
        <p className="upload-zone-hint">
          PDF, DOCX, TXT · Up to {MAX_FILES} files · {MAX_TOTAL_MB}MB total
        </p>
      </div>

      {fileErrors.length > 0 && (
        <ul className="upload-errors">
          {fileErrors.map((e, i) => <li key={i}>{e}</li>)}
        </ul>
      )}

      {stagedFiles.length > 0 && (
        <div className="staged-files">
          {stagedFiles.map((file, i) => (
            <div key={i} className="staged-file">
              <span className="staged-file-icon">📄</span>
              <span className="staged-file-name">{file.name}</span>
              <span className="staged-file-size">{formatSize(file.size)}</span>
              <button
                className="staged-file-remove"
                onClick={() => removeStaged(i)}
                aria-label={`Remove ${file.name}`}
              >
                ×
              </button>
            </div>
          ))}
          <button
            className={`btn-upload${isUploading ? ' uploading' : ''}`}
            onClick={handleSubmit}
            disabled={isUploading}
          >
            {isUploading
              ? <><span className="spinner-sm" /> {statusText}</>
              : `Upload ${stagedFiles.length} file${stagedFiles.length > 1 ? 's' : ''}`
            }
          </button>
        </div>
      )}

      {isUploading && stagedFiles.length === 0 && (
        <div className="upload-processing">
          <span className="spinner-sm" />
          <span>{statusText}</span>
        </div>
      )}

      {uploadStatus === 'ready' && !expanded && (
        <div className="upload-ready">
          ✓ Documents processed successfully
        </div>
      )}

      {uploadStatus === 'error' && uploadError && (
        <div className="upload-error-msg">{uploadError}</div>
      )}
    </div>
  )
}
