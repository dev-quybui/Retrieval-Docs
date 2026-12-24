"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowDown, FileSearch } from "lucide-react";

import { Button } from "@/components/ui/button";
import { useChat } from "@/hooks/useChat";
import { cn } from "@/lib/utils";

import { ChatInput } from "./ChatInput";
import { MessageList } from "./MessageList";

interface ChatWindowProps {
  sessionId: string | null;
  onSessionCreated: (sessionId: string) => void;
}

const SUGGESTIONS = [
  "Công thức tính Gross Sales là gì?",
  "Sales by Store được định nghĩa như thế nào?",
  // "Những trường dữ liệu nào được dùng cho Sales by Brand?",
  // "Giải thích điều kiện tính toán của Gross Sales Target.",
];

export function ChatWindow({ sessionId, onSessionCreated }: ChatWindowProps) {
  const { messages, isLoading, isStreaming, sendMessage, stop } = useChat({
    sessionId,
    onSessionCreated,
  });
  const scrollRef = useRef<HTMLDivElement>(null);
  const [atBottom, setAtBottom] = useState(true);

  const scrollToBottom = useCallback((behavior: ScrollBehavior = "smooth") => {
    const element = scrollRef.current;
    if (element) {
      element.scrollTo({ top: element.scrollHeight, behavior });
    }
  }, []);

  useEffect(() => {
    if (atBottom) {
      scrollToBottom(isStreaming ? "auto" : "smooth");
    }
  }, [messages, isStreaming, atBottom, scrollToBottom]);

  const handleScroll = () => {
    const element = scrollRef.current;
    if (!element) {
      return;
    }
    const distance = element.scrollHeight - element.scrollTop - element.clientHeight;
    setAtBottom(distance < 80);
  };

  const isEmpty = messages.length === 0 && !isLoading;

  return (
    <div className="relative flex min-h-0 flex-1 flex-col">
      <div ref={scrollRef} onScroll={handleScroll} className="flex-1 overflow-y-auto">
        {isEmpty ? (
          <div className="mx-auto flex h-full w-full max-w-2xl flex-col items-center justify-center px-6 py-12 text-center">
            <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-indigo-100 text-indigo-600 dark:bg-indigo-900/40 dark:text-indigo-300">
              <FileSearch className="h-7 w-7" />
            </div>
            <h2 className="text-xl font-semibold text-slate-800 dark:text-slate-100">
              Hỏi đáp tài liệu nội bộ
            </h2>
            <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
              Upload PDF ở thanh bên, sau đó đặt câu hỏi. Câu trả lời luôn kèm nguồn trích dẫn
              theo trang và mục tài liệu.
            </p>

            <div className="mt-6 grid w-full gap-2 sm:grid-cols-2">
              {SUGGESTIONS.map((suggestion) => (
                <button
                  key={suggestion}
                  type="button"
                  onClick={() => void sendMessage(suggestion)}
                  className="rounded-xl border border-slate-200 bg-white px-4 py-3 text-left text-sm text-slate-600 transition-colors hover:border-indigo-300 hover:bg-indigo-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:border-indigo-700 dark:hover:bg-indigo-950/40"
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <MessageList messages={messages} isLoading={isLoading} isStreaming={isStreaming} />
        )}
      </div>

      {!atBottom && messages.length > 0 && (
        <Button
          size="icon"
          variant="outline"
          onClick={() => scrollToBottom("smooth")}
          className={cn("absolute bottom-28 right-6 z-10 rounded-full shadow-md")}
          aria-label="Cuộn xuống cuối"
        >
          <ArrowDown className="h-4 w-4" />
        </Button>
      )}

      <ChatInput
        onSend={(message) => void sendMessage(message)}
        onStop={stop}
        isStreaming={isStreaming}
      />
    </div>
  );
}
