import { Navigate } from "react-router-dom";
import { useAuthUser } from "@/features/auth/api/auth";
import { Loader2, BookOpen, Users, Zap, GraduationCap, Bot, ChevronDown, Sparkles } from "lucide-react";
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
  <div className="relative w-full max-w-95 mx-auto login-float">
    <div className="relative bg-background border border-border rounded-2xl overflow-hidden shadow-2xl shadow-black/10">
      {/* Header */}
      <div className="px-4 py-3 bg-surface border-b border-border flex items-center gap-3">
        <div className="w-7 h-7 rounded-full bg-black/5 dark:bg-white/5 border border-black/10 dark:border-white/10 flex items-center justify-center shrink-0">
          <Bot size={13} className="text-foreground-secondary" />
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-xs font-semibold text-foreground">ITB Chatbot</p>
          <p className="text-[10px] text-emerald-600 dark:text-emerald-400 flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 inline-block" />
            Online
          </p>
        </div>
        <ChevronDown size={14} className="text-faint-foreground" />
      </div>

      {/* Messages */}
      <div className="p-4 space-y-4 text-[13px]">
        {/* User */}
        <div className="flex justify-end">
          <div className="bg-bubble text-foreground px-3.5 py-2.5 rounded-2xl max-w-[78%] leading-relaxed">
            Berapa maks SKS yang bisa diambil per semester?
          </div>
        </div>

        {/* Bot — plain text, matches real chat styling */}
        <div className="flex gap-2.5">
          <Sparkles size={14} strokeWidth={1.75} className="shrink-0 mt-0.5" style={{ color: "var(--color-accent)" }} />
          <div className="min-w-0">
            <p className="text-foreground">
              Maks SKS per semester adalah{" "}
              <span className="font-semibold">24 SKS</span> untuk IPK ≥ 3.00, dan{" "}
              <span className="font-semibold">20 SKS</span> untuk IPK di bawahnya.
            </p>
            <div className="mt-2.5 pt-2 border-t border-border flex items-center gap-1.5 text-[11px] text-foreground-secondary">
              <BookOpen size={11} />
              <span className="truncate">Peraturan Akademik ITB</span>
            </div>
          </div>
        </div>

        {/* Typing */}
        <div className="flex gap-2.5 items-center">
          <Sparkles size={14} strokeWidth={1.75} className="shrink-0" style={{ color: "var(--color-accent)" }} />
          <div className="flex gap-1 items-center">
            <span className="typing-dot w-1.5 h-1.5 rounded-full bg-accent/80" />
            <span className="typing-dot w-1.5 h-1.5 rounded-full bg-accent/80" />
            <span className="typing-dot w-1.5 h-1.5 rounded-full bg-accent/80" />
          </div>
        </div>
      </div>

      {/* Input bar */}
      <div className="px-4 py-3 border-t border-border bg-surface">
        <div className="flex items-center gap-2 px-3 py-2 bg-subtle rounded-xl">
          <span className="text-[12px] text-faint-foreground flex-1">Tanyakan sesuatu...</span>
          <div className="w-6 h-6 rounded-lg bg-primary flex items-center justify-center shrink-0">
            <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="var(--color-primary-foreground)" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <line x1="22" y1="2" x2="11" y2="13" />
              <polygon points="22 2 15 22 11 13 2 9 22 2" />
            </svg>
          </div>
        </div>
      </div>
    </div>

    <div className="absolute -top-3 -right-3 bg-primary text-primary-foreground text-[10px] font-bold px-2.5 py-1 rounded-full select-none shadow-lg shadow-black/20">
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
      <div className="min-h-dvh flex items-center justify-center bg-background">
        <Loader2 size={28} className="animate-spin text-foreground" />
      </div>
    );
  }

  if (user) return <Navigate to="/chat" replace />;

  return (
    <div className="min-h-dvh bg-background text-foreground overflow-x-hidden relative flex flex-col">
      {/* Subtle dot grid texture */}
      <div className="absolute inset-0 bg-dot-grid pointer-events-none" />

      {/* Very subtle top vignette — no animated orbs */}
      <div className="absolute top-0 inset-x-0 h-64 bg-linear-to-b from-black/3 dark:from-white/3 to-transparent pointer-events-none" />

      {/* ── Top nav ── */}
      <header className="relative z-10 px-6 md:px-12 py-5 flex items-center justify-between border-b border-border">
        <div className="flex items-center gap-3">
          <img src={itbLogo} alt="ITB Logo" className="w-12 h-12 object-contain" />
          <div className="hidden sm:block">
            <p className="text-sm font-semibold text-foreground leading-none">
              Institut Teknologi Bandung
            </p>
            <p className="text-[11px] text-muted-foreground mt-0.5">Sistem Informasi Akademik</p>
          </div>
        </div>
      </header>

      {/* ── Hero ── */}
      <main className="relative z-10 flex-1 flex items-center">
        <div className="w-full max-w-7xl mx-auto px-6 md:px-12 py-10 lg:py-16">
          <div className="grid lg:grid-cols-[1.1fr_0.9fr] gap-12 xl:gap-20 items-center">

            {/* LEFT */}
            <div className="flex flex-col gap-7 animate-in fade-in slide-in-from-bottom-4 duration-700">

              {/* Badge */}
              <div className="inline-flex items-center gap-2 self-start px-3.5 py-1.5 bg-black/5 dark:bg-white/5 border border-black/10 dark:border-white/10 rounded-full">
                <GraduationCap size={13} className="text-foreground-secondary" />
                <span className="text-xs font-medium text-foreground-secondary">
                  Sistem Informasi Akademik ITB
                </span>
              </div>

              {/* Headline */}
              <div>
                <h1 className="flex items-start gap-3 text-4xl sm:text-5xl lg:text-6xl xl:text-[4.25rem] font-black leading-[1.05] tracking-tight text-foreground">
                  <Sparkles size={40} strokeWidth={1.75} className="shrink-0 mt-2 sm:mt-3" style={{ color: "var(--color-accent)" }} />
                  <span>
                    Chatbot
                    <br />
                    Akademik ITB
                  </span>
                </h1>
                <p className="mt-5 text-base sm:text-lg text-foreground-secondary max-w-lg leading-relaxed">
                  Jawab pertanyaan seputar peraturan, panduan, dan regulasi akademik ITB
                  berdasarkan dokumen resmi.
                </p>
              </div>

              {/* Feature chips */}
              <div className="flex flex-wrap gap-2.5">
                {FEATURES.map((f) => (
                  <div
                    key={f.label}
                    className="flex items-center gap-2 px-3.5 py-2 bg-background border border-border rounded-xl text-sm text-foreground-secondary hover:border-border-strong hover:bg-surface transition-colors"
                  >
                    <span className="text-foreground-secondary">{f.icon}</span>
                    {f.label}
                  </div>
                ))}
              </div>

              {/* CTA */}
              <div className="flex flex-col gap-3 pt-1">
                <button
                  onClick={handleLogin}
                  className="flex items-center justify-center gap-3 w-full sm:w-auto sm:self-start
                             px-8 py-4 bg-primary text-primary-foreground font-bold rounded-2xl text-base
                             hover:bg-primary-hover active:scale-[0.98] transition-all duration-200
                             shadow-lg shadow-black/20"
                >
                  <MicrosoftIcon />
                  Masuk dengan Microsoft SSO
                </button>
                <p className="text-xs text-faint-foreground">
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
      <footer className="relative z-10 px-6 md:px-12 py-4 border-t border-border flex items-center justify-center">
        <p className="text-xs text-faint-foreground">© 2026 Institut Teknologi Bandung</p>
      </footer>
    </div>
  );
};
