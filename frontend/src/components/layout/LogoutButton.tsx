import { LogOut } from 'lucide-react';
import { useLogout } from '@/features/auth/api/auth';

export const LogoutButton = () => {
  const { mutate: logout, isPending } = useLogout();

  return (
    <button
      onClick={() => logout()}
      disabled={isPending}
      className="w-full mt-2 flex items-center justify-center gap-2 px-4 py-2.5
                 rounded-xl bg-red-50 text-red-600 font-medium
                 hover:bg-red-100 active:bg-red-200
                 disabled:opacity-50 disabled:cursor-not-allowed
                 transition-colors duration-150"
    >
      <LogOut size={16} />
      <span>{isPending ? 'Logging out...' : 'Logout'}</span>
    </button>
  );
};
