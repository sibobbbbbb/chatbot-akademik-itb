import { useNavigate } from 'react-router-dom';
import { Home, ArrowLeft } from 'lucide-react';
import { useI18n } from '@/lib/i18n-context';

export const NotFound = () => {
  const navigate = useNavigate();
  const { t } = useI18n();

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-background px-4">
      <div className="text-center">
        {/* 404 Number */}
        <h1 className="text-9xl font-bold tracking-tight text-primary">
          404
        </h1>

        {/* Decorative line */}
        <div className="mx-auto my-6 h-1 w-24 rounded-full bg-border-strong" />

        {/* Message */}
        <h2 className="text-2xl font-semibold text-foreground">
          {t("notFound.title")}
        </h2>
        <p className="mt-3 text-muted-foreground">
          {t("notFound.body")}
        </p>

        {/* Action Buttons */}
        <div className="mt-8 flex flex-col items-center gap-3 sm:flex-row sm:justify-center">
          <button
            onClick={() => navigate(-1)}
            className="flex items-center gap-2 rounded-lg border border-border bg-background px-5 py-2.5 text-sm font-medium text-foreground-secondary shadow-sm transition-all hover:bg-surface hover:shadow active:scale-[0.98]"
          >
            <ArrowLeft className="h-4 w-4" />
            {t("common.back")}
          </button>
          <button
            onClick={() => navigate('/chat')}
            className="flex items-center gap-2 rounded-lg px-5 py-2.5 text-sm font-medium text-primary-foreground bg-primary shadow-sm transition-all hover:bg-primary-hover hover:shadow active:scale-[0.98]"
          >
            <Home className="h-4 w-4" />
            {t("notFound.home")}
          </button>
        </div>
      </div>
    </div>
  );
};