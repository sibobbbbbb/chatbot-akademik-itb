import { Navigate, Outlet } from "react-router-dom";
import { useAuthUser } from "@/features/auth/api/auth";

export const ProtectedRoute = () => {
  const { data: user, isLoading } = useAuthUser();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <p className="text-gray-500 animate-pulse">Verifying session...</p>
      </div>
    );
  }

  // If no user, redirect to login page
  if (!user) {
    return <Navigate to="/login" replace />;
  }

  // If authenticated, render child routes
  return <Outlet />;
};
