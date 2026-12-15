import { useEffect, useRef, useState } from 'react'
import type { ChangeEvent, FormEvent } from 'react'
import { LoaderCircle, MessageSquare } from 'lucide-react'

import {
  ApiError,
  askQuestion,
  clearSession,
  createChat,
  deleteChat,
  getSession,
  listChats,
  logout,
  uploadFile,
} from '@/api'
import type { AskResult, ColumnProfile, Session } from '@/api'
import { AppSidebar } from '@/components/app-sidebar'
import { AuthScreen } from '@/components/auth-screen'
import { ResultChart } from '@/components/result-chart'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { SidebarInset, SidebarProvider, SidebarTrigger } from '@/components/ui/sidebar'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { TooltipProvider } from '@/components/ui/tooltip'
import { toChat } from '@/types'
import type { Chat } from '@/types'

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
    <Table aria-label="Column profile" className="text-sm">
      <TableHeader>
        <TableRow>
          <TableHead>Column</TableHead>
          <TableHead>Type</TableHead>
          <TableHead className="text-right">Nulls</TableHead>
          <TableHead className="text-right">Distinct</TableHead>
          <TableHead className="text-right">Min</TableHead>
          <TableHead className="text-right">Max</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {columns.map((column) => (
          <TableRow key={column.name}>
            <TableCell className="font-mono text-xs">{column.name}</TableCell>
            <TableCell className="font-mono text-xs text-muted-foreground">
              {column.type}
            </TableCell>
            <TableCell className="text-right tabular-nums">
              {rowFormat.format(column.nulls)}
            </TableCell>
            <TableCell className="text-right tabular-nums">
              {rowFormat.format(column.distinct)}
            </TableCell>
            <TableCell className="text-right tabular-nums">
              {column.min === null ? '—' : formatValue(column.min)}
            </TableCell>
            <TableCell className="text-right tabular-nums">
              {column.max === null ? '—' : formatValue(column.max)}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}

function ResultTable({ answer }: { answer: AskResult }) {
  return (
    <div className="overflow-x-auto rounded-md border">
      <Table aria-label="Query result" className="text-sm">
        <TableHeader>
          <TableRow>
            {answer.columns.map((column) => (
              <TableHead key={column} className="font-mono text-xs">
                {column}
              </TableHead>
            ))}
          </TableRow>
        </TableHeader>
        <TableBody>
          {answer.rows.length === 0 ? (
            <TableRow>
              <TableCell colSpan={answer.columns.length} className="text-muted-foreground">
                No rows.
              </TableCell>
            </TableRow>
          ) : (
            answer.rows.map((row, rowIndex) => (
              <TableRow key={rowIndex}>
                {row.map((value, cellIndex) => (
                  <TableCell key={cellIndex} className="whitespace-nowrap tabular-nums">
                    {cellText(value)}
                  </TableCell>
                ))}
              </TableRow>
            ))
          )}
        </TableBody>
      </Table>
    </div>
  )
}

function App() {
  const fileInputRef = useRef<HTMLInputElement>(null)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const [session, setSession] = useState<Session | null>(() => getSession())
  const [chats, setChats] = useState<Chat[]>([])
  const [chatsLoading, setChatsLoading] = useState(() => getSession() !== null)
  const [activeId, setActiveId] = useState<number | null>(null)
  const [creatingChat, setCreatingChat] = useState(false)
  const [file, setFile] = useState<File | null>(null)
  const [uploadingFor, setUploadingFor] = useState<number | null>(null)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [question, setQuestion] = useState('')
  const [askingFor, setAskingFor] = useState<number | null>(null)
  const [askError, setAskError] = useState<string | null>(null)
  const [deletingId, setDeletingId] = useState<number | null>(null)
  const [deleteError, setDeleteError] = useState<string | null>(null)

  const active = chats.find((chat) => chat.id === activeId) ?? chats[0]
  const messageCount = active?.messages.length ?? 0

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ block: 'end', behavior: 'smooth' })
  }, [activeId, messageCount, askingFor])

  useEffect(() => {
    if (!session) return

    let cancelled = false
    listChats()
      .then((records) => {
        if (cancelled) return
        const loaded = records.map(toChat)
        setChats(loaded)
        setActiveId(loaded[0]?.id ?? null)
      })
      .catch((err) => {
        if (cancelled) return
        if (err instanceof ApiError && err.status === 401) {
          clearSession()
          setSession(null)
          setChats([])
          setActiveId(null)
          return
        }
        setDeleteError(err instanceof Error ? err.message : 'Could not load chats.')
      })
      .finally(() => {
        if (!cancelled) setChatsLoading(false)
      })

    return () => {
      cancelled = true
    }
  }, [session])

  function updateChat(id: number, update: (chat: Chat) => Chat) {
    setChats((prev) => prev.map((chat) => (chat.id === id ? update(chat) : chat)))
  }

  function resetInputs() {
    setFile(null)
    setQuestion('')
    setUploadError(null)
    setAskError(null)
    setDeleteError(null)
    if (fileInputRef.current) fileInputRef.current.value = ''
  }

  function endSession() {
    clearSession()
    setSession(null)
    setChats([])
    setActiveId(null)
    resetInputs()
  }

  async function handleLogout() {
    try {
      await logout()
    } catch {
      // Token may already be dead; local cleanup still applies.
    }
    endSession()
  }

  function handleAuthenticated(next: Session) {
    setDeleteError(null)
    setChatsLoading(true)
    setSession(next)
  }

  async function handleNew() {
    if (creatingChat) return

    setCreatingChat(true)
    setDeleteError(null)
    try {
      const record = await createChat()
      setChats((prev) => [toChat(record), ...prev])
      setActiveId(record.id)
      resetInputs()
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        endSession()
        return
      }
      setDeleteError(err instanceof Error ? err.message : 'Could not create a chat.')
    } finally {
      setCreatingChat(false)
    }
  }

  function handleSelect(id: number) {
    setActiveId(id)
    resetInputs()
  }

  async function handleDelete(id: number): Promise<boolean> {
    if (deletingId) return false

    setDeletingId(id)
    setDeleteError(null)
    try {
      await deleteChat(id)
      const remaining = chats.filter((item) => item.id !== id)
      setChats(remaining)
      setActiveId((current) => (current === id ? (remaining[0]?.id ?? null) : current))
      if (id === activeId) resetInputs()
      return true
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        endSession()
        return false
      }
      setDeleteError(err instanceof Error ? err.message : 'Could not delete this chat.')
      return false
    } finally {
      setDeletingId(null)
    }
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const picked = event.target.files?.[0] ?? null
    if (picked && !/\.(csv|xlsx|xls)$/i.test(picked.name)) {
      setFile(null)
      setUploadError('Only .csv, .xlsx, or .xls files are supported.')
      event.target.value = ''
      return
    }
    setFile(picked)
    setUploadError(null)
  }

  async function handleUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!file || !active) return

    const chatId = active.id
    setUploadingFor(chatId)
    setUploadError(null)
    try {
      const dataset = await uploadFile(chatId, file)
      updateChat(chatId, (chat) => ({ ...chat, dataset, title: dataset.title }))
      setFile(null)
      if (fileInputRef.current) fileInputRef.current.value = ''
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        endSession()
        return
      }
      setUploadError(err instanceof Error ? err.message : 'Upload failed.')
    } finally {
      setUploadingFor(null)
    }
  }

  async function handleAsk(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const text = question.trim()
    if (!active?.dataset || !text) return

    const chatId = active.id
    setAskingFor(chatId)
    setAskError(null)
    try {
      const answer = await askQuestion(chatId, text)
      updateChat(chatId, (chat) => ({
        ...chat,
        messages: [
          ...chat.messages,
          { id: crypto.randomUUID(), question: text, answer },
        ],
      }))
      setQuestion('')
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        endSession()
        return
      }
      setAskError(err instanceof Error ? err.message : 'Could not answer that.')
    } finally {
      setAskingFor(null)
    }
  }

  if (!session) {
    return <AuthScreen onAuthenticated={handleAuthenticated} />
  }

  const isUploading = active ? uploadingFor === active.id : false
  const isAsking = active ? askingFor === active.id : false

  return (
    <TooltipProvider>
      <SidebarProvider>
        <AppSidebar
          chats={chats}
          activeId={active?.id ?? null}
          loading={chatsLoading}
          creating={creatingChat}
          deletingId={deletingId}
          onSelect={handleSelect}
          onNew={handleNew}
          onDelete={handleDelete}
        />

        <SidebarInset className="h-svh min-w-0 overflow-hidden">
          <header className="flex h-14 shrink-0 items-center gap-2 border-b px-4">
            <SidebarTrigger className="-ml-1" />
            <span className="h-4 w-px bg-border" />
            <h1 className="truncate text-sm font-medium">{active?.title ?? 'Chats'}</h1>
            <div className="ml-auto flex shrink-0 items-center gap-3">
              {active?.dataset && (
                <span className="hidden font-mono text-xs text-muted-foreground sm:inline">
                  {active.dataset.schema}.{active.dataset.table}
                </span>
              )}
              <span className="hidden max-w-40 truncate text-xs text-muted-foreground sm:inline">
                {session.email}
              </span>
              <Button type="button" variant="outline" size="sm" onClick={handleLogout}>
                Sign out
              </Button>
            </div>
          </header>

          {active ? (
            <div className="flex min-h-0 flex-1 flex-col">
            <div className="flex-1 overflow-y-auto">
              <div className="mx-auto flex w-full max-w-4xl flex-col gap-6 p-4 md:p-6">
                {deleteError && (
                  <p
                    role="alert"
                    className="rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive"
                  >
                    {deleteError}
                  </p>
                )}
                {!active.dataset ? (
                  <div className="rounded-lg border p-6">
                    <h2 className="text-base font-semibold">Upload a file</h2>
                    <p className="mt-1 text-sm text-muted-foreground">
                      CSV or Excel (.xlsx, .xls). The file becomes a table in this chat, then ask
                      questions about it.
                    </p>
                    <form onSubmit={handleUpload} className="mt-4 flex flex-col gap-3">
                      <label htmlFor="csv-file" className="sr-only">
                        CSV or Excel file
                      </label>
                      <Input
                        ref={fileInputRef}
                        id="csv-file"
                        type="file"
                        accept=".csv,.xlsx,.xls,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,application/vnd.ms-excel"
                        onChange={handleFileChange}
                        disabled={isUploading}
                        className="h-10 cursor-pointer file:mr-3 file:rounded-md file:border-0 file:bg-secondary file:px-3 file:py-1 file:text-xs file:font-medium file:text-secondary-foreground"
                      />
                      <div className="flex items-center gap-3">
                        <Button type="submit" disabled={!file || isUploading} aria-busy={isUploading}>
                          {isUploading ? 'Uploading…' : 'Upload'}
                        </Button>
                        {file && (
                          <span className="truncate text-xs text-muted-foreground">
                            {file.name}
                          </span>
                        )}
                      </div>
                    </form>
                    {uploadError && (
                      <p role="alert" className="mt-3 text-sm text-destructive">
                        {uploadError}
                      </p>
                    )}
                  </div>
                ) : (
                  <>
                    <div className="rounded-lg border p-4">
                      <div className="flex flex-wrap items-baseline justify-between gap-2">
                        <p className="font-mono text-sm font-medium">
                          {active.dataset.schema}.{active.dataset.table}
                        </p>
                        <p className="text-xs text-muted-foreground">
                          {rowFormat.format(active.dataset.rows)} rows ·{' '}
                          {active.dataset.columns.length} columns
                        </p>
                      </div>
                      <div className="mt-4">
                        <ProfileTable columns={active.dataset.columns} />
                      </div>
                    </div>

                    {active.messages.length === 0 && (
                      <p className="flex items-center gap-2 text-sm text-muted-foreground">
                        <MessageSquare className="size-4" />
                        Ask a question below to start analysing this data.
                      </p>
                    )}

                    {active.messages.map((message) => (
                      <div key={message.id} className="space-y-3">
                        <p className="text-sm font-medium">{message.question}</p>
                        <p className="whitespace-pre-wrap text-sm">{message.answer.answer}</p>
                        {message.answer.sql !== null && (
                          <>
                            <pre className="overflow-x-auto rounded-md border bg-muted/50 p-3 font-mono text-xs leading-relaxed">
                              <code>{message.answer.sql}</code>
                            </pre>
                            <ResultChart
                              columns={message.answer.columns}
                              rows={message.answer.rows}
                            />
                            <ResultTable answer={message.answer} />
                          </>
                        )}
                      </div>
                    ))}
                    <div ref={messagesEndRef} />
                  </>
                )}
              </div>
            </div>

            {active.dataset && (
              <form
                onSubmit={handleAsk}
                className="shrink-0 border-t bg-background p-3 md:p-4"
              >
                <div className="mx-auto flex w-full max-w-4xl items-center gap-2">
                  <Input
                    value={question}
                    onChange={(event) => setQuestion(event.target.value)}
                    placeholder="e.g. Which month had the highest sales?"
                    aria-label="Question about this data"
                    disabled={isAsking}
                  />
                  <Button
                    type="submit"
                    disabled={!question.trim() || isAsking}
                    aria-busy={isAsking}
                  >
                    {isAsking ? 'Thinking…' : 'Ask'}
                  </Button>
                </div>
                {askError && (
                  <p
                    role="alert"
                    className="mx-auto mt-2 w-full max-w-4xl text-sm text-destructive"
                  >
                    {askError}
                  </p>
                )}
              </form>
            )}
            </div>
          ) : (
            <div className="flex flex-1 flex-col items-center justify-center gap-4 p-6 text-center">
              {chatsLoading ? (
                <p className="flex items-center gap-2 text-sm text-muted-foreground">
                  <LoaderCircle className="size-4 animate-spin" />
                  Loading chats…
                </p>
              ) : (
                <>
                  <span className="flex size-12 items-center justify-center rounded-full bg-muted">
                    <MessageSquare className="size-6 text-muted-foreground" />
                  </span>
                  <div className="space-y-1">
                    <h2 className="text-lg font-semibold">No chats yet</h2>
                    <p className="max-w-sm text-sm text-muted-foreground">
                      Create a chat, upload a CSV or Excel file, then ask questions about your
                      data.
                    </p>
                  </div>
                  <Button onClick={handleNew} disabled={creatingChat}>
                    {creatingChat ? 'Creating…' : 'New chat'}
                  </Button>
                </>
              )}
              {deleteError && (
                <p role="alert" className="text-sm text-destructive">
                  {deleteError}
                </p>
              )}
            </div>
          )}
        </SidebarInset>
      </SidebarProvider>
    </TooltipProvider>
  )
}

export default App
