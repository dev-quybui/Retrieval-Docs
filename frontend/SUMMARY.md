# Frontend — Private-Retrieval-Docs

Tài liệu tóm tắt riêng cho thư mục `frontend/`. Đọc file này là đủ nắm cấu trúc UI, luồng chat SSE,
quản lý tài liệu, session, state, styling, cấu hình, test và cách chạy frontend.

- Tổng quan monorepo: [../SUMMARY.md](../SUMMARY.md)
- Tóm tắt backend: [../backend/SUMMARY.md](../backend/SUMMARY.md)
- Hướng dẫn gốc: [../README.md](../README.md)

---

## 1. Vai trò & công nghệ

Frontend là **Next.js 14 App Router** (TypeScript, React 18) cho chatbot RAG:

- Chat streaming với backend qua `POST /api/chat` (SSE đọc từ `fetch` stream).
- Hiển thị câu trả lời markdown + **citation card** có thể mở rộng (file, trang, mục, điểm tương đồng,
  nội dung chunk).
- Sidebar quản lý cuộc trò chuyện và tài liệu: upload PDF kéo-thả (progress bar), trạng thái xử lý,
  xóa tài liệu; polling khi tài liệu đang xử lý.
- Dark mode, responsive (sidebar overlay trên mobile), toast (sonner), skeleton loading, gợi ý câu hỏi.

| Thành phần | Thư viện |
| --- | --- |
| Framework | `next@14.2.35` (App Router), `react@^18.3.1`, `react-dom@^18.3.1` |
| Ngôn ngữ | TypeScript `^5.6.2` (strict), path alias `@/*` → `./src/*` |
| Data fetching | `@tanstack/react-query@^5.59.0` |
| Global UI state | `zustand@^4.5.5` |
| Styling | Tailwind CSS `^3.4.13`, `@tailwindcss/typography`, `clsx`, `tailwind-merge` |
| Markdown | `react-markdown@^9.0.1`, `remark-gfm@^4.0.0` |
| Icons | `lucide-react@^0.451.0` |
| Toast | `sonner@^1.5.0` |
| Test | `vitest@^2.1.2`, `@testing-library/react`, `@testing-library/jest-dom`, jsdom |
| Lint | `eslint@^8.57.1`, `eslint-config-next@14.2.35` |

---

## 2. Cây thư mục

```text
frontend/
├── src/
│   ├── app/
│   │   ├── layout.tsx          # RootLayout: metadata, lang="vi", Providers
│   │   ├── page.tsx            # HomePage → <ChatApp />
│   │   ├── providers.tsx       # QueryClientProvider + Toaster (theme-aware)
│   │   └── globals.css         # Tailwind directives + scrollbar styling
│   ├── components/
│   │   ├── ChatApp.tsx         # Layout chính, activeSessionId, header, sidebar toggle
│   │   ├── ThemeToggle.tsx     # Nút chuyển light/dark
│   │   ├── chat/
│   │   │   ├── ChatWindow.tsx      # useChat, empty state + suggestions, auto-scroll
│   │   │   ├── MessageList.tsx     # Skeleton khi loading, render bubbles
│   │   │   ├── MessageBubble.tsx   # Markdown, copy, citations, typing
│   │   │   ├── ChatInput.tsx       # Textarea autosize, Enter/Shift+Enter, stop
│   │   │   ├── CitationCard.tsx    # Collapsible citation
│   │   │   └── TypingIndicator.tsx # 3 chấm bounce
│   │   ├── sidebar/
│   │   │   ├── Sidebar.tsx          # Aside + overlay mobile, brand
│   │   │   ├── ConversationList.tsx # Danh sách session, tạo/xóa/chọn
│   │   │   └── DocumentManager.tsx  # Drag-drop upload, progress, status, xóa
│   │   └── ui/
│   │       ├── button.tsx      # Button (variant/size, forwardRef)
│   │       ├── textarea.tsx    # Textarea (forwardRef)
│   │       ├── badge.tsx       # Badge span
│   │       └── skeleton.tsx    # Skeleton pulse
│   ├── hooks/
│   │   ├── useChat.ts          # Session creation + optimistic messages + SSE
│   │   ├── useDocuments.ts     # Query list + polling + upload/delete mutations
│   │   ├── useSessions.ts      # Query list + create/delete mutations
│   │   └── useChat.test.tsx    # Vitest test cho useChat
│   ├── lib/
│   │   ├── api.ts              # API client fetch + XHR upload progress
│   │   ├── sse.ts              # Parser SSE từ ReadableStream
│   │   ├── store.ts            # Zustand: sidebarOpen, theme, initTheme
│   │   └── utils.ts            # cn, formatDate, formatScore, status maps
│   ├── types/index.ts          # Types cho API/UI
│   └── test/setup.ts           # jest-dom, cleanup, restoreAllMocks
├── package.json
├── package-lock.json           # npm lock
├── pnpm-lock.yaml              # pnpm lock (run_frontend.sh ưu tiên pnpm nếu có)
├── pnpm-workspace.yaml
├── tsconfig.json
├── next.config.mjs
├── tailwind.config.ts
├── postcss.config.mjs
├── vitest.config.ts
├── .eslintrc.json
├── next-env.d.ts
├── .env.example
├── .env.local                  # local, gitignored
├── Dockerfile
└── .dockerignore
```

