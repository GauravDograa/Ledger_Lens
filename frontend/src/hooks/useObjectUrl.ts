"use client";

import { useEffect, useState } from "react";

export function useObjectUrl(blob: Blob | null) {
  const [url, setUrl] = useState<string | null>(null);

  useEffect(() => {
    if (!blob) {
      queueMicrotask(() => setUrl(null));
      return;
    }
    const next = URL.createObjectURL(blob);
    queueMicrotask(() => setUrl(next));
    return () => URL.revokeObjectURL(next);
  }, [blob]);

  return url;
}
