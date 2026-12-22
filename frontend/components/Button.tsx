import type { ButtonHTMLAttributes, Ref } from "react";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  busy?: boolean;
  /** Texto enquanto a ação roda, como "Trocando…". */
  busyLabel?: string;
  ref?: Ref<HTMLButtonElement>;
}

/** Ocupado usa `aria-disabled`, e não `disabled`, para o foco do teclado não se perder. */
export function Button({ busy, busyLabel, onClick, children, type = "button", ...props }: ButtonProps) {
  return (
    <button
      {...props}
      type={type}
      className="btn"
      aria-disabled={busy || undefined}
      onClick={busy ? (e) => e.preventDefault() : onClick}
    >
      {busy && busyLabel ? busyLabel : children}
    </button>
  );
}