---

## 3. App Router (`src/app/`)

- **`layout.tsx`**: export `metadata` (title `Private-Retrieval-Docs`, description RAG PDF nội bộ);
  render `<html lang="vi" suppressHydrationWarning>` → `<body>` bọc `<Providers>{children}</Providers>`,
  import `globals.css`.
- **`page.tsx`**: server component đơn giản trả `<ChatApp />`.
- **`providers.tsx`** (`"use client"`):
  - Tạo `QueryClient` ổn định bằng `useState` với defaults: `staleTime: 10_000`, `retry: 1`,
    `refetchOnWindowFocus: false`.
  - Lấy `theme` từ Zustand store; render `QueryClientProvider` + `Toaster` (sonner, `richColors`,
    `closeButton`, `position="top-right"`, `theme={theme}`).
- **`globals.css`**: `@tailwind base/components/utilities`; `html, body { height: 100% }`;
  scrollbar mảnh với màu light/dark (`.dark` selector).

---

## 4. Component & luồng UI

### `ChatApp` (`components/ChatApp.tsx`, client)

- State cục bộ `activeSessionId: string | null` — không lưu vào store.
- Lấy từ Zustand: `sidebarOpen`, `toggleSidebar`, `closeSidebar`, `initTheme`.
- `useEffect` gọi `initTheme()` một lần (đọc `localStorage` / `prefers-color-scheme`).
- Callbacks:
  - `handleSessionCreated(id)`: set active + đóng sidebar (mobile).
  - `handleSelectSession(id)`: set active + đóng sidebar.
  - `handleNewChat()`: set `null` + đóng sidebar.
- Layout: `flex h-dvh overflow-hidden` nền `slate-50` / dark `slate-950`.
  - `<Sidebar>` bên trái.
  - Cột phải: header (nút menu mobile, tiêu đề "Trợ lý tài liệu", subtitle, `ThemeToggle`, nút
    "Chat mới") + `<ChatWindow sessionId={activeSessionId} onSessionCreated={...} />`.

### `chat/ChatWindow` (client)

- Dùng `useChat({ sessionId, onSessionCreated })` → `messages, isLoading, isStreaming, sendMessage, stop`.
- `SUGGESTIONS`: 4 câu hỏi gợi ý (Gross Sales, Sales by Store, Sales by Brand, Gross Sales Target).
  Click gợi ý → `sendMessage(suggestion)`.
- Auto-scroll: `scrollRef` trên vùng cuộn; `atBottom` state cập nhật qua `handleScroll`
  (khoảng cách < 80px). Khi `atBottom`, cuộn xuống cuối mỗi khi messages/streaming thay đổi
  (`behavior: isStreaming ? "auto" : "smooth"`).
- Empty state (`messages.length === 0 && !isLoading`): icon `FileSearch`, tiêu đề "Hỏi đáp tài liệu nội bộ",
  mô tả, grid 4 suggestion buttons.
