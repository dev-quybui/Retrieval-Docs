"use client";

import { useState } from "react";
import { ChevronDown, FileText } from "lucide-react";

import { cn, formatScore } from "@/lib/utils";
import type { Citation } from "@/types";

export function CitationCard({ citation }: { citation: Citation }) {
  const [open, setOpen] = useState(false);

  return (
    <div className="overflow-hidden rounded-lg border border-slate-200 bg-white dark:border-slate-700 dark:bg-slate-900">
      <button
        type="button"
        onClick={() => setOpen((value) => !value)}
        className="flex w-full items-center gap-2 px-3 py-2 text-left text-xs hover:bg-slate-50 dark:hover:bg-slate-800"
      >
        <span className="flex h-5 min-w-5 items-center justify-center rounded bg-indigo-100 px-1 font-semibold text-indigo-700 dark:bg-indigo-900/50 dark:text-indigo-300">
          {citation.index}
        </span>
        <FileText className="h-3.5 w-3.5 shrink-0 text-slate-400" />
        <span className="truncate font-medium text-slate-700 dark:text-slate-200">
          {citation.filename}
        </span>
        <span className="whitespace-nowrap text-slate-500">trang {citation.page_number}</span>
        <ChevronDown
          className={cn(
            "ml-auto h-3.5 w-3.5 shrink-0 text-slate-400 transition-transform",
            open && "rotate-180",
          )}
        />
      </button>

      {open && (
        <div className="border-t border-slate-200 px-3 py-2 dark:border-slate-700">
          <p className="mb-1 text-[11px] text-slate-500">
            {citation.section} · điểm tương đồng {formatScore(citation.score)}
          </p>
          <p className="whitespace-pre-wrap text-xs leading-relaxed text-slate-700 dark:text-slate-300">
            {citation.content}
          </p>
        </div>
      )}
    </div>
  );
}
