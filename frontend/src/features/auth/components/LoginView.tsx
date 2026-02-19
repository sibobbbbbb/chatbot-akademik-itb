import { Navigate } from "react-router-dom";
import { useAuthUser } from "@/features/auth/api/auth";

export const LoginView = () => {
  const { data: user, isLoading } = useAuthUser();

  const handleLogin = () => {
    window.location.href = `${import.meta.env.VITE_API_URL}/auth/login/microsoft`;
  };

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <p className="text-gray-500 animate-pulse">Loading...</p>
      </div>
    );
  }

  if (user) {
    return <Navigate to="/chat" replace />;
  }

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-gray-50 p-4">
      <div className="bg-white p-8 rounded-xl shadow-md text-center max-w-sm w-full border border-gray-100">
        <h1 className="text-2xl font-bold mb-2 text-gray-800">
          ITB Chatbot System
        </h1>
        <p className="text-gray-500 text-sm mb-8">
          Please login using your academic credentials.
        </p>

        <button
          onClick={handleLogin}
          className="w-full bg-blue-600 text-white font-semibold py-2 px-4 rounded hover:bg-blue-700 transition shadow-sm"
        >
          Login via Microsoft SSO
        </button>
      </div>
    </div>
  );
};
