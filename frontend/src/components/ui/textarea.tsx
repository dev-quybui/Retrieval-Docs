"use client";

import { forwardRef, type TextareaHTMLAttributes } from "react";

import { cn } from "@/lib/utils";

export const Textarea = forwardRef<
  HTMLTextAreaElement,
  TextareaHTMLAttributes<HTMLTextAreaElement>
>(({ className, ...props }, ref) => (
  <textarea
    ref={ref}
    className={cn(
      "w-full resize-none rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm",
      "placeholder:text-slate-400 focus:border-indigo-400 focus:outline-none focus:ring-2 focus:ring-indigo-200",
      "dark:border-slate-700 dark:bg-slate-900 dark:focus:border-indigo-500 dark:focus:ring-indigo-900",
      className,
    )}
    {...props}
  />
));
Textarea.displayName = "Textarea";
