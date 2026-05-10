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
        className={`flex items-center justify-center gap-2 rounded-xl bg-red-500/10 text-red-400 font-medium
                   hover:bg-red-500/20 active:bg-red-500/30
                   disabled:opacity-50 disabled:cursor-not-allowed
                   transition-colors duration-150
                   ${iconOnly ? "w-10 h-10" : "w-full mt-2 px-4 py-2.5"}`}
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
