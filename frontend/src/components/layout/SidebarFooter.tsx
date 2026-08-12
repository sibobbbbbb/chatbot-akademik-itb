import { User } from 'lucide-react';
import { useAuthUser } from '@/features/auth/api/auth';
import { LogoutButton } from './LogoutButton';
import { ThemeToggle } from './ThemeToggle';

export const SidebarFooter = () => {
  const { data: user } = useAuthUser();

  return (
    <div className="p-2 border-t border-border">
      <div className="flex items-center gap-2.5 p-2 rounded-lg hover:bg-black/5 dark:hover:bg-white/5 transition-colors">
        <div className="w-8 h-8 rounded-full flex items-center justify-center shrink-0 bg-bubble">
          <User size={16} className="text-foreground-secondary" />
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium text-foreground truncate">
            {user?.full_name || 'Memuat...'}
          </p>
          <p className="text-xs text-faint-foreground truncate capitalize">
            {user?.role}
          </p>
        </div>
      </div>
      <ThemeToggle />
      <LogoutButton />
    </div>
  );
};
