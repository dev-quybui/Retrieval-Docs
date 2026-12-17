"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";

import { api } from "@/lib/api";
import { readSSE } from "@/lib/sse";
import type { Citation, Message } from "@/types";

interface UseChatOptions {
  sessionId: string | null;
  onSessionCreated?: (sessionId: string) => void;
}

interface TokenEvent {
  text: string;
}

interface SessionEvent {
  session_id: string;
}

interface DoneEvent {
  session_id: string;
  message_id: string;
}

export function useChat({ sessionId, onSessionCreated }: UseChatOptions) {
  const queryClient = useQueryClient();
  const [messages, setMessages] = useState<Message[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const abortRef = useRef<AbortController | null>(null);
  const sessionIdRef = useRef<string | null>(sessionId);
  const skipLoadRef = useRef<string | null>(null);

  useEffect(() => {
    sessionIdRef.current = sessionId;
    if (!sessionId) {
      setMessages([]);
      return;
    }
    if (skipLoadRef.current === sessionId) {
      skipLoadRef.current = null;
      return;
    }

    let cancelled = false;
    setIsLoading(true);
    api
      .listMessages(sessionId)
      .then((data) => {
        if (!cancelled) {
          setMessages(data);
        }
      })
      .catch((err: Error) => {
        if (!cancelled) {
          toast.error(err.message);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setIsLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [sessionId]);

  useEffect(() => {
    return () => abortRef.current?.abort();
  }, []);

  const sendMessage = useCallback(
    async (text: string) => {
      const content = text.trim();
      if (!content || isStreaming) {
        return;
      }

      setError(null);

      let activeSessionId = sessionIdRef.current;
      if (!activeSessionId) {
        try {
          const session = await api.createSession();
          activeSessionId = session.id;
          sessionIdRef.current = session.id;
          skipLoadRef.current = session.id;
          onSessionCreated?.(session.id);
        } catch (err) {
          const message = err instanceof Error ? err.message : "Không tạo được session";
          setError(message);
          toast.error(message);
          return;
        }
      }

      const now = new Date().toISOString();
      const assistantId = `assistant-${Date.now()}`;
      setMessages((current) => [
        ...current,
        {
          id: `user-${Date.now()}`,
          session_id: activeSessionId,
          role: "user",
          content,
          citations: [],
          created_at: now,
        },
        {
          id: assistantId,
          session_id: activeSessionId,
          role: "assistant",
          content: "",
          citations: [],
          created_at: now,
        },
      ]);

      setIsStreaming(true);
      const controller = new AbortController();
      abortRef.current = controller;

      try {
        const response = await api.chat(
          { session_id: activeSessionId, message: content },
          controller.signal,
        );
        if (!response.ok || !response.body) {
          throw new Error(`Không gửi được tin nhắn (${response.status})`);
        }

        await readSSE(response.body, (event, data) => {
          if (event === "token") {
            const token = data as TokenEvent;
            setMessages((current) =>
              current.map((message) =>
                message.id === assistantId
                  ? { ...message, content: message.content + token.text }
                  : message,
              ),
            );
          } else if (event === "citations") {
            setMessages((current) =>
              current.map((message) =>
                message.id === assistantId
                  ? { ...message, citations: data as Citation[] }
                  : message,
              ),
            );
          } else if (event === "session") {
            const session = data as SessionEvent;
            sessionIdRef.current = session.session_id;
          } else if (event === "error") {
            const payload = data as { message?: string };
            toast.error(payload.message ?? "Lỗi khi tạo câu trả lời");
          } else if (event === "done") {
            const done = data as DoneEvent;
            setMessages((current) =>
              current.map((message) =>
                message.id === assistantId ? { ...message, id: done.message_id } : message,
              ),
            );
          }
        });
      } catch (err) {
        if (err instanceof Error && err.name === "AbortError") {
          toast.info("Đã dừng tạo câu trả lời");
        } else {
          const message = err instanceof Error ? err.message : "Có lỗi xảy ra";
          setError(message);
          toast.error(message);
        }
      } finally {
        setIsStreaming(false);
        abortRef.current = null;
        await queryClient.invalidateQueries({ queryKey: ["sessions"] });
      }
    },
    [isStreaming, onSessionCreated, queryClient],
  );

  const stop = useCallback(() => {
    abortRef.current?.abort();
  }, []);

  return { messages, isLoading, isStreaming, error, sendMessage, stop };
}
