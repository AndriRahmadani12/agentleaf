"use client";

import { useEffect, useRef, useState } from "react";

import type { Turn } from "@/hooks/useAgentRun";
import { api } from "@/lib/api";
import { DOCUMENT_TOOLS, toolLabel } from "@/lib/tools";
import type { RunEvent } from "@/lib/types";
import { usageSummary } from "@/lib/usage";

const MESSAGE_LIMIT = 8000;
const NUMBER = /^-?\d[\d.,]*$/;
const TODO_STATUS: Record<string, { word: string; tone: string }> = {
  pending: { word: "To do", tone: "" },
  in_progress: { word: "Working", tone: "busy" },
  completed: { word: "Done", tone: "ok" },
};

const timeFormat = new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit", second: "2-digit" });

interface RunNotebookProps {
  mainName: string;
  description: string;
  turns: Turn[];
  running: boolean;
  opening: boolean;
  unsaved: boolean;
  error: string | null;
  onRun: (message: string) => void;
  onStop: () => void;
  onReset: () => void;
  onOpenDocument: (id: string) => void;
}

export function RunNotebook(props: RunNotebookProps) {
  const { mainName, description, turns, running, opening, unsaved, error, onRun, onStop, onReset, onOpenDocument } =
    props;
  const [message, setMessage] = useState("");
  const log = useRef<HTMLDivElement>(null);
  const eventCount = turns.reduce((n, t) => n + t.events.length, 0);

  useEffect(() => {
    log.current?.scrollTo(0, log.current.scrollHeight);
  }, [eventCount, turns.length]);

  function submit(event: React.FormEvent) {
    event.preventDefault();
    onRun(message.trim());
    setMessage("");
  }

  return (
    <main className="run">
      <div className="run-log" ref={log}>
        {opening && <span className="status busy">Opening the conversation</span>}
        {!opening && turns.length === 0 && (
          <div className="run-intro">
            <h2>{mainName}</h2>
            <p>{description}</p>
          </div>
        )}
        {turns.map((turn, i) => (
          <section key={i}>
            <ol className="notebook">
              <Entry at={turn.at} stage="You">
                {turn.message}
              </Entry>
              {turn.events
                .filter((e) => e.type !== "done" && e.type !== "usage")
                .map((event, j) => (
                  <EventEntry key={j} event={event} mainName={mainName} onOpenDocument={onOpenDocument} />
                ))}
            </ol>
            {!(running && i === turns.length - 1) && <p className="hint num run-usage">{usageSummary(turn.events)}</p>}
          </section>
        ))}
      </div>
      <form className="run-form" onSubmit={submit}>
        {error && <p className="error">{error}</p>}
        <textarea
          className="textarea prose"
          aria-label="Message"
          rows={3}
          maxLength={MESSAGE_LIMIT}
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && (e.metaKey || e.ctrlKey) && message.trim() && !running && !opening) submit(e);
          }}
          placeholder="Ask the agent something"
        />
        <div className="panel-actions">
          {running ? (
            <button className="button quiet" type="button" onClick={onStop}>
              Stop
            </button>
          ) : (
            <button className="button" type="submit" disabled={!message.trim() || opening}>
              Run
            </button>
          )}
          {running && <span className="status busy">Running</span>}
          {!running && turns.length > 0 && (
            <button className="link-button" type="button" onClick={onReset}>
              Start a new conversation
            </button>
          )}
          {!running && unsaved && <span className="hint">Your unsaved edits are saved first.</span>}
        </div>
      </form>
    </main>
  );
}

function Entry({ at, stage, kind, children }: { at: string; stage: string; kind?: string; children: React.ReactNode }) {
  return (
    <li className={`entry ${kind ?? ""}`}>
      <div className="entry-margin">
        <time dateTime={at}>{timeFormat.format(new Date(at))}</time>
        <span>{stage}</span>
      </div>
      <div className="entry-body">{children}</div>
    </li>
  );
}

function Folded({ label, text, open }: { label: string; text: string; open?: boolean }) {
  return (
    <details open={open}>
      <summary>{label}</summary>
      <pre>{text}</pre>
    </details>
  );
}

interface EventEntryProps {
  event: RunEvent;
  mainName: string;
  onOpenDocument: (id: string) => void;
}

function EventEntry({ event, mainName, onOpenDocument }: EventEntryProps) {
  const who = event.agent ?? mainName;
  switch (event.type) {
    case "plan":
      return (
        <Entry at={event.at} stage="Plan">
          {who} updated the plan
          <ul className="todos">
            {event.todos?.map((todo, i) => {
              const status = TODO_STATUS[todo.status] ?? { word: todo.status, tone: "" };
              return (
                <li key={i}>
                  <span>{todo.content}</span>
                  <span className={`status ${status.tone}`}>{status.word}</span>
                </li>
              );
            })}
          </ul>
        </Entry>
      );
    case "delegate":
      return (
        <Entry at={event.at} stage="Delegate">
          {who} asked {event.subagent}
          <p className="quote">{event.content}</p>
        </Entry>
      );
    case "tool_call":
      if (DOCUMENT_TOOLS.includes(event.tool ?? "")) {
        return (
          <Entry at={event.at} stage="Writing">
            {who} is writing {String(event.args?.title ?? "a document")}
          </Entry>
        );
      }
      return (
        <Entry at={event.at} stage="Tool">
          {who} called {toolLabel(event.tool ?? "")}
          <Folded label="Input" text={JSON.stringify(event.args, null, 2)} />
        </Entry>
      );
    case "tool_result":
      return (
        <Entry at={event.at} stage="Result">
          {toolLabel(event.tool ?? "")} returned{" "}
          {NUMBER.test(event.content.trim()) ? (
            <mark className="num">{event.content.trim()}</mark>
          ) : (
            <Folded label="Output" text={event.content} />
          )}
        </Entry>
      );
    case "document":
      return (
        <Entry at={event.at} stage="Document" kind="document">
          {who} saved {event.document?.title}
          {event.document && (
            <span className="panel-actions entry-actions">
              <button className="button quiet" type="button" onClick={() => onOpenDocument(event.document!.id)}>
                Open
              </button>
              <a className="link-button" href={api.downloadUrl(event.document.id)} download>
                Download
              </a>
            </span>
          )}
        </Entry>
      );
    case "report":
      return (
        <Entry at={event.at} stage="Report">
          {event.subagent} reported back
          <Folded label="Report" text={event.content} />
        </Entry>
      );
    case "message":
      return (
        <Entry at={event.at} stage="Note">
          {who}
          <p className="quote">{event.content}</p>
        </Entry>
      );
    case "answer":
      return (
        <Entry at={event.at} stage="Answer" kind="answer">
          {event.content}
        </Entry>
      );
    case "stopped":
      return (
        <Entry at={event.at} stage="Stopped" kind="error">
          {who}{" "}
          {event.tool === "task"
            ? "kept handing out the same task"
            : `kept calling ${toolLabel(event.tool ?? "")} with the same input`}
          , so it was stopped.
        </Entry>
      );
    case "error":
      return (
        <Entry at={event.at} stage="Error" kind="error">
          {event.content}
        </Entry>
      );
    default:
      return null;
  }
}
