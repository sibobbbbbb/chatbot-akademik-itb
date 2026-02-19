import { Navigate } from 'react-router-dom';
import { useAuthUser } from '@/features/auth/api/auth';
import { Loader2 } from 'lucide-react';
import itbLogo from '@/assets/itb.png';
import landingBg from '@/assets/LandingPage.png';
import { APP_COLORS } from '@/utils/constants';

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
      <div className="min-h-screen flex items-center justify-center bg-gray-100">
        <div className="flex flex-col items-center gap-4">
          <Loader2 size={32} className="animate-spin" style={{ color: APP_COLORS.ITB_NAVY }} />
          <p className="text-gray-500 text-sm">Loading...</p>
        </div>
      </div>
    );
  }

  // Redirect if already authenticated
  if (user) {
    return <Navigate to="/chat" replace />;
  }

  return (
    <div
      className="min-h-screen bg-cover bg-center bg-no-repeat relative"
      style={{ backgroundImage: `url(${landingBg})` }}
    >
      {/* Mobile Overlay */}
      <div className="absolute inset-0 bg-white/95 md:bg-transparent" />

      {/* Content Container - Left aligned */}
      <div className="relative w-full md:w-1/2 lg:w-[45%] min-h-screen flex flex-col justify-center px-8 sm:px-12 lg:px-24">
        {/* ITB Logo */}
        <div className="mb-12">
          <img
            src={itbLogo}
            alt="ITB Logo"
            className="w-20 h-20 md:w-24 md:h-24 object-contain"
            style={{ mixBlendMode: 'multiply' }}
          />
        </div>

        {/* Heading */}
        <h1
          className="text-4xl sm:text-5xl lg:text-6xl font-extrabold leading-tight"
          style={{ color: APP_COLORS.ITB_NAVY }}
        >
          ITB Academic
          <br />
          Knowledge
          <br />
          Retrieval
        </h1>

        {/* Subheading */}
        <p
          className="mt-6 text-lg sm:text-xl font-medium"
          style={{ color:APP_COLORS.ITB_NAVY }}
        >
          AI-Powered RAG Chatbot for
          <br />
          Academic Resources
        </p>

        {/* Login Button */}
        <button
          onClick={handleLogin}
          className="mt-8 px-8 py-3 rounded-xl font-semibold text-white
                     transition-all duration-200 hover:shadow-lg active:scale-[0.98]
                     self-start"
          style={{ backgroundColor: APP_COLORS.ITB_NAVY }}
        >
          Login via ITB SSO
        </button>

        {/* Footer Note */}
        <p className="mt-12 text-sm opacity-60" style={{ color: APP_COLORS.ITB_NAVY }}>
          Powered by RAG & Local LLM
        </p>
      </div>
    </div>
  );
};