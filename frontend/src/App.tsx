import { useRef, useState } from 'react'
import type { ChangeEvent, FormEvent } from 'react'
import { askQuestion, fetchRows, uploadCsv } from './api'
import type { AskResult, ColumnProfile, TablePreview, UploadResult } from './api'
import './App.css'

const rowFormat = new Intl.NumberFormat()

function formatValue(value: number) {
  return Number.isInteger(value) ? rowFormat.format(value) : value.toLocaleString()
}

function cellText(value: string | number | boolean | null) {
  if (value === null) return '—'
  if (typeof value === 'number') return formatValue(value)
  return String(value)
}

function ProfileTable({ columns }: { columns: ColumnProfile[] }) {
  return (
    <div className="table-wrap">
      <table>
        <caption className="sr-only">Column profile</caption>
        <thead>
          <tr>
            <th scope="col">Column</th>
            <th scope="col">Type</th>
            <th scope="col" className="numeric">
              Nulls
            </th>
            <th scope="col" className="numeric">
              Distinct
            </th>
            <th scope="col" className="numeric">
              Min
            </th>
            <th scope="col" className="numeric">
              Max
            </th>
          </tr>
        </thead>
        <tbody>
          {columns.map((col) => (
            <tr key={col.name}>
              <td className="mono">{col.name}</td>
              <td className="mono type">{col.type}</td>
              <td className="numeric">{rowFormat.format(col.nulls)}</td>
              <td className="numeric">{rowFormat.format(col.distinct)}</td>
              <td className="numeric">
                {col.min === null ? '—' : formatValue(col.min)}
              </td>
              <td className="numeric">
                {col.max === null ? '—' : formatValue(col.max)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function DataTable({ preview }: { preview: TablePreview }) {
  return (
    <div className="table-wrap">
      <table>
        <caption className="sr-only">Query result</caption>
        <thead>
          <tr>
            {preview.columns.map((column) => (
              <th scope="col" key={column} className="mono">
                {column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {preview.rows.length === 0 ? (
            <tr>
              <td colSpan={preview.columns.length}>No rows.</td>
            </tr>
          ) : (
            preview.rows.map((row, rowIndex) => (
              <tr key={rowIndex}>
                {row.map((value, cellIndex) => (
                  <td key={cellIndex}>{cellText(value)}</td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  )
}

function App() {
  const inputRef = useRef<HTMLInputElement>(null)
  const [file, setFile] = useState<File | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<UploadResult | null>(null)

  const [preview, setPreview] = useState<TablePreview | null>(null)
  const [previewError, setPreviewError] = useState<string | null>(null)
  const [previewLoading, setPreviewLoading] = useState(false)

  const [question, setQuestion] = useState('')
  const [asking, setAsking] = useState(false)
  const [answer, setAnswer] = useState<AskResult | null>(null)
  const [askError, setAskError] = useState<string | null>(null)

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    setFile(event.target.files?.[0] ?? null)
    setError(null)
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!file) return

    setLoading(true)
    setError(null)
    setPreview(null)
    setPreviewError(null)
    setAnswer(null)
    setAskError(null)
    try {
      const uploaded = await uploadCsv(file)
      setResult(uploaded)
      setFile(null)
      // Reset the input so picking the same file again still fires onChange.
      if (inputRef.current) inputRef.current.value = ''

      setPreviewLoading(true)
      try {
        setPreview(await fetchRows(uploaded.table))
      } catch (err) {
        setPreviewError(err instanceof Error ? err.message : 'Could not load preview.')
      } finally {
        setPreviewLoading(false)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed.')
    } finally {
      setLoading(false)
    }
  }

  async function handleAsk(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!result || !question.trim()) return

    setAsking(true)
    setAskError(null)
    setAnswer(null)
    try {
      setAnswer(await askQuestion(result.table, question.trim()))
    } catch (err) {
      setAskError(err instanceof Error ? err.message : 'Could not answer that.')
    } finally {
      setAsking(false)
    }
  }

  return (
    <>
      <header className="app-header">
        <div className="shell">
          <h1>BI Platform</h1>
          <p>Upload a CSV, then ask questions about it in plain English.</p>
        </div>
      </header>

      <main className="app-main shell">
        <form className="upload-card" onSubmit={handleSubmit}>
          <div className="field">
            <label htmlFor="csv-file">CSV file</label>
            <input
              ref={inputRef}
              id="csv-file"
              type="file"
              accept=".csv,text/csv"
              onChange={handleFileChange}
              disabled={loading}
            />
            <p className="hint">
              {file ? file.name : 'Choose a single .csv file, up to one at a time.'}
            </p>
          </div>

          <button type="submit" className="primary" disabled={!file || loading} aria-busy={loading}>
            {loading ? 'Uploading…' : 'Upload'}
          </button>

          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
        </form>

        {result && (
          <section className="result" aria-labelledby="result-heading">
            <h2 id="result-heading">
              Loaded into <code>ws_1.{result.table}</code>
            </h2>
            <p className="summary">
              {rowFormat.format(result.rows)} rows · {result.columns.length} columns
            </p>
            <ProfileTable columns={result.columns} />

            <div className="ask-card">
              <h3 className="ask-heading">Ask a question</h3>
              <form className="ask-form" onSubmit={handleAsk}>
                <label htmlFor="question" className="sr-only">
                  Question about this data
                </label>
                <input
                  id="question"
                  type="text"
                  value={question}
                  onChange={(event) => setQuestion(event.target.value)}
                  placeholder="Which month had the highest sales?"
                  disabled={asking}
                  maxLength={1000}
                />
                <button
                  type="submit"
                  className="primary"
                  disabled={!question.trim() || asking}
                  aria-busy={asking}
                >
                  {asking ? 'Thinking…' : 'Ask'}
                </button>
              </form>

              {askError && (
                <p className="error" role="alert">
                  {askError}
                </p>
              )}
              {asking && <p className="hint">Writing and running SQL…</p>}

              {answer && (
                <div className="answer">
                  <pre className="sql">
                    <code>{answer.sql}</code>
                  </pre>
                  <DataTable preview={answer} />
                </div>
              )}
            </div>

            {previewError && (
              <p className="error" role="alert">
                {previewError}
              </p>
            )}
            {previewLoading && <p className="hint">Loading preview…</p>}
            {preview && (
              <>
                <h3 className="ask-heading">
                  Preview · first {rowFormat.format(preview.rows.length)} rows
                </h3>
                <DataTable preview={preview} />
              </>
            )}
          </section>
        )}
      </main>
    </>
  )
}

export default App