- Có messages → `<MessageList messages isLoading isStreaming />`.
- Nút "cuộn xuống cuối" nổi (`bottom-28 right-6`) hiện khi `!atBottom && messages.length > 0`.
- `<ChatInput onSend={(m) => void sendMessage(m)} onStop={stop} isStreaming={isStreaming} />`.

### `chat/MessageList`

- `isLoading` → hiển thị 3 `Skeleton` (bong bóng user, assistant, user).
- Ngược lại render danh sách `MessageBubble`, `key=message.id`; truyền
  `isStreaming={isStreaming && index === messages.length - 1}` để chỉ bubble cuối hiện typing.

### `chat/MessageBubble` (client)

- Phân biệt `role === "user"` (căn phải, bong bóng indigo, icon `User`) vs assistant (căn trái, icon `Bot`,
  border trắng/slate).
- User: `<p className="whitespace-pre-wrap">`.
- Assistant: `ReactMarkdown` + `remarkGfm` trong `prose prose-sm dark:prose-invert`; link mở tab mới
  (`target="_blank" rel="noreferrer noopener"`). Nếu chưa có content và đang stream → `TypingIndicator`;
  nếu rỗng hẳn → "(Không có nội dung)".
- Citations: nếu `message.citations.length > 0` → tiêu đề "Nguồn trích dẫn" + map `CitationCard`
  (`key={`${chunk_id}-${index}`}`).
- Nút Copy cho assistant khi có content: dùng `navigator.clipboard.writeText`, toast thành công/lỗi,
  đổi icon/check + "Đã copy" trong 1.5s.

### `chat/ChatInput` (client)

- `Textarea` tự giãn chiều cao (`height: auto` → `min(scrollHeight, 200px)`), `rows=1`,
  `max-h-[200px]`.
- Enter (không Shift, không IME composing) → submit; Shift+Enter xuống dòng.
- Disabled gửi khi rỗng hoặc đang stream; khi `isStreaming` hiện nút Stop (icon `Square`) gọi `onStop`,
  ngược lại nút gửi (icon `ArrowUp`).
- Dòng ghi chú nhắc kiểm tra nguồn trích dẫn.

### `chat/CitationCard` (client)

- Header button hiển thị: badge số thứ tự `index`, icon file, `filename`, `trang {page_number}`, chevron
  xoay khi mở.
- Mở rộng: `{section} · điểm tương đồng {formatScore(score)}` + nội dung chunk `whitespace-pre-wrap`.
- State `open` cục bộ, mặc định đóng.

### `chat/TypingIndicator`

- 3 chấm tròn animate-bounce với `animation-delay` lệch nhau, `aria-label="Đang trả lời"`.

### `sidebar/Sidebar` (client)

- Nhận `open, activeSessionId, onClose, onSelectSession, onNewChat`.
- Mobile: overlay `fixed inset-0 z-30 bg-black/40` khi `open` (click để đóng).
- `<aside>` cố định trái trên mobile (`fixed inset-y-0 left-0 z-40 w-80`), `lg:static lg:translate-x-0`;
  trượt vào/ra bằng `open ? "translate-x-0" : "-translate-x-full"`.
- Header sidebar: logo `BookOpen`, tên "Private-Retrieval-Docs", subtitle "RAG nội bộ không embedding AI",
  nút đóng (chỉ mobile).
- Body scroll: `<ConversationList>` + `<DocumentManager>`.

### `sidebar/ConversationList` (client)

- `useSessions()` → `sessions, isLoading, remove`.
- Nút "Mới" gọi `onNewChat`. Loading → 2 Skeleton. Rỗng → thông báo.
- Mỗi session: click chọn (`role="button"`, hỗ trợ Enter/Space), hiển thị icon, `title`, `formatDate(updated_at)`;
  session active được highlight indigo.
- Nút xóa (hiện khi hover, `stopPropagation`): confirm bằng `window.confirm`, gọi `remove.mutate`,
  toast; nếu xóa session đang active → `onNewChat()`.

### `sidebar/DocumentManager` (client)

