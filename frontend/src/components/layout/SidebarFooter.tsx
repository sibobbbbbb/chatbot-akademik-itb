import { User } from 'lucide-react';
import { useAuthUser } from '@/features/auth/api/auth';
import { APP_COLORS } from '@/utils/constants';
import { LogoutButton } from './LogoutButton';

export const SidebarFooter = () => {
  const { data: user } = useAuthUser();

  return (
    <div className="p-3 border-t border-gray-100 bg-gray-50/50">
      <div className="flex items-center gap-3 p-2 rounded-xl bg-white border border-gray-100">
        <div
          className="w-10 h-10 rounded-full flex items-center justify-center shrink-0"
          style={{ backgroundColor: `${APP_COLORS.ITB_GOLD}20` }}
        >
          <User size={20} style={{ color: APP_COLORS.ITB_NAVY }} />
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-semibold text-gray-800 truncate">
            {user?.full_name || 'Loading...'}
          </p>
          <p className="text-xs text-gray-500 truncate">
            {user?.identity_number} •{' '}
            <span className="capitalize">{user?.role}</span>
          </p>
        </div>
      </div>
      <LogoutButton />
    </div>
  );
};
