import { Navigate } from "react-router-dom";
import { useAuthUser } from "@/features/auth/api/auth";
import { Loader2, BookOpen, Users, Zap, GraduationCap, Bot, ChevronDown } from "lucide-react";
import itbLogo from "@/assets/itb.svg";

const FEATURES = [
  { icon: <BookOpen size={14} />, label: "Dokumen Resmi ITB" },
  { icon: <Users size={14} />, label: "Seluruh Civitas ITB" },
  { icon: <Zap size={14} />, label: "Berbasis AI & RAG" },
];

const MicrosoftIcon = () => (
  <svg width="18" height="18" viewBox="0 0 21 21" fill="none" aria-hidden="true">
    <rect x="1" y="1" width="9" height="9" fill="#f25022" />
    <rect x="11" y="1" width="9" height="9" fill="#7fba00" />
    <rect x="1" y="11" width="9" height="9" fill="#00a4ef" />
    <rect x="11" y="11" width="9" height="9" fill="#ffb900" />
  </svg>
);

const ChatPreview = () => (
  <div className="relative w-full max-w-[380px] mx-auto login-float">
    <div className="relative bg-[#111822] border border-[#1e2d3d] rounded-2xl overflow-hidden shadow-2xl">
      {/* Header */}
      <div className="px-4 py-3 bg-[#0d1420] border-b border-[#192435] flex items-center gap-3">
        <div className="w-7 h-7 rounded-full bg-[#1e3a5f]/60 border border-[#1e3a5f]/80 flex items-center justify-center shrink-0">
          <Bot size={13} className="text-[#7ab8c8]" />
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-xs font-semibold text-[#e8e0d4]">ITB Chatbot</p>
          <p className="text-[10px] text-emerald-500 flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 inline-block" />
            Online
          </p>
        </div>
        <ChevronDown size={14} className="text-[#3a4d5e]" />
      </div>

      {/* Messages */}
      <div className="p-4 space-y-4 text-[13px]">
        {/* User */}
        <div className="flex justify-end">
          <div className="bg-[#1e3a5f] text-[#e8e0d4] px-3.5 py-2.5 rounded-2xl rounded-tr-sm max-w-[78%] leading-relaxed">
            Berapa maks SKS yang bisa diambil per semester?
          </div>
        </div>

        {/* Bot */}
        <div className="flex gap-2.5">
          <div className="w-6 h-6 rounded-full bg-[#1e3a5f]/40 border border-[#1e3a5f]/60 flex items-center justify-center shrink-0 mt-0.5">
            <Bot size={11} className="text-[#7ab8c8]" />
          </div>
          <div className="bg-[#162030] border border-[#1e2d3d] text-[#c8c0b4] px-3.5 py-3 rounded-2xl rounded-tl-sm max-w-[82%] leading-relaxed">
            <p>
              Maks SKS per semester adalah{" "}
              <span className="text-[#e8e0d4] font-semibold">24 SKS</span> untuk IPK ≥ 3.00, dan{" "}
              <span className="text-[#e8e0d4] font-semibold">20 SKS</span> untuk IPK di bawahnya.
            </p>
            <div className="mt-3 pt-2.5 border-t border-[#1e2d3d] flex items-center gap-1.5 text-[11px] text-[#5a7080]">
              <div className="w-4 h-4 rounded bg-[#1e3a5f]/40 flex items-center justify-center shrink-0">
                <BookOpen size={9} className="text-[#7ab8c8]" />
              </div>
              <span className="truncate">Peraturan Akademik ITB</span>
              <span className="ml-auto text-[#2d9596] font-semibold shrink-0">94%</span>
            </div>
          </div>
        </div>

        {/* Typing */}
        <div className="flex gap-2.5 items-center">
          <div className="w-6 h-6 rounded-full bg-[#1e3a5f]/40 border border-[#1e3a5f]/60 flex items-center justify-center shrink-0">
            <Bot size={11} className="text-[#7ab8c8]" />
          </div>
          <div className="bg-[#162030] border border-[#1e2d3d] px-3.5 py-3 rounded-2xl rounded-tl-sm flex gap-1 items-center">
            <span className="typing-dot w-1.5 h-1.5 rounded-full bg-[#2d9596]/80" />
            <span className="typing-dot w-1.5 h-1.5 rounded-full bg-[#2d9596]/80" />
            <span className="typing-dot w-1.5 h-1.5 rounded-full bg-[#2d9596]/80" />
          </div>
        </div>
      </div>

      {/* Input bar */}
      <div className="px-4 py-3 border-t border-[#192435] bg-[#0d1420]">
        <div className="flex items-center gap-2 px-3 py-2 bg-[#111822] border border-[#1e2d3d] rounded-xl">
          <span className="text-[12px] text-[#3a4d5e] flex-1">Tanyakan sesuatu...</span>
          <div className="w-6 h-6 rounded-lg bg-[#1e3a5f] flex items-center justify-center shrink-0">
            <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="#7ab8c8" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <line x1="22" y1="2" x2="11" y2="13" />
              <polygon points="22 2 15 22 11 13 2 9 22 2" />
            </svg>
          </div>
        </div>
      </div>
    </div>

    <div className="absolute -top-3 -right-3 bg-[#1e3a5f] text-[#a8c8d8] text-[10px] font-bold px-2.5 py-1 rounded-full border border-[#2d5070] select-none">
      LIVE PREVIEW
    </div>
  </div>
);

export const LoginView = () => {
  const { data: user, isLoading } = useAuthUser();

  const handleLogin = () => {
    window.location.href = `${import.meta.env.VITE_API_URL}/auth/login/microsoft`;
  };

  if (isLoading) {
    return (
      <div className="min-h-dvh flex items-center justify-center bg-[#0f1419]">
        <Loader2 size={28} className="animate-spin text-[#2d9596]" />
      </div>
    );
  }

  if (user) return <Navigate to="/chat" replace />;

  return (
    <div className="min-h-dvh bg-[#0f1419] text-[#e8e0d4] overflow-x-hidden relative flex flex-col">
      {/* Subtle dot grid texture */}
      <div className="absolute inset-0 bg-dot-grid pointer-events-none" />

      {/* Very subtle top vignette — no animated orbs */}
      <div className="absolute top-0 inset-x-0 h-64 bg-linear-to-b from-[#1e3a5f]/8 to-transparent pointer-events-none" />

      {/* ── Top nav ── */}
      <header className="relative z-10 px-6 md:px-12 py-5 flex items-center justify-between border-b border-[#192435]">
        <div className="flex items-center gap-3">
          <img src={itbLogo} alt="ITB Logo" className="w-9 h-9 object-contain" />
          <div className="hidden sm:block">
            <p className="text-sm font-semibold text-[#e8e0d4] leading-none">
              Institut Teknologi Bandung
            </p>
            <p className="text-[11px] text-[#5a7080] mt-0.5">Sistem Informasi Akademik</p>
          </div>
        </div>
        {/* <div className="flex items-center gap-2 px-3 py-1.5 bg-emerald-900/30 border border-emerald-800/40 rounded-full">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 shrink-0" />
          <span className="text-xs text-emerald-500 font-medium">Sistem Online</span>
        </div> */}
      </header>

      {/* ── Hero ── */}
      <main className="relative z-10 flex-1 flex items-center">
        <div className="w-full max-w-7xl mx-auto px-6 md:px-12 py-10 lg:py-16">
          <div className="grid lg:grid-cols-[1.1fr_0.9fr] gap-12 xl:gap-20 items-center">

            {/* LEFT */}
            <div className="flex flex-col gap-7 animate-in fade-in slide-in-from-bottom-4 duration-700">

              {/* Badge */}
              <div className="inline-flex items-center gap-2 self-start px-3.5 py-1.5 bg-[#1e3a5f]/25 border border-[#1e3a5f]/50 rounded-full">
                <GraduationCap size={13} className="text-[#a8c8d8]" />
                <span className="text-xs font-medium text-[#a8c8d8]">
                  Sistem Informasi Akademik ITB
                </span>
              </div>

              {/* Headline */}
              <div>
                <h1 className="text-4xl sm:text-5xl lg:text-6xl xl:text-[4.25rem] font-black leading-[1.05] tracking-tight text-[#f0ebe4]">
                  Chatbot
                  <br />
                  <span className="login-gradient-text">Akademik ITB</span>
                </h1>
                <p className="mt-5 text-base sm:text-lg text-[#8a9bb0] max-w-lg leading-relaxed">
                  Jawab pertanyaan seputar peraturan, panduan, dan regulasi akademik ITB
                  berdasarkan dokumen resmi.
                </p>
              </div>

              {/* Feature chips */}
              <div className="flex flex-wrap gap-2.5">
                {FEATURES.map((f) => (
                  <div
                    key={f.label}
                    className="flex items-center gap-2 px-3.5 py-2 bg-[#111822] border border-[#1e2d3d] rounded-xl text-sm text-[#8a9bb0] hover:border-[#2d4060] hover:text-[#a8c8d8] transition-colors"
                  >
                    <span className="text-[#2d9596]">{f.icon}</span>
                    {f.label}
                  </div>
                ))}
              </div>

              {/* CTA */}
              <div className="flex flex-col gap-3 pt-1">
                <button
                  onClick={handleLogin}
                  className="flex items-center justify-center gap-3 w-full sm:w-auto sm:self-start
                             px-8 py-4 bg-[#f0ebe4] text-[#0f1419] font-bold rounded-2xl text-base
                             hover:bg-white active:scale-[0.98] transition-all duration-200
                             shadow-lg shadow-black/30"
                >
                  <MicrosoftIcon />
                  Masuk dengan Microsoft SSO
                </button>
                <p className="text-xs text-[#5a7080]">
                  Tersedia untuk mahasiswa, dosen, dan tenaga kependidikan ITB
                </p>
              </div>
            </div>

            {/* RIGHT: Chat preview — desktop only */}
            <div className="hidden lg:flex items-center justify-center animate-in fade-in slide-in-from-bottom-4 duration-700">
              <ChatPreview />
            </div>
          </div>
        </div>
      </main>

      {/* ── Footer ── */}
      <footer className="relative z-10 px-6 md:px-12 py-4 border-t border-[#192435] flex items-center justify-center">
        <p className="text-xs text-[#5a7080] ">© 2026 Institut Teknologi Bandung</p>
      </footer>
    </div>
  );
};
