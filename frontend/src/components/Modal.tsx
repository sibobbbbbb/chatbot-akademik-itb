import { useEffect, useRef, type ReactNode } from "react";
import { createPortal } from "react-dom";

type ModalSize = "sm" | "md" | "lg";

const SIZE_CLASS: Record<ModalSize, string> = {
  sm: "max-w-sm",
  md: "max-w-md",
  lg: "max-w-2xl",
};

interface ModalProps {
  open: boolean;
  onClose: () => void;
  children: ReactNode;
  size?: ModalSize;
  /** Set false while a request is in flight so the dialog can't be dismissed mid-write. */
  dismissable?: boolean;
  labelledBy?: string;
  label?: string;
}

/**
 * The single dialog surface for the app. Every popup goes through this so they
 * share one set of behaviours: click the backdrop to dismiss, Escape to
 * dismiss, background scroll locked while open, and one scrim/card treatment.
 */
export const Modal = ({
  open,
  onClose,
  children,
  size = "sm",
  dismissable = true,
  labelledBy,
  label,
}: ModalProps) => {
  // A drag that starts inside the dialog (selecting text) and ends on the
  // backdrop must not dismiss it, so require both ends of the click to be the
  // backdrop itself.
  const pressStartedOnBackdrop = useRef(false);

  useEffect(() => {
    if (!open || !dismissable) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [open, dismissable, onClose]);

  useEffect(() => {
    if (!open) return;
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = previous;
    };
  }, [open]);

  if (!open) return null;

  return createPortal(
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-[2px]"
      onMouseDown={(e) => {
        pressStartedOnBackdrop.current = e.target === e.currentTarget;
      }}
      onClick={(e) => {
        if (
          dismissable &&
          e.target === e.currentTarget &&
          pressStartedOnBackdrop.current
        ) {
          onClose();
        }
        pressStartedOnBackdrop.current = false;
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby={labelledBy}
        aria-label={label}
        className={`bg-background border border-border rounded-xl w-full ${SIZE_CLASS[size]}
                    shadow-xl overflow-hidden animate-in fade-in zoom-in-95 duration-200`}
      >
        {children}
      </div>
    </div>,
    document.body,
  );
};
