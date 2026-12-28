import { useEffect, useRef } from "react";
import { Button } from "./Button";
import { useT } from "./I18n";

interface ConfirmDialogProps {
  open: boolean;
  title: string;
  text: string;
  confirmLabel: string;
  onConfirm: () => void;
  onCancel: () => void;
}

export function ConfirmDialog({ open, title, text, confirmLabel, onConfirm, onCancel }: ConfirmDialogProps) {
  const t = useT();
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (open) ref.current?.showModal();
    else ref.current?.close();
  }, [open]);

  return (
    <dialog
      ref={ref}
      aria-labelledby="confirm-title"
      onClose={() => open && onCancel()}
      className="m-auto w-[min(420px,calc(100vw-36px))] border border-lol-gold-300 bg-lol-bg p-6 text-[17px] text-[#b9b4a0] backdrop:bg-black/70"
    >
      <h2 id="confirm-title" className="text-2xl font-bold text-lol-gold-100">
        {title}
      </h2>
      <p className="mt-2">{text}</p>
      <div className="mt-6 flex flex-wrap items-center gap-6">
        <Button onClick={onConfirm}>{confirmLabel}</Button>
        <button type="button" className="text-link" onClick={onCancel}>
          {t.common.cancel}
        </button>
      </div>
    </dialog>
  );
}
