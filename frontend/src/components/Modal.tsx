import { useId, useRef, type PropsWithChildren, type ReactNode } from "react";
import { useDialog } from "../lib/useDialog";

interface ModalProps {
  open: boolean;
  onClose: () => void;
  title?: string;
  tone?: "default" | "celebration";
  footer?: ReactNode;
}

export function Modal({ open, onClose, title, tone = "default", footer, children }: PropsWithChildren<ModalProps>) {
  const cardRef = useRef<HTMLDivElement>(null);
  const titleId = useId();
  useDialog(open, onClose, cardRef);

  if (!open) return null;
  return (
    <div className={`modal-backdrop modal-backdrop--${tone}`} onClick={onClose}>
      <div
        ref={cardRef}
        className={`modal-card modal-card--${tone}`}
        role="dialog"
        aria-modal="true"
        aria-labelledby={title ? titleId : undefined}
        tabIndex={-1}
        onClick={(event) => event.stopPropagation()}
      >
        <button className="modal-close" onClick={onClose} type="button">
          Close
        </button>
        {title ? <h2 className="modal-title" id={titleId}>{title}</h2> : null}
        <div className="modal-body">{children}</div>
        {footer ? <div className="modal-footer">{footer}</div> : null}
      </div>
    </div>
  );
}
