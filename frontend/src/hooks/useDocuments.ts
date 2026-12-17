"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, uploadDocument } from "@/lib/api";
import type { DocumentItem } from "@/types";

const PROCESSING = new Set(["uploaded", "extracting", "embedding"]);

export function useDocuments() {
  const queryClient = useQueryClient();
  const [progress, setProgress] = useState(0);

  const query = useQuery({
    queryKey: ["documents"],
    queryFn: api.listDocuments,
    refetchInterval: (current) => {
      const documents = current.state.data as DocumentItem[] | undefined;
      return documents?.some((document) => PROCESSING.has(document.status)) ? 1500 : false;
    },
  });

  const upload = useMutation({
    mutationFn: (file: File) => uploadDocument(file, setProgress),
    onMutate: () => setProgress(0),
    onSuccess: () => {
      setProgress(0);
      void queryClient.invalidateQueries({ queryKey: ["documents"] });
    },
    onError: () => setProgress(0),
  });

  const remove = useMutation({
    mutationFn: api.deleteDocument,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["documents"] });
    },
  });

  return {
    documents: query.data ?? [],
    isLoading: query.isLoading,
    upload,
    remove,
    progress,
  };
}
