import { Outlet } from "react-router-dom";
import { useAuthUser, useLogout } from "@/features/auth/api/auth";

export const MainLayout = () => {
  const { data: user } = useAuthUser();
  const logoutMutation = useLogout();

  return (
    <div className="flex h-screen bg-gray-100 overflow-hidden">
      {/* Sidebar */}
      <aside className="w-64 bg-white border-r border-gray-200 flex flex-col">
        <div className="p-4 border-b border-gray-200">
          <h1 className="text-lg font-bold text-gray-800">ITB Chatbot</h1>
          <p className="text-xs text-gray-500">RAG & Local LLM</p>
        </div>

        <div className="flex-1 overflow-y-auto p-4">
          <p className="text-sm text-gray-400 italic">No chat history</p>
        </div>

        {/* Profil & Logout Area */}
        <div className="p-4 border-t border-gray-200 bg-gray-50">
          <div className="mb-3">
            <p className="text-sm font-semibold text-gray-700 truncate">
              {user?.full_name}
            </p>
            <p className="text-xs text-gray-500">
              {user?.identity_number} •{" "}
              <span className="capitalize">{user?.role}</span>
            </p>
          </div>
          <button
            onClick={() => logoutMutation.mutate()}
            disabled={logoutMutation.isPending}
            className="w-full text-sm bg-red-100 text-red-600 py-2 rounded-md hover:bg-red-200 transition disabled:opacity-50 font-medium"
          >
            {logoutMutation.isPending ? "Logging out..." : "Logout"}
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col overflow-hidden">
        <Outlet />
      </main>
    </div>
  );
};
