import { Link } from "react-router-dom";

export const AdminMenuItem = ({
  to,
  icon,
  label,
  isActive,
}: {
  to: string;
  icon: React.ReactNode;
  label: string;
  isActive: boolean;
}) => {
  return (
    <Link
      to={to}
      className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-left transition-colors
                  ${
                    isActive
                      ? "bg-bubble text-foreground font-medium"
                      : "text-muted-foreground hover:bg-black/5 dark:hover:bg-white/5 hover:text-foreground"
                  }`}
    >
      <div className={isActive ? "text-foreground" : "text-faint-foreground"}>{icon}</div>
      <p className="text-sm truncate">{label}</p>
    </Link>
  );
};
