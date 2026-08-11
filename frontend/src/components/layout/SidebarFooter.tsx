import { User } from 'lucide-react';
import { useAuthUser } from '@/features/auth/api/auth';
import { LogoutButton } from './LogoutButton';

export const SidebarFooter = () => {
  const { data: user } = useAuthUser();

  return (
    <div className="p-2 border-t border-[#e3e3e3]">
      <div className="flex items-center gap-2.5 p-2 rounded-lg hover:bg-black/5 transition-colors">
        <div
          className="w-8 h-8 rounded-full flex items-center justify-center shrink-0"
          style={{ backgroundColor: "#ececec" }}
        >
          <User size={16} style={{ color: "#4b5563" }} />
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium text-[#0d0d0d] truncate">
            {user?.full_name || 'Memuat...'}
          </p>
          <p className="text-xs text-[#9ca3af] truncate capitalize">
            {user?.role}
          </p>
        </div>
      </div>
      <LogoutButton />
    </div>
  );
};
