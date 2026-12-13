import type { AskResult, UploadResult } from '@/api'

export type ChatMessage = {
  id: string
  question: string
  answer: AskResult
}

export type Chat = {
  id: string
  title: string
  dataset: UploadResult | null
  messages: ChatMessage[]
}

export function createChat(): Chat {
  return {
    id: crypto.randomUUID(),
    title: 'New chat',
    dataset: null,
    messages: [],
  }
}
