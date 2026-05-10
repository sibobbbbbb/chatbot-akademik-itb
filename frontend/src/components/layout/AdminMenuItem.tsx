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
                      : "text-[#8a9bb0] hover:bg-[#162030] border border-transparent"
                  }`}
    >
      <div className={isActive ? "text-[#2d9596]" : "text-[#5a7080]"}>{icon}</div>
      <p className={`text-sm truncate ${isActive ? "text-[#2d9596]" : ""}`}>{label}</p>
    </Link>
  );
};
