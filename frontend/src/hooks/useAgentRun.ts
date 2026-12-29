"use client";

import { useCallback, useRef, useState } from "react";

import { api } from "@/lib/api";
import type { RunEvent } from "@/lib/types";

export interface Turn {
  message: string;
  at: string;
  events: RunEvent[];
}

export function useAgentRun(id: string) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [running, setRunning] = useState(false);
  const [threadId, setThreadId] = useState(() => crypto.randomUUID());
  const abort = useRef<AbortController | null>(null);

  const append = useCallback((event: RunEvent) => {
    setTurns((all) =>
      all.map((turn, i) => (i === all.length - 1 ? { ...turn, events: [...turn.events, event] } : turn)),
    );
  }, []);

  const start = useCallback(
    async (message: string, beforeRun: () => Promise<boolean>) => {
      if (!(await beforeRun())) return;
      const controller = new AbortController();
      abort.current = controller;
      setRunning(true);
      setTurns((all) => [...all, { message, at: new Date().toISOString(), events: [] }]);
      try {
        await api.streamRun(id, { message, thread_id: threadId }, append, controller.signal);
      } catch (err) {
        if ((err as Error).name !== "AbortError") {
          append({ type: "error", content: (err as Error).message, at: new Date().toISOString() });
        }
      } finally {
        setRunning(false);
        abort.current = null;
      }
    },
    [id, threadId, append],
  );

  const stop = useCallback(() => abort.current?.abort(), []);

  const reset = useCallback(() => {
    abort.current?.abort();
    setTurns([]);
    setThreadId(crypto.randomUUID());
  }, []);

  const latest = turns.at(-1)?.events ?? [];
  return { turns, latest, running, start, stop, reset };
}

export type AgentRun = ReturnType<typeof useAgentRun>;
