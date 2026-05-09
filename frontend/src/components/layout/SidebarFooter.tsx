import { User } from 'lucide-react';
import { useAuthUser } from '@/features/auth/api/auth';
import { APP_COLORS } from '@/utils/constants';
import { LogoutButton } from './LogoutButton';

export const SidebarFooter = () => {
  const { data: user } = useAuthUser();

  return (
    <div className="p-3 border-t border-[#222222]">
      <div className="flex items-center gap-3 p-2 rounded-xl bg-[#1a1a1a] border border-[#333333]">
        <div
          className="w-10 h-10 rounded-full flex items-center justify-center shrink-0"
          style={{ backgroundColor: `${APP_COLORS.ITB_GOLD}20` }}
        >
          <User size={20} style={{ color: APP_COLORS.ITB_GOLD }} />
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-semibold text-white truncate">
            {user?.full_name || 'Loading...'}
          </p>
          <p className="text-xs text-[#71717a] truncate">
            {user?.identity_number} •{' '}
            <span className="capitalize">{user?.role}</span>
          </p>
        </div>
      </div>
      <LogoutButton />
    </div>
  );
};
