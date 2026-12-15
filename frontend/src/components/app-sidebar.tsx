import { useState } from 'react'
import { Database, LoaderCircle, MessageSquare, Plus, X } from 'lucide-react'

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog'
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupAction,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuAction,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarRail,
} from '@/components/ui/sidebar'
import type { Chat } from '@/types'

type AppSidebarProps = {
  chats: Chat[]
  activeId: number | null
  loading: boolean
  creating: boolean
  deletingId: number | null
  onSelect: (id: number) => void
  onNew: () => void
  onDelete: (id: number) => Promise<boolean>
}

function DeleteChatDialog({
  chat,
  deleting,
  onDelete,
}: {
  chat: Chat
  deleting: boolean
  onDelete: (id: number) => Promise<boolean>
}) {
  const [open, setOpen] = useState(false)

  return (
    <AlertDialog
      open={open}
      onOpenChange={(next) => {
        if (!deleting) setOpen(next)
      }}
    >
      <AlertDialogTrigger asChild>
        <SidebarMenuAction
          showOnHover
          title="Delete chat"
          disabled={deleting}
          className="disabled:pointer-events-none disabled:opacity-50"
        >
          <X />
          <span className="sr-only">Delete chat</span>
        </SidebarMenuAction>
      </AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Delete “{chat.title}”?</AlertDialogTitle>
          <AlertDialogDescription>
            {chat.dataset
              ? 'This removes the chat and drops its uploaded table. This cannot be undone.'
              : 'This removes the chat. This cannot be undone.'}
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel disabled={deleting}>Cancel</AlertDialogCancel>
          <AlertDialogAction
            variant="destructive"
            disabled={deleting}
            onClick={async (event) => {
              // Keep the dialog open until the server confirms the delete.
              event.preventDefault()
              if (await onDelete(chat.id)) setOpen(false)
            }}
          >
            {deleting ? 'Deleting…' : 'Delete'}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}

export function AppSidebar({
  chats,
  activeId,
  loading,
  creating,
  deletingId,
  onSelect,
  onNew,
  onDelete,
}: AppSidebarProps) {
  return (
    <Sidebar collapsible="offcanvas">
      <SidebarHeader>
        <div className="flex items-center gap-2 px-2 py-1.5">
          <span className="flex size-7 items-center justify-center rounded-md bg-primary text-primary-foreground">
            <Database className="size-4" />
          </span>
          <span className="text-sm font-semibold">BI Platform</span>
        </div>
      </SidebarHeader>

      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupLabel>Chats</SidebarGroupLabel>
          <SidebarGroupAction
            onClick={onNew}
            disabled={creating}
            title={creating ? 'Creating chat…' : 'New chat'}
            className="disabled:pointer-events-none disabled:opacity-50"
          >
            {creating ? <LoaderCircle className="animate-spin" /> : <Plus />}
            <span className="sr-only">New chat</span>
          </SidebarGroupAction>
          <SidebarGroupContent>
            <SidebarMenu>
              {loading &&
                Array.from({ length: 3 }, (_, index) => (
                  <SidebarMenuItem key={index} aria-hidden>
                    <div className="flex items-center gap-2 p-2">
                      <div className="size-4 animate-pulse rounded bg-sidebar-accent" />
                      <div className="h-4 flex-1 animate-pulse rounded bg-sidebar-accent" />
                    </div>
                  </SidebarMenuItem>
                ))}

              {!loading && chats.length === 0 && (
                <p className="px-2 py-1.5 text-xs text-sidebar-foreground/60">No chats yet.</p>
              )}

              {!loading &&
                chats.map((chat) => (
                  <SidebarMenuItem key={chat.id}>
                    <SidebarMenuButton
                      isActive={chat.id === activeId}
                      onClick={() => onSelect(chat.id)}
                      tooltip={chat.title}
                    >
                      <MessageSquare />
                      <span>{chat.title}</span>
                    </SidebarMenuButton>
                    <DeleteChatDialog
                      chat={chat}
                      deleting={deletingId === chat.id}
                      onDelete={onDelete}
                    />
                  </SidebarMenuItem>
                ))}
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>

      <SidebarFooter>
        <p className="px-2 py-1 text-xs text-sidebar-foreground/60">
          Chats and files are saved. Questions stay in this browser session.
        </p>
      </SidebarFooter>

      <SidebarRail />
    </Sidebar>
  )
}
