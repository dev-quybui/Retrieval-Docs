"use client";

import { useEffect, useRef, useState } from "react";
import { ArrowUp, Square } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

interface ChatInputProps {
  onSend: (message: string) => void;
  onStop: () => void;
  isStreaming: boolean;
}

export function ChatInput({ onSend, onStop, isStreaming }: ChatInputProps) {
  const [value, setValue] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const textarea = textareaRef.current;
    if (!textarea) {
      return;
    }
    textarea.style.height = "auto";
    textarea.style.height = `${Math.min(textarea.scrollHeight, 200)}px`;
  }, [value]);

  const submit = () => {
    const message = value.trim();
    if (!message || isStreaming) {
      return;
    }
    onSend(message);
    setValue("");
  };

  return (
    <div className="border-t border-slate-200 bg-white px-4 py-3 dark:border-slate-800 dark:bg-slate-950">
      <div className="mx-auto flex w-full max-w-3xl items-end gap-2">
        <Textarea
          ref={textareaRef}
          rows={1}
          value={value}
          onChange={(event) => setValue(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
              event.preventDefault();
              submit();
            }
          }}
          placeholder="Hỏi về nội dung tài liệu... (Enter để gửi, Shift+Enter xuống dòng)"
          aria-label="Nội dung tin nhắn"
          className="max-h-[200px] min-h-[44px]"
        />

        {isStreaming ? (
          <Button
            variant="secondary"
            size="icon"
            onClick={onStop}
            aria-label="Dừng tạo câu trả lời"
            className="h-11 w-11 shrink-0 rounded-xl"
          >
            <Square className="h-4 w-4 fill-current" />
          </Button>
        ) : (
          <Button
            size="icon"
            onClick={submit}
            disabled={!value.trim()}
            aria-label="Gửi tin nhắn"
            className="h-11 w-11 shrink-0 rounded-xl"
          >
            <ArrowUp className="h-4 w-4" />
          </Button>
        )}
      </div>
      <p className="mx-auto mt-2 max-w-3xl text-center text-[11px] text-slate-400">
        Câu trả lời được tạo từ nội dung tài liệu đã upload. Kiểm tra lại nguồn trích dẫn khi cần.
      </p>
    </div>
  );
}
