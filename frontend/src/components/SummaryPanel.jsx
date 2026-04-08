import './SummaryPanel.css'

export default function SummaryPanel({ summary, loading }) {
  if (loading) {
    return (
      <div className="summary-panel loading">
        <div className="summary-skeleton-title" />
        <div className="summary-skeleton-line" />
        <div className="summary-skeleton-line short" />
        <div className="summary-skeleton-line" />
      </div>
    )
  }

  if (!summary) return null

  return (
    <div className="summary-panel">
      <div className="summary-header">
        <h2 className="summary-title">Document Summary</h2>
        <div className="summary-filenames">
          {summary.filenames?.map((f, i) => (
            <span key={i} className="summary-filename-tag">📄 {f}</span>
          ))}
        </div>
      </div>

      <p className="summary-text">{summary.summary}</p>

      {summary.doc_types?.length > 0 && (
        <div className="summary-tags">
          {summary.doc_types.map((type, i) => (
            <span key={i} className="doc-type-tag">{type}</span>
          ))}
        </div>
      )}
    </div>
  )
}
