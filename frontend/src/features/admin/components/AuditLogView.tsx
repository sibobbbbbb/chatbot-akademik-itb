import {
  Loader2,
  Shield,
  CheckCircle,
  XCircle,
  AlertTriangle,
  Info,
} from "lucide-react";
import { useAuditLogs } from "../api/useAdminQueries";
import { type AuditLogStatus } from "../types";

export const AuditLogView = () => {
  const { data: response, isLoading } = useAuditLogs(0, 100);

  // Helper for status badge (Success, Error, Warning, Info)
  const getStatusDisplay = (status: AuditLogStatus) => {
    switch (status) {
      case "SUCCESS":
        return {
          color: "bg-emerald-50 text-emerald-700 border-emerald-200",
          icon: <CheckCircle size={14} />,
        };
      case "ERROR":
        return {
          color: "bg-red-50 text-red-700 border-red-200",
          icon: <XCircle size={14} />,
        };
      case "WARNING":
        return {
          color: "bg-amber-50 text-amber-700 border-amber-200",
          icon: <AlertTriangle size={14} />,
        };
      default:
        return {
          color: "bg-blue-50 text-blue-700 border-blue-200",
          icon: <Info size={14} />,
        };
    }
  };

  // Helper for action badge color
  const getActionColor = (action: string) => {
    switch (action.toUpperCase()) {
      case "POST":
        return "text-green-700 bg-green-100";
      case "DELETE":
        return "text-red-700 bg-red-100";
      case "PUT":
      case "PATCH":
        return "text-amber-700 bg-amber-100";
      case "GET":
        return "text-blue-700 bg-blue-100";
      default:
        return "text-gray-700 bg-gray-100";
    }
  };

  return (
    <div className="p-6 max-w-7xl mx-auto flex flex-col h-full overflow-hidden">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-3">
          <Shield className="text-slate-600" />
          Audit Logs (Activity History)
        </h1>
        <p className="text-sm text-gray-500 mt-1">
          Monitor all administrative actions, access to critical endpoints, and
          system errors.
        </p>
      </div>

      <div className="bg-white rounded-2xl border border-gray-200 shadow-sm flex-1 overflow-hidden flex flex-col">
        <div className="overflow-x-auto flex-1">
          <table className="w-full text-left text-sm whitespace-nowrap">
            <thead className="bg-gray-50 text-gray-600 font-medium sticky top-0 border-b border-gray-200 z-10">
              <tr>
                <th className="py-3 px-4 w-48">Timestamp (UTC)</th>
                <th className="py-3 px-4">User (NIM/Email)</th>
                <th className="py-3 px-4">Action & Endpoint</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 w-1/3">Additional Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {isLoading && (
                <tr>
                  <td colSpan={5} className="py-12 text-center">
                    <Loader2 className="animate-spin h-8 w-8 text-slate-600 mx-auto" />
                    <p className="text-gray-500 mt-2">
                      Loading activity history...
                    </p>
                  </td>
                </tr>
              )}

              {response?.data.map((log) => {
                const statusInfo = getStatusDisplay(log.status);
                return (
                  <tr
                    key={log.id}
                    className="hover:bg-gray-50/50 transition-colors"
                  >
                    <td className="py-3 px-4 text-gray-500 text-xs">
                      {new Date(log.timestamp).toLocaleString("en-US", {
                        year: "numeric",
                        month: "short",
                        day: "numeric",
                        hour: "2-digit",
                        minute: "2-digit",
                        second: "2-digit",
                      })}
                    </td>
                    <td className="py-3 px-4">
                      <span className="font-medium text-gray-800">
                        {log.user_identity}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-2">
                        <span
                          className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase tracking-wider ${getActionColor(log.action)}`}
                        >
                          {log.action}
                        </span>
                        <span
                          className="text-gray-600 font-mono text-xs"
                          title={log.endpoint}
                        >
                          {log.endpoint.length > 30
                            ? log.endpoint.substring(0, 30) + "..."
                            : log.endpoint}
                        </span>
                      </div>
                    </td>
                    <td className="py-3 px-4">
                      <span
                        className={`inline-flex items-center gap-1.5 px-2 py-1 rounded border text-[10px] font-semibold uppercase tracking-wider ${statusInfo.color}`}
                      >
                        {statusInfo.icon}
                        {log.status}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      {log.details ? (
                        <p
                          className="text-xs text-gray-500 truncate max-w-sm"
                          title={log.details}
                        >
                          {log.details}
                        </p>
                      ) : (
                        <span className="text-xs text-gray-300">-</span>
                      )}
                    </td>
                  </tr>
                );
              })}

              {response?.data.length === 0 && !isLoading && (
                <tr>
                  <td colSpan={5} className="py-12 text-center text-gray-500">
                    No activity history recorded yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
