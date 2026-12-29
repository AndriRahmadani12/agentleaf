"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { api } from "@/lib/api";
import type { RunEvent } from "@/lib/types";

export interface Turn {
  message: string;
  at: string;
  events: RunEvent[];
}

export function useAgentRun(id: string, initialConversation: string | null) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [running, setRunning] = useState(false);
  const [opening, setOpening] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [threadId, setThreadId] = useState(() => initialConversation ?? crypto.randomUUID());
  /** The open conversation, or null until the server has saved it. */
  const [savedId, setSavedId] = useState(initialConversation);
  const abort = useRef<AbortController | null>(null);
  const wanted = useRef<string | null>(null);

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
      setError(null);
      setRunning(true);
      setTurns((all) => [...all, { message, at: new Date().toISOString(), events: [] }]);
      const onEvent = (event: RunEvent) => {
        setSavedId(threadId);
        append(event);
      };
      try {
        await api.streamRun(id, { message, thread_id: threadId }, onEvent, controller.signal);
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
    wanted.current = null;
    setTurns([]);
    setError(null);
    setOpening(false);
    setSavedId(null);
    setThreadId(crypto.randomUUID());
  }, []);

  const open = useCallback(
    async (conversationId: string) => {
      wanted.current = conversationId;
      setOpening(true);
      setError(null);
      try {
        const conversation = await api.getConversation(conversationId);
        if (wanted.current !== conversationId) return;
        setTurns(conversation.turns.map((t) => ({ message: t.message, at: t.created_at, events: t.events })));
        setThreadId(conversationId);
        setSavedId(conversationId);
        setOpening(false);
      } catch (err) {
        if (wanted.current !== conversationId) return;
        reset();
        setError((err as Error).message);
      }
    },
    [reset],
  );

  useEffect(() => {
    if (initialConversation) void open(initialConversation);
    // only the address the page was opened with counts, later it follows this state
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const latest = turns.at(-1)?.events ?? [];
  return { turns, latest, running, opening, error, savedId, start, stop, reset, open };
}

export type AgentRun = ReturnType<typeof useAgentRun>;
