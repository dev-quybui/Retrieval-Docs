import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}

export function formatDate(value: string): string {
  return new Intl.DateTimeFormat("vi-VN", {
    dateStyle: "short",
    timeStyle: "short",
  }).format(new Date(value));
}

export function formatScore(score: number): string {
  return `${Math.round(score * 100)}%`;
}

export const DOCUMENT_STATUS_LABEL: Record<string, string> = {
  uploaded: "Đang chờ",
  extracting: "Đang extract",
  embedding: "Đang embedding",
  ready: "Sẵn sàng",
  error: "Lỗi",
};

export const DOCUMENT_STATUS_CLASS: Record<string, string> = {
  uploaded: "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300",
  extracting: "bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300",
  embedding: "bg-sky-100 text-sky-700 dark:bg-sky-900/40 dark:text-sky-300",
  ready: "bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300",
  error: "bg-rose-100 text-rose-700 dark:bg-rose-900/40 dark:text-rose-300",
};
