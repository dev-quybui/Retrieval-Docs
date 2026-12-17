import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, renderHook, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { useChat } from "./useChat";

const encoder = new TextEncoder();

function makeSSEResponse(events: string[]): Response {
  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      for (const event of events) {
        controller.enqueue(encoder.encode(event));
      }
      controller.close();
    },
  });
  return new Response(stream, {
    status: 200,
    headers: { "Content-Type": "text/event-stream" },
  });
}

const sseEvents = [
  'event: citations\ndata: [{"index":1,"chunk_id":"c1","document_id":"d1","filename":"sample.pdf","page_number":1,"section":"3. Công thức","score":0.42,"content":"SUM(...)"}]\n\n',
  'event: token\ndata: {"text":"Gross Sales "}\n\n',
  'event: token\ndata: {"text":"được tính bằng SUM."}\n\n',
  'event: done\ndata: {"session_id":"session-1","message_id":"assistant-message-1"}\n\n',
];

function wrapper({ children }: { children: ReactNode }) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}

describe("useChat", () => {
  beforeEach(() => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith("/sessions")) {
          return new Response(
            JSON.stringify({
              id: "session-1",
              title: "Cuộc trò chuyện mới",
              created_at: "2026-01-01T00:00:00Z",
              updated_at: "2026-01-01T00:00:00Z",
            }),
            { status: 201, headers: { "Content-Type": "application/json" } },
          );
        }
        if (url.endsWith("/chat")) {
          return makeSSEResponse(sseEvents);
        }
        return new Response("not found", { status: 404 });
      }),
    );
  });

  it("streams tokens, citations and creates a session", async () => {
    const onSessionCreated = vi.fn();
    const { result } = renderHook(
      () => useChat({ sessionId: null, onSessionCreated }),
      { wrapper },
    );

    await act(async () => {
      await result.current.sendMessage("Công thức Gross Sales?");
    });

    await waitFor(() => expect(result.current.isStreaming).toBe(false));

    expect(onSessionCreated).toHaveBeenCalledWith("session-1");
    expect(result.current.messages).toHaveLength(2);
    expect(result.current.messages[0].role).toBe("user");
    expect(result.current.messages[1].content).toBe("Gross Sales được tính bằng SUM.");
    expect(result.current.messages[1].citations).toHaveLength(1);
    expect(result.current.messages[1].id).toBe("assistant-message-1");
  });
});
