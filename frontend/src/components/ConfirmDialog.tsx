import { Loader2 } from "lucide-react";
import type { ReactNode } from "react";
import { createPortal } from "react-dom";

interface ConfirmDialogProps {
  open: boolean;
  title: string;
  description: ReactNode;
  confirmLabel?: string;
  cancelLabel?: string;
  variant?: "danger" | "warning" | "info";
  icon?: ReactNode;
  isPending?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

const VARIANT_STYLES = {
  danger: {
    bg: "bg-red-500/10",
    icon: "text-red-400",
    btn: "bg-red-500 hover:bg-red-600",
  },
  warning: {
    bg: "bg-amber-500/10",
    icon: "text-amber-400",
    btn: "bg-amber-500 hover:bg-amber-600",
  },
  info: {
    bg: "bg-black/5 dark:bg-white/5",
    icon: "text-foreground-secondary",
    btn: "bg-primary hover:bg-primary-hover",
  },
};

export const ConfirmDialog = ({
  open,
  title,
  description,
  confirmLabel = "Konfirmasi",
  cancelLabel = "Batal",
  variant = "danger",
  icon,
  isPending = false,
  onConfirm,
  onCancel,
}: ConfirmDialogProps) => {
  if (!open) return null;

  const styles = VARIANT_STYLES[variant];

  return createPortal(
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm"
      onClick={onCancel}
    >
      <div
        className="bg-background border border-border rounded-2xl w-full max-w-sm shadow-xl p-6 flex flex-col gap-4"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Icon */}
        {icon && (
          <div
            className={`w-11 h-11 rounded-full ${styles.bg} flex items-center justify-center mx-auto`}
          >
            <span className={styles.icon}>{icon}</span>
          </div>
        )}

        {/* Text */}
        <div className="text-center">
          <p className="font-semibold text-foreground">{title}</p>
          <div className="text-sm text-muted-foreground mt-1">{description}</div>
        </div>

        {/* Actions */}
        <div className="flex gap-3 mt-1">
          <button
            onClick={onCancel}
            disabled={isPending}
            className="flex-1 px-4 py-2 rounded-xl bg-background border border-border text-foreground-secondary text-sm font-medium hover:bg-surface transition-colors disabled:opacity-50"
          >
            {cancelLabel}
          </button>
          <button
            onClick={onConfirm}
            disabled={isPending}
            className={`flex-1 px-4 py-2 rounded-xl text-primary-foreground text-sm font-medium transition-colors disabled:opacity-50 flex items-center justify-center gap-2 ${styles.btn}`}
          >
            {isPending && <Loader2 size={15} className="animate-spin" />}
            {isPending ? "Mohon tunggu..." : confirmLabel}
          </button>
        </div>
      </div>
    </div>,
    document.body,
  );
};
