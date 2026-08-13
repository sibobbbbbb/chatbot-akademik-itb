import { Loader2 } from "lucide-react";
import type { ReactNode } from "react";
import { Modal } from "@/components/Modal";
import { useI18n } from "@/lib/i18n-context";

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

// Confirm-button colours carry their own text colour: the shared
// `--color-primary-foreground` token is near-black in dark mode, which is
// unreadable on a filled red or amber button.
const VARIANT_STYLES = {
  danger: {
    icon: "text-red-600 dark:text-red-400",
    btn: "bg-red-600 hover:bg-red-700 text-white",
  },
  warning: {
    icon: "text-amber-600 dark:text-amber-400",
    btn: "bg-amber-600 hover:bg-amber-700 text-white",
  },
  info: {
    icon: "text-muted-foreground",
    btn: "bg-primary hover:bg-primary-hover text-primary-foreground",
  },
};

export const ConfirmDialog = ({
  open,
  title,
  description,
  confirmLabel,
  cancelLabel,
  variant = "danger",
  icon,
  isPending = false,
  onConfirm,
  onCancel,
}: ConfirmDialogProps) => {
  const { t } = useI18n();
  const styles = VARIANT_STYLES[variant];

  return (
    <Modal
      open={open}
      onClose={onCancel}
      dismissable={!isPending}
      label={title}
      size="sm"
    >
      <>
        <div className="p-5 flex items-start gap-3">
          {icon && (
            <span className={`shrink-0 mt-0.5 ${styles.icon}`}>{icon}</span>
          )}
          <div className="min-w-0">
            <p className="font-medium text-foreground">{title}</p>
            <div className="text-sm text-muted-foreground mt-1 leading-relaxed">
              {description}
            </div>
          </div>
        </div>

        <div className="flex justify-end gap-2 px-5 py-4 border-t border-border">
          <button
            onClick={onCancel}
            disabled={isPending}
            className="px-4 py-2 rounded-lg border border-border text-sm font-medium
                       text-foreground-secondary hover:bg-surface transition-colors
                       disabled:opacity-50"
          >
            {cancelLabel ?? t("common.cancel")}
          </button>
          <button
            onClick={onConfirm}
            disabled={isPending}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors
                        disabled:opacity-50 flex items-center justify-center gap-2 ${styles.btn}`}
          >
            {isPending && <Loader2 size={15} className="animate-spin" />}
            {isPending ? t("common.pleaseWait") : (confirmLabel ?? t("common.confirm"))}
          </button>
        </div>
      </>
    </Modal>
  );
};
