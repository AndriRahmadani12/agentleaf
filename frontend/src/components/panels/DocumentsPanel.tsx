"use client";

import { useEffect, useState } from "react";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { api } from "@/lib/api";
import type { DocumentRead, DocumentSummary } from "@/lib/types";

import { SpreadsheetView } from "./SpreadsheetView";

const KIND_LABEL = { markdown: "Document", spreadsheet: "Spreadsheet" };

const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" });

function withoutRepeatedTitle(content: string, title: string): string {
  const [first, ...rest] = content.trimStart().split("\n");
  const heading = first.replace(/^#{1,2}\s+/, "");
  return heading !== first && heading.trim().toLowerCase() === title.trim().toLowerCase() ? rest.join("\n") : content;
}

interface DocumentsPanelProps {
  agentId: string;
  mainName: string;
  /** Changes whenever a run saves a document, so the list refetches. */
  refreshKey: number;
  openId: string | null;
  onOpen: (id: string | null) => void;
}

export function DocumentsPanel({ agentId, mainName, refreshKey, openId, onOpen }: DocumentsPanelProps) {
  if (openId) return <DocumentReader id={openId} mainName={mainName} onBack={() => onOpen(null)} />;
  return <DocumentList agentId={agentId} mainName={mainName} refreshKey={refreshKey} onOpen={onOpen} />;
}

function DocumentList({ agentId, mainName, refreshKey, onOpen }: Omit<DocumentsPanelProps, "openId">) {
  const [documents, setDocuments] = useState<DocumentSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.listDocuments(agentId).then(setDocuments, (err: Error) => setError(err.message));
  }, [agentId, refreshKey]);

  return (
    <>
      <div className="panel-title">
        <h2>Documents</h2>
        <p>What this agent saved for you across runs.</p>
      </div>
      {error && <p className="error">{error}</p>}
      {!error && !documents && <span className="status busy">Loading documents</span>}
      {documents?.length === 0 && (
        <p className="hint">
          Nothing saved yet. Give an agent write_document or write_spreadsheet and ask it for a report or a table.
        </p>
      )}
      {documents && documents.length > 0 && (
        <ul className="doc-list">
          {documents.map((doc) => (
            <li key={doc.id}>
              <button type="button" className="doc-link" onClick={() => onOpen(doc.id)}>
                <span className="doc-link-title">{doc.title}</span>
                <span className="agent-meta">
                  <span>{KIND_LABEL[doc.kind]}</span>
                  <span>By {doc.author ?? mainName}</span>
                  <time className="num" dateTime={doc.updated_at}>
                    {dateFormat.format(new Date(doc.updated_at))}
                  </time>
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

function DocumentReader({ id, mainName, onBack }: { id: string; mainName: string; onBack: () => void }) {
  const [doc, setDoc] = useState<DocumentRead | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setDoc(null);
    api.getDocument(id).then(setDoc, (err: Error) => setError(err.message));
  }, [id]);

  return (
    <>
      <div className="panel-actions">
        <button className="link-button" type="button" onClick={onBack}>
          All documents
        </button>
      </div>
      {error && <p className="error">{error}</p>}
      {!error && !doc && <span className="status busy">Opening the document</span>}
      {doc && (
        <article className="doc">
          <header className="doc-head">
            <h2>{doc.title}</h2>
            <span className="agent-meta">
              <span>By {doc.author ?? mainName}</span>
              <time className="num" dateTime={doc.updated_at}>
                {dateFormat.format(new Date(doc.updated_at))}
              </time>
            </span>
            <div className="panel-actions">
              <a className="button quiet" href={api.downloadUrl(doc.id)} download>
                Download
              </a>
            </div>
          </header>
          <div className="doc-body">
            {doc.kind === "spreadsheet" ? (
              <SpreadsheetView content={doc.content} />
            ) : (
              <Markdown remarkPlugins={[remarkGfm]}>{withoutRepeatedTitle(doc.content, doc.title)}</Markdown>
            )}
          </div>
        </article>
      )}
    </>
  );
}
