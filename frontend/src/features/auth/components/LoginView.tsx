import { Navigate } from "react-router-dom";
import { useAuthUser } from "@/features/auth/api/auth";
import { Loader2 } from "lucide-react";

import itbLogo from "@/assets/itb.svg";
import rightIllustration from "@/assets/login-image.webp";
import { APP_COLORS } from "@/utils/constants";

/**
 * Login View - Landing Page
 */
export const LoginView = () => {
  const { data: user, isLoading } = useAuthUser();

  const handleLogin = () => {
    window.location.href = `${import.meta.env.VITE_API_URL}/auth/login/microsoft`;
  };

  // Loading state
  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="flex flex-col items-center gap-4">
          <Loader2
            size={32}
            className="animate-spin"
            style={{ color: APP_COLORS.ITB_NAVY }}
          />
          <p className="text-gray-500 text-sm font-medium">Loading...</p>
        </div>
      </div>
    );
  }

  // Redirect if already authenticated
  if (user) {
    return <Navigate to="/chat" replace />;
  }

  return (
    <div className="min-h-screen flex w-full bg-white overflow-hidden">
      {/* LEFT COLUMN */}
      <div className="w-full lg:w-1/2 flex flex-col justify-center px-8 sm:px-12 lg:px-20 z-20 bg-white shadow-[20px_0_30px_-15px_rgba(0,0,0,0.3)]">
        {/* ITB */}
        <div className="mb-10 lg:mb-12">
          <img
            src={itbLogo}
            alt="ITB Logo"
            className="w-20 h-20 md:w-24 md:h-24 object-contain"
          />
        </div>

        {/* Heading */}
        <h1
          className="text-4xl sm:text-5xl lg:text-6xl font-extrabold leading-tight tracking-tight"
          style={{ color: APP_COLORS.ITB_NAVY }}
        >
          ITB Academic
          <br />
          Knowledge
          <br />
          Retrieval
        </h1>

        {/* Subheading */}
        <p className="mt-6 text-lg sm:text-xl font-medium text-gray-600">
          AI-Powered RAG Chatbot for
          <br />
          Academic Resources
        </p>

        {/* Login Button */}
        <button
          onClick={handleLogin}
          className="mt-10 px-8 py-3.5 rounded-xl font-semibold text-white
                     transition-all duration-200 hover:shadow-lg hover:-translate-y-0.5 active:scale-[0.98]
                     self-start"
          style={{ backgroundColor: APP_COLORS.ITB_NAVY }}
        >
          Login via ITB SSO
        </button>

        {/* Footer Note */}
        <p className="mt-16 text-sm font-medium text-gray-400">
          Powered by RAG & Local LLM
        </p>
      </div>

      {/* RIGHT COLUMN */}
      <div className="hidden lg:flex lg:w-1/2 relative items-center justify-center overflow-hidden z-10">
        <div className="absolute inset-0 bg-linear-to-br from-blue-900/10 to-transparent z-10 pointer-events-none"></div>

        <img
          src={rightIllustration}
          alt="Academic Knowledge Concept"
          className="w-full h-full object-cover object-right scale-[1.05]"
          loading="lazy"
        />
      </div>
    </div>
  );
};