export type ColumnProfile = {
  name: string
  type: string
  nulls: number
  distinct: number
  min: number | null
  max: number | null
}

export type Dataset = {
  schema: string
  table: string
  rows: number
  columns: ColumnProfile[]
}

export type UploadResult = Dataset & { title: string }

export type ChatRecord = {
  id: number
  title: string
  dataset: Dataset | null
}

export type AskResult = {
  answer: string
  sql: string | null
  columns: string[]
  rows: (string | number | boolean | null)[][]
}

export type Session = { token: string; email: string }

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'
const TOKEN_KEY = 'bi_token'
const EMAIL_KEY = 'bi_email'

export class ApiError extends Error {
  status: number

  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

export function getSession(): Session | null {
  const token = localStorage.getItem(TOKEN_KEY)
  const email = localStorage.getItem(EMAIL_KEY)
  return token && email ? { token, email } : null
}

export function clearSession() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(EMAIL_KEY)
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers)
  const session = getSession()
  if (session) headers.set('Authorization', `Bearer ${session.token}`)

  const res = await fetch(`${API_URL}${path}`, { ...init, headers })
  if (!res.ok) {
    let message = `Request failed (${res.status}).`
    // FastAPI puts user-facing messages in `detail`; 422 has an array there.
    const data = await res.json().catch(() => null)
    if (typeof data?.detail === 'string') message = data.detail
    throw new ApiError(message, res.status)
  }
  if (res.status === 204) return undefined as T
  return res.json()
}

function saveSession(session: Session) {
  localStorage.setItem(TOKEN_KEY, session.token)
  localStorage.setItem(EMAIL_KEY, session.email)
}

export async function login(email: string, password: string): Promise<Session> {
  const session = await request<Session>('/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  })
  saveSession(session)
  return session
}

export async function register(email: string, password: string): Promise<Session> {
  const session = await request<Session>('/auth/register', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  })
  saveSession(session)
  return session
}

export async function logout(): Promise<void> {
  try {
    await request<void>('/auth/logout', { method: 'POST' })
  } finally {
    clearSession()
  }
}

export function uploadFile(chatId: number, file: File): Promise<UploadResult> {
  const body = new FormData()
  body.append('chat_id', String(chatId))
  body.append('file', file)
  return request<UploadResult>('/upload', { method: 'POST', body })
}

export function listChats(): Promise<ChatRecord[]> {
  return request<ChatRecord[]>('/chats')
}

export function createChat(): Promise<ChatRecord> {
  return request<ChatRecord>('/chats', { method: 'POST' })
}

export function deleteChat(id: number): Promise<void> {
  return request<void>(`/chats/${id}`, { method: 'DELETE' })
}

export function askQuestion(chatId: number, question: string): Promise<AskResult> {
  return request<AskResult>('/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ chat_id: chatId, question }),
  })
}
