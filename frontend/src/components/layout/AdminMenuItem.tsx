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
                      ? "bg-[#ececec] text-[#0d0d0d] font-medium"
                      : "text-[#6b7280] hover:bg-black/5 hover:text-[#0d0d0d]"
                  }`}
    >
      <div className={isActive ? "text-[#0d0d0d]" : "text-[#9ca3af]"}>{icon}</div>
      <p className="text-sm truncate">{label}</p>
    </Link>
  );
};
