import { Navigate, Outlet } from "react-router-dom";
import { Loader2 } from "lucide-react";
import { useAuthUser } from "@/features/auth/api/auth";

export const AdminRoute = () => {
  const { data: user, isLoading, isError } = useAuthUser();

  if (isLoading) {
    return (
      <div className="flex h-screen items-center justify-center bg-background">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  // Not authenticated
  if (!user || isError) {
    return <Navigate to="/login" replace />;
  }

  // Authenticated but not admin
  if (!user.is_admin) {
    return <Navigate to="/" replace />;
  }

  return <Outlet />;
};