- `useDocuments()` → `documents, isLoading, upload, remove, progress`.
- Vùng drag-drop click được: `onDragOver`/`onDragLeave`/`onDrop`, input file ẩn
  (`accept=".pdf,application/pdf"`).
- `handleFile`: validate đuôi `.pdf` hoặc MIME `application/pdf` → toast lỗi nếu không phải; gọi
  `upload.mutate(file)` với toast success/error.
- Khi `upload.isPending`: thanh progress `%` dùng `progress` từ XHR.
- Loading (query) → 2 Skeleton; rỗng → "Chưa có tài liệu nào được upload."
- Mỗi document: icon đỏ, `filename`, `Badge` trạng thái dùng `DOCUMENT_STATUS_CLASS` +
  `DOCUMENT_STATUS_LABEL`; trạng thái đang xử lý (`uploaded`, `extracting`, `embedding`) có icon
  `Loader2` spin; `ready` hiện `{chunk_count} chunks`; `error` hiện `error_message` (line-clamp-2).
- Nút xóa (hover): confirm, `remove.mutate`, toast.

### `ThemeToggle` & `ui/*`

- `ThemeToggle`: lấy `theme` + `toggleTheme` từ store, icon Moon/Sun, aria-label "Chuyển dark mode".
- `button.tsx`: `Button` forwardRef, props `variant` (`default | secondary | outline | ghost | destructive`)
  và `size` (`sm | md | icon`), mặc định `type="button"`, merge class bằng `cn`.
- `textarea.tsx`: `Textarea` forwardRef style focus ring/indigo, dark variants.
- `badge.tsx`: span `inline-flex rounded-full px-2 py-0.5 text-[11px]`.
- `skeleton.tsx`: div `animate-pulse rounded-md bg-slate-200 dark:bg-slate-800`.

---

## 5. Hooks (`src/hooks/`)

### `useChat({ sessionId, onSessionCreated })` — quan trọng nhất

State: `messages`, `isLoading`, `isStreaming`, `error`; refs: `abortRef`, `sessionIdRef`,
`skipLoadRef`.

- **Load lịch sử**: `useEffect` theo `sessionId`:
  - Cập nhật `sessionIdRef.current`.
  - `null` → clear messages.
  - Nếu `skipLoadRef.current === sessionId` (vừa tạo session mới và đã có optimistic messages) → bỏ qua
    load, reset ref.
  - Ngược lại gọi `api.listMessages(sessionId)` → `setMessages`; lỗi → toast; finally `setIsLoading(false)`.
  - Có cờ `cancelled` dọn race condition.
- **Cleanup**: abort controller khi unmount.
- **`sendMessage(text)`**:
  1. Trim; bỏ qua nếu rỗng hoặc đang stream.
  2. Nếu chưa có `sessionId`: `api.createSession()` → lưu `sessionId`, set `skipLoadRef`, gọi
     `onSessionCreated(session.id)`. Lỗi → set error + toast, return.
  3. Thêm optimistic 2 message: user (`user-<ts>`) và assistant rỗng (`assistant-<ts>`), cùng `created_at`.
  4. `setIsStreaming(true)`, tạo `AbortController`, gọi `api.chat({ session_id, message }, signal)`.
  5. Nếu response không ok/body → throw lỗi có status.
  6. `readSSE(response.body, handler)` xử lý event:
     - `token`: cộng `text` vào message assistant khớp `assistantId`.
     - `citations`: gán `citations` cho message assistant.
     - `session`: cập nhật `sessionIdRef.current` và (nếu cần) có thể dùng session_id backend trả.
     - `error`: toast lỗi message.
     - `done`: đổi `id` message assistant thành `message_id` thật từ backend.
  7. Catch: `AbortError` → toast "Đã dừng tạo câu trả lời"; lỗi khác → set error + toast.
  8. Finally: `setIsStreaming(false)`, clear abortRef, **invalidate query `["sessions"]`** để sidebar
     cập nhật title/thời gian.
- **`stop()`**: `abortRef.current?.abort()`.
- Trả về `{ messages, isLoading, isStreaming, error, sendMessage, stop }`.

