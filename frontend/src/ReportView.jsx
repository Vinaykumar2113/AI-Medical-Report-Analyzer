function range({ low, high }) {
  if (low !== null && high !== null) return `${low} – ${high}`
  return high !== null ? `Below ${high}` : `Above ${low}`
}

export default function ReportView({ report, onDelete }) {
  return (
    <article>
      <header className="row">
        <h2>{report.filename}</h2>
        <button className="link" onClick={onDelete}>Delete report</button>
      </header>
      <p className="summary">{report.summary}</p>
      <p className="note">
        {report.summary_source === 'llm' ? 'Summary written by AI. ' : ''}
        {report.method === 'ocr' ? 'Read from a scan, so check the values against your report. ' : ''}
        For information only, not medical advice.
      </p>
      <div className="scroll">
        <table>
          <thead>
            <tr><th>Test</th><th>Result</th><th>Range on report</th><th>Status</th></tr>
          </thead>
          <tbody>
            {report.results.map((r) => (
              <tr key={r.name}>
                <td>{r.name}</td>
                <td className="num">{r.value} {r.unit}</td>
                <td className="num">{range(r)}</td>
                <td><span className={`status ${r.status}`}>{r.status}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </article>
  )
}
