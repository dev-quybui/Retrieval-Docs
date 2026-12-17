import type { Metadata } from "next";
import type { ReactNode } from "react";

import "./globals.css";
import { Providers } from "./providers";

export const metadata: Metadata = {
  title: "Private-Retrieval-Docs",
  description: "RAG Chatbot cho tài liệu PDF nội bộ với custom embedding.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="vi" suppressHydrationWarning>
      <body className="antialiased">{<Providers>{children}</Providers>}</body>
    </html>
  );
}