Lưu ý: `messages` là state cục bộ của hook, không cache trong React Query; khi đổi session sẽ load lại từ
API. Session mới được tạo trước khi gửi chat (2 request tuần tự: tạo session → chat).

### `useDocuments()`

- `useQuery(["documents"])` gọi `api.listDocuments`; `refetchInterval`:
  - Nếu có document với status trong `{"uploaded", "extracting", "embedding"}` → poll mỗi **1500ms**;
  - Ngược lại `false`.
- `upload = useMutation(file => uploadDocument(file, setProgress))`; reset progress khi mutate/success/error;
  success → invalidate `["documents"]`.
- `remove = useMutation(api.deleteDocument)`; success → invalidate `["documents"]`.
- Trả `{ documents, isLoading, upload, remove, progress }`.

### `useSessions()`

- `useQuery(["sessions"])` gọi `api.listSessions`.
- `create` mutation gọi `api.createSession()` (hiện không dùng trong UI, `useChat` tạo session trực tiếp).
- `remove` mutation gọi `api.deleteSession`; success invalidate `["sessions"]`.
- Trả `{ sessions, isLoading, create, remove }`.

---

## 6. Lib (`src/lib/`)

### `api.ts`

- `API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api"`.
- `API_KEY = process.env.NEXT_PUBLIC_API_KEY`; nếu có thì thêm header `X-API-Key` qua `authHeaders()`.
- `request<T>(path, init)`:
  - `fetch(`${API_URL}${path}`, ...)`; tự thêm `Content-Type: application/json` trừ khi body là `FormData`.
  - Non-OK: cố parse JSON `{detail}` → throw `Error(detail)`; fallback `Request failed (status)`.
  - `204` → `undefined`; ngược lại parse JSON.
- `api`:
  - `health()` → `/health`
  - `listDocuments()` → `/documents`
  - `deleteDocument(id)` → `DELETE /documents/{id}`
  - `listSessions()` → `/sessions`
  - `createSession(title?)` → `POST /sessions` body `{title}`
  - `deleteSession(id)` → `DELETE /sessions/{id}`
  - `listMessages(sessionId)` → `/sessions/{id}/messages`
  - `chat(payload, signal?)` → `POST /chat`, trả về `Response` (không parse) để hook đọc stream; có signal
    để abort.
- `uploadDocument(file, onProgress)`:
  - Dùng `XMLHttpRequest` + `FormData` (field `file`) để có upload progress.
  - `xhr.upload.onprogress` → `onProgress(round(loaded/total*100))`.
  - `onload`: 2xx → resolve JSON `DocumentItem`; lỗi → reject `detail` hoặc "Upload thất bại".
  - `onerror` → reject "Không kết nối được backend".
  - Thêm `X-API-Key` nếu có `API_KEY`.

### `sse.ts`

- `readSSE(body: ReadableStream<Uint8Array>, onEvent: (event, data) => void)`:
  - Đọc stream bằng `getReader()` + `TextDecoder({stream: true})`.
  - Chuẩn hóa `\r\n` → `\n`; tách block theo `\n\n`.
  - Mỗi block: dòng `event:` → tên event (mặc định `message`); các dòng `data:` nối bằng `\n`;
    parse JSON (nếu fail trả raw string). Gọi `onEvent(event, parsed)`.
  - Xử lý block còn sót khi stream kết thúc.

### `store.ts` (Zustand)

- `useUIStore` state: `sidebarOpen: false`, `theme: "light"`.
- Actions:
  - `toggleSidebar()`, `closeSidebar()`.
  - `initTheme()`: đọc `localStorage.theme`; nếu chưa có dùng `window.matchMedia("(prefers-color-scheme: dark)")`;
    toggle class `dark` trên `<html>`, set state.
  - `toggleTheme()`: đảo light/dark, `applyTheme` (toggle class + lưu `localStorage.theme`), set state.

### `utils.ts`

