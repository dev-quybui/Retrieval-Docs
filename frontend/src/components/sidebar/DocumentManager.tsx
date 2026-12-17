"use client";

import { useRef, useState, type DragEvent } from "react";
import { FileText, Loader2, Trash2, UploadCloud } from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { useDocuments } from "@/hooks/useDocuments";
import { cn, DOCUMENT_STATUS_CLASS, DOCUMENT_STATUS_LABEL } from "@/lib/utils";

export function DocumentManager() {
  const { documents, isLoading, upload, remove, progress } = useDocuments();
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  const handleFile = (file: File | undefined) => {
    if (!file) {
      return;
    }
    if (!file.name.toLowerCase().endsWith(".pdf") && file.type !== "application/pdf") {
      toast.error("Chỉ hỗ trợ file PDF");
      return;
    }

    upload.mutate(file, {
      onSuccess: () => toast.success("Đã tải lên, đang xử lý tài liệu"),
      onError: (error) => toast.error(error.message),
    });
  };

  const onDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setDragging(false);
    handleFile(event.dataTransfer.files[0]);
  };

  const handleDelete = (id: string, filename: string) => {
    if (!window.confirm(`Xóa tài liệu "${filename}" và toàn bộ chunks?`)) {
      return;
    }
    remove.mutate(id, {
      onSuccess: () => toast.success("Đã xóa tài liệu"),
      onError: (error) => toast.error(error.message),
    });
  };

  return (
    <section>
      <h2 className="mb-2 px-1 text-xs font-semibold uppercase tracking-wide text-slate-400">
        Tài liệu
      </h2>

      <div
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        onClick={() => inputRef.current?.click()}
        className={cn(
          "flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-3 py-4 text-center transition-colors",
          dragging
            ? "border-indigo-400 bg-indigo-50 dark:bg-indigo-950/40"
            : "border-slate-200 hover:border-indigo-300 hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800/60",
        )}
      >
        <UploadCloud className="mb-1 h-5 w-5 text-slate-400" />
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Kéo thả PDF hoặc <span className="font-medium text-indigo-600">chọn file</span>
        </p>
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,application/pdf"
          className="hidden"
          onChange={(event) => {
            handleFile(event.target.files?.[0]);
            event.target.value = "";
          }}
        />
      </div>

      {upload.isPending && (
        <div className="mt-3">
          <div className="mb-1 flex justify-between text-[11px] text-slate-500">
            <span>Đang upload...</span>
            <span>{progress}%</span>
          </div>
          <div className="h-1.5 overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
            <div
              className="h-full rounded-full bg-indigo-500 transition-all"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>
      )}

      <div className="mt-3">
        {isLoading ? (
          <div className="space-y-2">
            <Skeleton className="h-12 w-full" />
            <Skeleton className="h-12 w-full" />
          </div>
        ) : documents.length === 0 ? (
          <p className="px-2 py-2 text-xs text-slate-400">Chưa có tài liệu nào được upload.</p>
        ) : (
          <ul className="space-y-2">
            {documents.map((document) => (
              <li
                key={document.id}
                className="group flex items-start gap-2 rounded-lg border border-slate-200 bg-white px-2.5 py-2 dark:border-slate-700 dark:bg-slate-900"
              >
                <FileText className="mt-0.5 h-4 w-4 shrink-0 text-rose-500" />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-xs font-medium text-slate-700 dark:text-slate-200">
                    {document.filename}
                  </p>
                  <div className="mt-1 flex flex-wrap items-center gap-1.5">
                    <Badge className={DOCUMENT_STATUS_CLASS[document.status]}>
                      {["uploaded", "extracting", "embedding"].includes(document.status) && (
                        <Loader2 className="mr-1 h-3 w-3 animate-spin" />
                      )}
                      {DOCUMENT_STATUS_LABEL[document.status] ?? document.status}
                    </Badge>
                    {document.status === "ready" && (
                      <span className="text-[11px] text-slate-400">
                        {document.chunk_count} chunks
                      </span>
                    )}
                  </div>
                  {document.status === "error" && document.error_message && (
                    <p className="mt-1 line-clamp-2 text-[11px] text-rose-500">
                      {document.error_message}
                    </p>
                  )}
                </div>
                <button
                  type="button"
                  onClick={() => handleDelete(document.id, document.filename)}
                  aria-label="Xóa tài liệu"
                  className="rounded p-1 text-slate-400 opacity-0 transition hover:bg-rose-100 hover:text-rose-600 group-hover:opacity-100 dark:hover:bg-rose-900/40"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
