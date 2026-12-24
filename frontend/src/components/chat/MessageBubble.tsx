"use client";

import { useState } from "react";
import { Bot, Check, Copy, User } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { toast } from "sonner";

import { cn } from "@/lib/utils";
import type { Message } from "@/types";

import { CitationCard } from "./CitationCard";
import { TypingIndicator } from "./TypingIndicator";

interface MessageBubbleProps {
  message: Message;
  isStreaming?: boolean;
}

export function MessageBubble({ message, isStreaming = false }: MessageBubbleProps) {
  const [copied, setCopied] = useState(false);
  const isUser = message.role === "user";

  const copyContent = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      toast.success("Đã copy nội dung");
      setTimeout(() => setCopied(false), 1500);
    } catch {
      toast.error("Không copy được");
    }
  };

  return (
    <div className={cn("flex w-full gap-3", isUser ? "justify-end" : "justify-start")}>
      {!isUser && (
        <div className="mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-indigo-100 text-indigo-700 dark:bg-indigo-900/50 dark:text-indigo-300">
          <Bot className="h-4 w-4" />
        </div>
      )}

      <div className={cn("flex max-w-[85%] flex-col gap-2", isUser && "items-end")}>
        <div
          className={cn(
            "rounded-2xl px-4 py-2.5 text-sm leading-relaxed",
            isUser
              ? "rounded-br-sm bg-indigo-600 text-white"
              : "rounded-bl-sm border border-slate-200 bg-white text-slate-800 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100",
          )}
        >
          {isUser ? (
            <p className="whitespace-pre-wrap">{message.content}</p>
          ) : message.content ? (
            <div className="prose prose-sm max-w-none dark:prose-invert prose-p:my-1.5 prose-pre:my-2 prose-pre:bg-slate-900 prose-pre:text-slate-100 prose-headings:font-bold prose-headings:uppercase prose-headings:tracking-wide">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  a: ({ ...props }) => (
                    <a {...props} target="_blank" rel="noreferrer noopener" />
                  ),
                }}
              >
                {message.content}
              </ReactMarkdown>
            </div>
          ) : isStreaming ? (
            <TypingIndicator />
          ) : (
            <p className="text-slate-400">(Không có nội dung)</p>
          )}
        </div>

        {message.citations.length > 0 && (
          <div className="w-full space-y-1.5">
            <p className="text-[11px] font-medium uppercase tracking-wide text-slate-400">
              Nguồn trích dẫn
            </p>
            {message.citations.map((citation) => (
              <CitationCard key={`${citation.chunk_id}-${citation.index}`} citation={citation} />
            ))}
          </div>
        )}

        {!isUser && message.content && (
          <button
            type="button"
            onClick={copyContent}
            className="inline-flex items-center gap-1 self-start text-[11px] text-slate-400 hover:text-slate-600 dark:hover:text-slate-300"
          >
            {copied ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
            {copied ? "Đã copy" : "Copy"}
          </button>
        )}
      </div>

      {isUser && (
        <div className="mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-200 text-slate-600 dark:bg-slate-700 dark:text-slate-200">
          <User className="h-4 w-4" />
        </div>
      )}
    </div>
  );
}
