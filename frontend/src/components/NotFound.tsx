import { useNavigate } from 'react-router-dom';
import { Home, ArrowLeft } from 'lucide-react';
import { APP_COLORS } from '@/utils/constants';

export const NotFound = () => {
  const navigate = useNavigate();

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-[#0a0a0a] px-4">
      <div className="text-center">
        {/* 404 Number */}
        <h1
          className="text-9xl font-bold tracking-tight"
          style={{ color: APP_COLORS.ITB_NAVY }}
        >
          404
        </h1>

        {/* Decorative line */}
        <div
          className="mx-auto my-6 h-1 w-24 rounded-full"
          style={{ backgroundColor: APP_COLORS.ITB_GOLD }}
        />

        {/* Message */}
        <h2 className="text-2xl font-semibold text-white">
          Halaman Tidak Ditemukan
        </h2>
        <p className="mt-3 text-[#a1a1aa]">
          Maaf, halaman yang Anda cari tidak tersedia.
        </p>

        {/* Action Buttons */}
        <div className="mt-8 flex flex-col items-center gap-3 sm:flex-row sm:justify-center">
          <button
            onClick={() => navigate(-1)}
            className="flex items-center gap-2 rounded-lg border border-[#333333] bg-[#1a1a1a] px-5 py-2.5 text-sm font-medium text-[#a1a1aa] shadow-sm transition-all hover:bg-[#222222] hover:shadow active:scale-[0.98]"
          >
            <ArrowLeft className="h-4 w-4" />
            Kembali
          </button>
          <button
            onClick={() => navigate('/chat')}
            className="flex items-center gap-2 rounded-lg px-5 py-2.5 text-sm font-medium text-white shadow-sm transition-all hover:shadow active:scale-[0.98]"
            style={{ backgroundColor: APP_COLORS.ITB_NAVY }}
          >
            <Home className="h-4 w-4" />
            Ke Beranda
          </button>
        </div>
      </div>
    </div>
  );
};