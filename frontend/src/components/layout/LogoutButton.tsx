import { useState } from "react";
import { LogOut } from "lucide-react";
import { useLogout } from "@/features/auth/api/auth";
import { ConfirmDialog } from "@/components/ConfirmDialog";

export const LogoutButton = ({ iconOnly = false }: { iconOnly?: boolean }) => {
  const { mutate: logout, isPending } = useLogout();
  const [open, setOpen] = useState(false);

  return (
    <>
      <button
        onClick={() => setOpen(true)}
        disabled={isPending}
        title={iconOnly ? "Keluar" : undefined}
        className={`flex items-center gap-2.5 rounded-lg text-muted-foreground font-medium text-sm
                   hover:bg-black/5 dark:hover:bg-white/5 hover:text-red-500
                   disabled:opacity-50 disabled:cursor-not-allowed
                   transition-colors duration-150
                   ${iconOnly ? "w-10 h-10 justify-center" : "w-full px-2.5 py-2"}`}
      >
        <LogOut size={16} />
        {!iconOnly && <span>{isPending ? "Sedang keluar..." : "Keluar"}</span>}
      </button>

      <ConfirmDialog
        open={open}
        variant="danger"
        icon={<LogOut size={22} />}
        title="Keluar"
        description="Yakin ingin keluar dari akun?"
        confirmLabel="Ya, Keluar"
        isPending={isPending}
        onConfirm={() => {
          logout();
          setOpen(false);
        }}
        onCancel={() => setOpen(false)}
      />
    </>
  );
};
