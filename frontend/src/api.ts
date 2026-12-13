export type ColumnProfile = {
  name: string
  type: string
  nulls: number
  distinct: number
  min: number | null
  max: number | null
}

export type UploadResult = {
  table: string
  rows: number
  columns: ColumnProfile[]
}

export type TablePreview = {
  columns: string[]
  rows: (string | number | boolean | null)[][]
}

export type AskResult = TablePreview & { sql: string }

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, init)
  if (!res.ok) {
    let message = `Request failed (${res.status}).`
    // FastAPI puts user-facing messages in `detail`; 422 has an array there.
    const data = await res.json().catch(() => null)
    if (typeof data?.detail === 'string') message = data.detail
    throw new Error(message)
  }
  return res.json()
}

export function uploadCsv(file: File): Promise<UploadResult> {
  const body = new FormData()
  body.append('file', file)
  return request<UploadResult>('/upload', { method: 'POST', body })
}

export function fetchRows(table: string, limit = 50): Promise<TablePreview> {
  return request<TablePreview>(`/tables/${encodeURIComponent(table)}/rows?limit=${limit}`)
}

export function askQuestion(table: string, question: string): Promise<AskResult> {
  return request<AskResult>('/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ table, question }),
  })
}
