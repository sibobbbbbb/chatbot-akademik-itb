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
                      ? "bg-blue-50 border border-blue-100 text-blue-700 font-medium"
                      : "text-gray-700 hover:bg-gray-50 border border-transparent"
                  }`}
    >
      <div className={isActive ? "text-blue-600" : "text-gray-400"}>{icon}</div>
      <p className="text-sm truncate">{label}</p>
    </Link>
  );
};
