"use client";

import { useCallback, useEffect, useState } from "react";
import { Menu, Plus } from "lucide-react";

import { ChatWindow } from "@/components/chat/ChatWindow";
import { Sidebar } from "@/components/sidebar/Sidebar";
import { ThemeToggle } from "@/components/ThemeToggle";
import { Button } from "@/components/ui/button";
import { useUIStore } from "@/lib/store";

export function ChatApp() {
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const sidebarOpen = useUIStore((state) => state.sidebarOpen);
  const toggleSidebar = useUIStore((state) => state.toggleSidebar);
  const closeSidebar = useUIStore((state) => state.closeSidebar);
  const initTheme = useUIStore((state) => state.initTheme);

  useEffect(() => {
    initTheme();
  }, [initTheme]);

  const handleSessionCreated = useCallback(
    (sessionId: string) => {
      setActiveSessionId(sessionId);
      closeSidebar();
    },
    [closeSidebar],
  );

  const handleSelectSession = useCallback(
    (sessionId: string) => {
      setActiveSessionId(sessionId);
      closeSidebar();
    },
    [closeSidebar],
  );

  const handleNewChat = useCallback(() => {
    setActiveSessionId(null);
    closeSidebar();
  }, [closeSidebar]);

  return (
    <div className="flex h-dvh overflow-hidden bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <Sidebar
        open={sidebarOpen}
        activeSessionId={activeSessionId}
        onClose={closeSidebar}
        onSelectSession={handleSelectSession}
        onNewChat={handleNewChat}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 shrink-0 items-center gap-3 border-b border-slate-200 bg-white px-4 dark:border-slate-800 dark:bg-slate-900">
          <Button
            variant="ghost"
            size="icon"
            onClick={toggleSidebar}
            className="lg:hidden"
            aria-label="Mở sidebar"
          >
            <Menu className="h-4 w-4" />
          </Button>

          <div className="min-w-0">
            <h1 className="truncate text-sm font-semibold">Trợ lý tài liệu</h1>
            <p className="truncate text-[11px] text-slate-400">
              Hỏi đáp dựa trên PDF đã upload
            </p>
          </div>

          <div className="ml-auto flex items-center gap-2">
            <ThemeToggle />
            <Button variant="outline" size="sm" onClick={handleNewChat}>
              <Plus className="h-3.5 w-3.5" />
              Chat mới
            </Button>
          </div>
        </header>

        <ChatWindow sessionId={activeSessionId} onSessionCreated={handleSessionCreated} />
      </div>
    </div>
  );
}
