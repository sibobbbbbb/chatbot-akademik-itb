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
      className={`w-full flex items-center gap-3 p-3 rounded-xl text-left transition-colors
                  ${
                    isActive
                      ? "bg-[#1e3a5f]/25 border border-[#1e3a5f]/40 font-medium"
                      : "text-[#a1a1aa] hover:bg-[#1a1a1a] border border-transparent"
                  }`}
    >
      <div className={isActive ? "text-[#06b6d4]" : "text-[#71717a]"}>{icon}</div>
      <p className={`text-sm truncate ${isActive ? "text-[#06b6d4]" : ""}`}>{label}</p>
    </Link>
  );
};
