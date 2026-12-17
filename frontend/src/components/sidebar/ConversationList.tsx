"use client";

import { MessageSquare, Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useSessions } from "@/hooks/useSessions";
import { cn, formatDate } from "@/lib/utils";

interface ConversationListProps {
  activeSessionId: string | null;
  onSelectSession: (sessionId: string) => void;
  onNewChat: () => void;
}

export function ConversationList({
  activeSessionId,
  onSelectSession,
  onNewChat,
}: ConversationListProps) {
  const { sessions, isLoading, remove } = useSessions();

  const handleDelete = (sessionId: string) => {
    if (!window.confirm("Xóa cuộc trò chuyện này?")) {
      return;
    }
    remove.mutate(sessionId, {
      onSuccess: () => {
        toast.success("Đã xóa cuộc trò chuyện");
        if (sessionId === activeSessionId) {
          onNewChat();
        }
      },
      onError: (error) => toast.error(error.message),
    });
  };

  return (
    <section>
      <div className="mb-2 flex items-center justify-between px-1">
        <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-400">
          Cuộc trò chuyện
        </h2>
        <Button variant="ghost" size="sm" onClick={onNewChat} className="h-7 px-2">
          <Plus className="h-3.5 w-3.5" />
          Mới
        </Button>
      </div>

      {isLoading ? (
        <div className="space-y-2 px-1">
          <Skeleton className="h-9 w-full" />
          <Skeleton className="h-9 w-4/5" />
        </div>
      ) : sessions.length === 0 ? (
        <p className="px-2 py-3 text-xs text-slate-400">Chưa có cuộc trò chuyện nào.</p>
      ) : (
        <ul className="space-y-1">
          {sessions.map((session) => (
            <li key={session.id}>
              <div
                role="button"
                tabIndex={0}
                onClick={() => onSelectSession(session.id)}
                onKeyDown={(event) => {
                  if (event.key === "Enter" || event.key === " ") {
                    onSelectSession(session.id);
                  }
                }}
                className={cn(
                  "group flex cursor-pointer items-center gap-2 rounded-lg px-2 py-2 text-sm transition-colors",
                  session.id === activeSessionId
                    ? "bg-indigo-50 text-indigo-700 dark:bg-indigo-950/50 dark:text-indigo-200"
                    : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800",
                )}
              >
                <MessageSquare className="h-4 w-4 shrink-0 opacity-70" />
                <div className="min-w-0 flex-1">
                  <p className="truncate font-medium">{session.title}</p>
                  <p className="truncate text-[11px] text-slate-400">
                    {formatDate(session.updated_at)}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={(event) => {
                    event.stopPropagation();
                    handleDelete(session.id);
                  }}
                  aria-label="Xóa cuộc trò chuyện"
                  className="rounded p-1 text-slate-400 opacity-0 transition hover:bg-rose-100 hover:text-rose-600 group-hover:opacity-100 dark:hover:bg-rose-900/40"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
