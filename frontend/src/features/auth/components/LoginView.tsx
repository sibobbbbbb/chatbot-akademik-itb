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
      <div className="min-h-screen flex items-center justify-center bg-[#0a0a0a]">
        <div className="flex flex-col items-center gap-4">
          <Loader2
            size={32}
            className="animate-spin"
            style={{ color: APP_COLORS.CYAN }}
          />
          <p className="text-[#71717a] text-sm font-medium">Loading...</p>
        </div>
      </div>
    );
  }

  // Redirect if already authenticated
  if (user) {
    return <Navigate to="/chat" replace />;
  }

  return (
    <>
      {/* ── MOBILE VIEW (hidden on lg+) ──────────────────────────── */}
      <div className="lg:hidden relative min-h-dvh flex flex-col items-center justify-center overflow-hidden bg-gradient-to-b from-[#0a0a0a] via-[#0f1f3d] to-[#0a0a0a]">
        {/* Animated orbs */}
        <div
          className="login-orb login-orb-1 w-72 h-72 bg-[#1e3a5f]/50 top-[-4rem] left-[-4rem]"
        />
        <div
          className="login-orb login-orb-2 w-80 h-80 bg-[#06b6d4]/20 bottom-[-5rem] right-[-5rem]"
        />
        <div
          className="login-orb login-orb-3 w-56 h-56 bg-[#1e3a5f]/30 top-[40%] right-[-2rem]"
        />

        {/* Glassmorphism card */}
        <div className="relative z-10 w-full max-w-sm mx-6 bg-white/5 backdrop-blur-md border border-white/10 rounded-3xl p-8 flex flex-col items-center gap-6 shadow-2xl">
          <img
            src={itbLogo}
            alt="ITB Logo"
            className="w-20 h-20 object-contain drop-shadow-lg"
          />

          <div className="text-center">
            <h1 className="text-2xl font-extrabold text-white leading-tight tracking-tight">
              Chatbot Akademik ITB
            </h1>
            <p className="mt-2 text-sm text-[#a1a1aa]">
              Asisten akademik berbasis AI untuk civitas ITB
            </p>
          </div>

          {/* Microsoft SSO button */}
          <button
            onClick={handleLogin}
            className="w-full flex items-center justify-center gap-3 px-6 py-3.5 bg-[#1e3a5f] hover:bg-[#1e3a5f]/80 active:scale-[0.98] text-white rounded-xl font-semibold text-sm transition-all duration-200 shadow-lg"
          >
            {/* Microsoft icon */}
            <svg width="18" height="18" viewBox="0 0 21 21" fill="none" aria-hidden="true">
              <rect x="1" y="1" width="9" height="9" fill="#f25022"/>
              <rect x="11" y="1" width="9" height="9" fill="#7fba00"/>
              <rect x="1" y="11" width="9" height="9" fill="#00a4ef"/>
              <rect x="11" y="11" width="9" height="9" fill="#ffb900"/>
            </svg>
            Login dengan Microsoft SSO
          </button>
        </div>

        <p className="absolute bottom-6 text-xs text-[#71717a]">
          Powered by RAG &amp; Local LLM
        </p>
      </div>

      {/* ── DESKTOP VIEW (hidden below lg) ──────────────────────── */}
      <div className="hidden lg:flex min-h-screen w-full bg-[#0a0a0a] overflow-hidden">
        {/* LEFT COLUMN */}
        <div className="w-1/2 flex flex-col justify-center px-12 lg:px-20 z-20 bg-[#0a0a0a] shadow-[20px_0_40px_-10px_rgba(0,0,0,0.8)]">
          <div className="mb-10 lg:mb-12">
            <img
              src={itbLogo}
              alt="ITB Logo"
              className="w-20 h-20 md:w-24 md:h-24 object-contain"
            />
          </div>

          <h1
            className="text-5xl lg:text-6xl font-extrabold leading-tight tracking-tight"
            style={{ color: APP_COLORS.ITB_NAVY }}
          >
            ITB Academic
            <br />
            Knowledge
            <br />
            Retrieval
          </h1>

          <p className="mt-6 text-xl font-medium text-[#a1a1aa]">
            AI-Powered RAG Chatbot for
            <br />
            Academic Resources
          </p>

          <button
            onClick={handleLogin}
            className="mt-10 px-8 py-3.5 rounded-xl font-semibold text-white
                       transition-all duration-200 hover:shadow-lg hover:-translate-y-0.5 active:scale-[0.98]
                       self-start"
            style={{ backgroundColor: APP_COLORS.ITB_NAVY }}
          >
            Login via ITB SSO
          </button>

          <p className="mt-16 text-sm font-medium text-[#71717a]">
            Powered by RAG &amp; Local LLM
          </p>
        </div>

        {/* RIGHT COLUMN */}
        <div className="w-1/2 relative flex items-center justify-center overflow-hidden z-10">
          <div className="absolute inset-0 bg-linear-to-br from-blue-900/10 to-transparent z-10 pointer-events-none" />
          <img
            src={rightIllustration}
            alt="Academic Knowledge Concept"
            className="w-full h-full object-cover object-right scale-[1.05]"
            loading="lazy"
          />
        </div>
      </div>
    </>
  );
};