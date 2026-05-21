import { Navigate, Outlet } from "react-router-dom";
import { useAuthUser } from "@/features/auth/api/auth";
import { Loader2 } from "lucide-react";

export const ProtectedRoute = () => {
  const { data: user, isLoading, isError } = useAuthUser();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0a0a0a]">
        <Loader2 className="h-8 w-8 animate-spin text-[#06b6d4]" />
      </div>
    );
  }

  // If no user, redirect to login page
  if (!user || isError) {
    return <Navigate to="/login" replace />;
  }

  // If authenticated, render child routes
  return <Outlet />;
};
