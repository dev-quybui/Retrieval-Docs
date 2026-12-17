import { Skeleton } from "@/components/ui/skeleton";
import type { Message } from "@/types";

import { MessageBubble } from "./MessageBubble";

interface MessageListProps {
  messages: Message[];
  isLoading: boolean;
  isStreaming: boolean;
}

export function MessageList({ messages, isLoading, isStreaming }: MessageListProps) {
  if (isLoading) {
    return (
      <div className="mx-auto w-full max-w-3xl space-y-6 px-4 py-6">
        <Skeleton className="ml-auto h-12 w-2/3" />
        <Skeleton className="h-24 w-5/6" />
        <Skeleton className="ml-auto h-10 w-1/2" />
      </div>
    );
  }

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 px-4 py-6">
      {messages.map((message, index) => (
        <MessageBubble
          key={message.id}
          message={message}
          isStreaming={isStreaming && index === messages.length - 1}
        />
      ))}
    </div>
  );
}
