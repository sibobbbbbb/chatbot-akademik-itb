import { useNavigate } from 'react-router-dom';
import { Home, ArrowLeft } from 'lucide-react';

export const NotFound = () => {
  const navigate = useNavigate();

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-white px-4">
      <div className="text-center">
        {/* 404 Number */}
        <h1
          className="text-9xl font-bold tracking-tight"
          style={{ color: "#171717" }}
        >
          404
        </h1>

        {/* Decorative line */}
        <div
          className="mx-auto my-6 h-1 w-24 rounded-full"
          style={{ backgroundColor: "#d1d5db" }}
        />

        {/* Message */}
        <h2 className="text-2xl font-semibold text-[#0d0d0d]">
          Halaman Tidak Ditemukan
        </h2>
        <p className="mt-3 text-[#6b7280]">
          Maaf, halaman yang Anda cari tidak tersedia.
        </p>

        {/* Action Buttons */}
        <div className="mt-8 flex flex-col items-center gap-3 sm:flex-row sm:justify-center">
          <button
            onClick={() => navigate(-1)}
            className="flex items-center gap-2 rounded-lg border border-[#e3e3e3] bg-white px-5 py-2.5 text-sm font-medium text-[#3f3f46] shadow-sm transition-all hover:bg-[#f9f9f9] hover:shadow active:scale-[0.98]"
          >
            <ArrowLeft className="h-4 w-4" />
            Kembali
          </button>
          <button
            onClick={() => navigate('/chat')}
            className="flex items-center gap-2 rounded-lg px-5 py-2.5 text-sm font-medium text-white shadow-sm transition-all hover:shadow active:scale-[0.98]"
            style={{ backgroundColor: "#171717" }}
          >
            <Home className="h-4 w-4" />
            Ke Beranda
          </button>
        </div>
      </div>
    </div>
  );
};