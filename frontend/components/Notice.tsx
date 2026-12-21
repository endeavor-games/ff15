interface NoticeProps {
  message: string;
  onRetry?: () => void;
  onClose?: () => void;
}

export function Notice({ message, onRetry, onClose }: NoticeProps) {
  return (
    <div
      role="alert"
      className="mb-6 flex flex-wrap items-center gap-x-6 gap-y-2 border border-lol-gold-300 bg-[#1e2328] px-5 py-3 text-lol-gold-100"
    >
      <p className="flex-1 basis-60">{message}</p>
      {onRetry && (
        <button type="button" className="text-link" onClick={onRetry}>
          Tentar de novo
        </button>
      )}
      {onClose && (
        <button type="button" className="text-link" onClick={onClose}>
          Fechar
        </button>
      )}
    </div>
  );
}