- `cn(...inputs)`: `twMerge(clsx(inputs))` để merge class Tailwind.
- `formatDate(value)`: `Intl.DateTimeFormat("vi-VN", { dateStyle: "short", timeStyle: "short" })`.
- `formatScore(score)`: `Math.round(score * 100) + "%"`.
- `DOCUMENT_STATUS_LABEL`: `uploaded → "Đang chờ"`, `extracting → "Đang extract"`,
  `embedding → "Đang embedding"`, `ready → "Sẵn sàng"`, `error → "Lỗi"`.
- `DOCUMENT_STATUS_CLASS`: class Tailwind màu tương ứng (slate / amber / sky / emerald / rose; có dark variants).

---

## 7. Types (`src/types/index.ts`)

- `DocumentStatus = "uploaded" | "extracting" | "embedding" | "ready" | "error"`.
- `DocumentItem`: `id`, `filename`, `status`, `error_message: string | null`, `chunk_count`, `metadata`,
  `uploaded_at`.
- `Citation`: `index`, `chunk_id`, `document_id`, `filename`, `page_number`, `section`, `score`, `content`.
- `Message`: `id`, `session_id`, `role: "user" | "assistant"`, `content`, `citations`, `created_at`.
- `Session`: `id`, `title`, `created_at`, `updated_at`.
- `ChatRequest`: `session_id?: string | null`, `message`, `top_k?`.
- `HealthResponse`: `status`, `app`, `version`, `documents`, `chunks`.

---

## 8. Styling & responsive

- Tailwind `darkMode: "class"`; `content: ["./src/**/*.{ts,tsx}"]`; plugin `@tailwindcss/typography`;
  font family sans dùng system stack.
- Palette chính: slate (background/border/text), indigo (primary/accent), rose (delete/error),
  emerald/amber/sky (status).
- Breakpoint `lg`: sidebar trở thành cột tĩnh (`lg:static`), overlay và nút đóng ẩn.
- Chiều cao app `h-dvh`; vùng chat cuộn riêng (`overflow-y-auto`), input cố định phía dưới.
- Dark mode áp lên toàn bộ component bằng class `dark:` (nền `slate-950`, card `slate-900`, border
  `slate-700/800`).

---

## 9. Cấu hình & env

- `.env.example` / `.env.local`:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000/api
# Chỉ cần nếu backend bật API_KEY
NEXT_PUBLIC_API_KEY=
```

- `NEXT_PUBLIC_*` được nhúng vào bundle client → API key client-side chỉ là lớp bảo vệ nhẹ, không phải
  secret thực sự.
- `next.config.mjs`: `reactStrictMode: true`.
- `tsconfig.json`: strict, `noEmit`, `moduleResolution: "bundler"`, JSX preserve, plugin Next,
  `paths: { "@/*": ["./src/*"] }`, incremental.
- `tailwind.config.ts` / `postcss.config.mjs`: Tailwind + autoprefixer + typography plugin.
- `.eslintrc.json`: `extends: ["next/core-web-vitals"]`.
- `vitest.config.ts`: plugin React; `environment: "jsdom"`; `setupFiles: ["./src/test/setup.ts"]`;
  `globals: true`; alias `@` → `src`.

---

## 10. Testing (`vitest`)

- `src/test/setup.ts`: import `@testing-library/jest-dom/vitest`; sau mỗi test `cleanup()` và
  `vi.restoreAllMocks()`.
- `src/hooks/useChat.test.tsx` (1 test):
  - Mock global `fetch`:
    - URL kết thúc `/sessions` → trả session `session-1` status 201.
    - URL kết thúc `/chat` → trả `Response` với `ReadableStream` chứa các SSE event: `citations`,
      2 `token`, `done`.
  - Render hook bọc `QueryClientProvider`.
  - Gọi `sendMessage("Công thức Gross Sales?")`.
  - Assert: `onSessionCreated` được gọi với `session-1`; có 2 message (user + assistant); nội dung
    assistant nối token đúng "Gross Sales được tính bằng SUM."; có 1 citation; id assistant đổi thành
    `assistant-message-1`; `isStreaming` trở lại false.
- Chạy:

```bash
cd frontend
pnpm test -- --run        # hoặc: npm test -- --run
pnpm run typecheck        # tsc --noEmit
pnpm run lint             # next lint
pnpm run build            # next build
```

---

## 11. Chạy & build

### Scripts (`package.json`)

| Script | Lệnh |
| --- | --- |
| `dev` | `next dev` |
| `build` | `next build` |
| `start` | `next start` |
| `lint` | `next lint` |
| `typecheck` | `tsc --noEmit` |
| `test` | `vitest` |

### Chạy local

```bash
cd frontend
pnpm install              # hoặc npm install
cp .env.example .env.local
pnpm run dev              # http://localhost:3000
```

Hoặc từ root: `./scripts/run_frontend.sh` / `make frontend`.

- `scripts/run_frontend.sh`:
  - Tự cài deps nếu chưa có `node_modules`: ưu tiên `pnpm install` khi có `pnpm-lock.yaml` + `pnpm`,
    ngược lại `npm install`.
  - Tự copy `.env.example` → `.env.local` nếu chưa có.
  - Chạy `exec ./node_modules/.bin/next dev --port "$PORT"`, `PORT=FRONTEND_PORT` (mặc định 3000).

Frontend gọi backend tại `NEXT_PUBLIC_API_URL` (mặc định `http://localhost:8000/api`). CORS backend
mặc định chỉ cho `http://localhost:3000` — nếu đổi port frontend phải cập nhật cả `CORS_ORIGINS` ở backend.

