"use client";

import { useEffect, useId, useRef } from "react";

interface ModalProps {
  title: string;
  /** A drawer slides in from the right edge, the default is a centered dialog. */
  drawer?: boolean;
  onClose: () => void;
  children: React.ReactNode;
}

export function Modal({ title, drawer, onClose, children }: ModalProps) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();

  useEffect(() => {
    const dialog = ref.current;
    dialog?.showModal();
    return () => dialog?.close();
  }, []);

  return (
    <dialog
      ref={ref}
      className={`modal${drawer ? " drawer" : ""}`}
      aria-labelledby={titleId}
      // strict mode closes and reopens the dialog, its late close event must not count
      onClose={() => !ref.current?.open && onClose()}
      onMouseDown={(e) => e.target === ref.current && onClose()}
    >
      <div className="modal-sheet">
        <header className="modal-head">
          <h2 id={titleId}>{title}</h2>
          <button className="button quiet" type="button" onClick={onClose}>
            Close
          </button>
        </header>
        {children}
      </div>
    </dialog>
  );
}
