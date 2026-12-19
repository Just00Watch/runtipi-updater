import { cn } from "@/lib/utils";

export function Dialog({ open, onClose, title, children, footer }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/60" onClick={onClose} />
      <div className={cn("relative z-10 w-full max-w-md rounded-lg border border-border bg-card p-5 shadow-lg")}>
        <h2 className="mb-4 text-base font-semibold">{title}</h2>
        <div className="space-y-3">{children}</div>
        {footer && <div className="mt-5 flex justify-end gap-2">{footer}</div>}
      </div>
    </div>
  );
}