### Docker

`frontend/Dockerfile` (node:20-alpine):

- Copy `package.json` + `package-lock.json` → `pnpm ci`.
- Copy source; nhận `ARG NEXT_PUBLIC_API_URL` (mặc định `http://localhost:8000/api`), set `ENV`.
- `npm run build`; expose 3000; CMD `npm start`.
- Trong `docker-compose.yml`, service `frontend` build với build-arg + env
  `NEXT_PUBLIC_API_URL=http://localhost:8000/api`, map port `3000:3000`, depends_on backend.

---

## 12. Luồng người dùng chính

1. **Mở app**: `ChatApp` init theme; sidebar fetch sessions + documents.
2. **Upload PDF** (DocumentManager): chọn/kéo thả → XHR upload có progress → backend trả document
   status `uploaded` → invalidate list → poll 1.5s khi còn tài liệu `uploaded/extracting/embedding` →
   cập nhật badge tới `ready` (kèm số chunk) hoặc `error` (kèm message).
3. **Hỏi câu hỏi** (ChatWindow/ChatInput):
   - Nếu chưa có session → `POST /sessions` tạo session mới, set active, đóng sidebar.
   - Gửi optimistic user + assistant bubble; `POST /api/chat` stream SSE:
     - `citations` → gắn card nguồn;
     - `token` → nối dần nội dung markdown (typing indicator khi chưa có token);
     - `done` → cập nhật id message, invalidate sessions.
   - Có thể bấm Stop để abort stream.
4. **Mở citation**: mở rộng xem section, score `%`, nội dung chunk.
5. **Chọn session cũ**: load messages từ `GET /api/sessions/{id}/messages` (kèm citations đã lưu).
6. **Xóa** session/tài liệu: confirm → mutation → toast → invalidate query tương ứng.
7. **Đổi theme**: toggle class `dark` + lưu `localStorage`; Toaster đổi theme theo.

---

## 13. Lưu ý & giới hạn

- `useChat` giữ messages cục bộ, không đồng bộ React Query; `useChat` tạo session trước rồi mới gọi chat,
  nên nếu chat lỗi vẫn có thể còn session rỗng (sẽ được invalidate sessions).
- `skipLoadRef` tránh việc effect load lịch sử ghi đè optimistic messages ngay sau khi tạo session.
- Test hiện chỉ có 1 test cho `useChat`; các component/hook khác chưa có test riêng.
- Không có auth UI; nếu backend bật `API_KEY` phải đặt `NEXT_PUBLIC_API_KEY` (lộ trong bundle client).
- Direct `fetch` và `XMLHttpRequest` đều gắn `X-API-Key` khi có key.
- Có cả `package-lock.json` và `pnpm-lock.yaml`; script chọn pnpm nếu có, Dockerfile dùng `npm ci`.
- Không có error boundary/page 404 tùy chỉnh; app là single page.
