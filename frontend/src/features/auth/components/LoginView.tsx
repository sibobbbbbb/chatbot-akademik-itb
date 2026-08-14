import { Navigate } from "react-router-dom";
import { useAuthUser } from "@/features/auth/api/auth";
import { Loader2 } from "lucide-react";
import { useI18n } from "@/lib/i18n-context";
import itbLogo from "@/assets/itb.svg";
import aulaBarat from "@/assets/itb-aula-barat.webp";

const MicrosoftIcon = () => (
  <svg width="16" height="16" viewBox="0 0 21 21" fill="none" aria-hidden="true">
    <rect x="1" y="1" width="9" height="9" fill="#f25022" />
    <rect x="11" y="1" width="9" height="9" fill="#7fba00" />
    <rect x="1" y="11" width="9" height="9" fill="#00a4ef" />
    <rect x="11" y="11" width="9" height="9" fill="#ffb900" />
  </svg>
);

/**
 * A real answer from the indexed corpus, shown with the citation the assistant
 * actually returns. Labelled as a sample rather than dressed up as a live
 * session — the page shouldn't claim activity it doesn't have.
 */
const AnswerSpecimen = () => {
  const { t } = useI18n();
  return (
  <figure className="border-l-2 border-itb pl-5 sm:pl-6">
    <figcaption className="text-[11px] font-medium uppercase tracking-[0.14em] text-faint-foreground">
      {t("auth.specimenLabel")}
    </figcaption>

    {/* Smaller on a phone: the quote is proof, not the headline, and at the
        desktop size it out-shouts the sign-in button it sits under. */}
    <blockquote className="hanging-quote mt-3 sm:mt-4 font-serif text-lg sm:text-2xl leading-snug text-foreground">
      &ldquo;Beban belajar minimal Program Sarjana adalah 144 (seratus empat
      puluh empat) SKS.&rdquo;
    </blockquote>

    <div className="mt-4 sm:mt-5 border-t border-border pt-3.5 sm:pt-4">
      <p className="text-sm font-medium text-itb">
        Peraturan Rektor ITB No. 30 Tahun 2026
      </p>
      <p className="mt-1 text-sm text-muted-foreground">
        BAB II &middot; Pasal 2 Ayat (2)
      </p>
    </div>
  </figure>
  );
};

export const LoginView = () => {
  const { data: user, isLoading } = useAuthUser();
  const { t } = useI18n();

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
    <div className="relative min-h-dvh flex flex-col bg-background text-foreground">
      {/* Aula Barat as a faint watermark, anchored to the foot of the page so the
          roofline sits behind the content rather than competing with it. */}
      <div aria-hidden className="pointer-events-none absolute inset-0 overflow-hidden">
        <img
          src={aulaBarat}
          alt=""
          className="absolute bottom-0 left-1/2 -translate-x-1/2 w-full min-w-[70rem]
                     opacity-[0.10] dark:opacity-[0.15]"
          style={{
            // Without this the photo's top edge lands as a hard rule across the page.
            maskImage: "linear-gradient(to bottom, transparent, black 55%)",
            WebkitMaskImage: "linear-gradient(to bottom, transparent, black 55%)",
          }}
        />
      </div>

      {/* ── Masthead ── */}
      <header className="relative border-b border-border">
        <div className="mx-auto w-full max-w-5xl px-6 py-5 flex items-center gap-3.5">
          <img
            src={itbLogo}
            alt=""
            className="w-10 h-10 object-contain shrink-0"
          />
          <div>
            <p className="font-serif text-[15px] leading-tight text-foreground">
              {t("auth.institution")}
            </p>
            <p className="text-xs text-muted-foreground mt-0.5">
              {t("auth.product")}
            </p>
          </div>
        </div>
      </header>

      {/* ── Sign in ── */}
      <main className="relative flex-1 flex items-center">
        <div className="mx-auto w-full max-w-5xl px-6 py-10 sm:py-20">
          <div className="grid gap-10 sm:gap-14 lg:grid-cols-[minmax(0,1fr)_minmax(0,24rem)] lg:gap-20 lg:items-center">
            <div>
              <h1 className="font-serif text-[2rem] sm:text-[2.6rem] leading-[1.15] tracking-[-0.01em] text-balance">
                {t("auth.headline")}
              </h1>

              {/* Who it is for, twice over: this line and the address hint under
                  the button say the same thing, and the hint says it usefully.
                  On a phone only the useful one survives. */}
              <p className="mt-5 hidden sm:block text-base text-muted-foreground max-w-md leading-relaxed">
                {t("auth.audience")}
              </p>

              <button
                onClick={handleLogin}
                className="mt-7 sm:mt-9 inline-flex items-center gap-2.5 rounded-lg bg-itb
                           px-5 py-3 text-[15px] font-medium text-white dark:text-[#10233f]
                           hover:opacity-90 active:opacity-80 transition-opacity"
              >
                <MicrosoftIcon />
                {t("auth.signIn")}
              </button>

              <p className="mt-3.5 text-sm text-faint-foreground">
                {t("auth.addressHint")}
              </p>
            </div>

            <div>
              <AnswerSpecimen />
              {/* The citation above already shows where answers come from. */}
              <p className="mt-6 hidden sm:block text-sm text-faint-foreground">
                {t("auth.corpusNote")}
              </p>
            </div>
          </div>
        </div>
      </main>

      {/* ── Footer ── */}
      <footer className="relative border-t border-border">
        <div className="mx-auto w-full max-w-5xl px-6 py-5 flex flex-wrap gap-x-6 gap-y-1 justify-between text-xs text-faint-foreground">
          <p>&copy; 2026 {t("auth.institution")}</p>
          {/* Street address is the one line here nobody needs on a phone. The
              photo credit stays at every width — the background is CC BY-SA
              and attribution is a condition of using it, not decoration. */}
          <p className="hidden sm:block">{t("auth.address")}</p>
          <p className="basis-full sm:basis-auto">
            {t("auth.photoCredit")}
          </p>
        </div>
      </footer>
    </div>
  );
};
