import type { AskResult, ChatRecord } from '@/api'

export type ChatMessage = {
  id: string
  question: string
  answer: AskResult
}

export type Chat = ChatRecord & { messages: ChatMessage[] }

export function toChat(record: ChatRecord): Chat {
  return { ...record, messages: [] }
}
