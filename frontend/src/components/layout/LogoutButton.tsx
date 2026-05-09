import { useState } from "react";
import { LogOut } from "lucide-react";
import { useLogout } from "@/features/auth/api/auth";
import { ConfirmDialog } from "@/components/ConfirmDialog";

export const LogoutButton = () => {
  const { mutate: logout, isPending } = useLogout();
  const [open, setOpen] = useState(false);

  return (
    <>
      <button
        onClick={() => setOpen(true)}
        disabled={isPending}
        className="w-full mt-2 flex items-center justify-center gap-2 px-4 py-2.5
                   rounded-xl bg-red-500/10 text-red-400 font-medium
                   hover:bg-red-500/20 active:bg-red-500/30
                   disabled:opacity-50 disabled:cursor-not-allowed
                   transition-colors duration-150"
      >
        <LogOut size={16} />
        <span>{isPending ? "Logging out..." : "Logout"}</span>
      </button>

      <ConfirmDialog
        open={open}
        variant="danger"
        icon={<LogOut size={22} />}
        title="Logout"
        description="Are you sure you want to log out of your account?"
        confirmLabel="Yes, Logout"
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
