import {
  Loader2,
  Database,
  CheckCircle2,
  XCircle,
  Clock,
  Cpu,
} from "lucide-react";
import { useIndexingJobs } from "../api/useAdminQueries";
import { APP_COLORS } from "@/utils/constants";
import { type IndexingJob } from '../types';

export const IndexingMonitorView = () => {
  const { data: response, isLoading } = useIndexingJobs(0, 50);

  // Helper for status colors
  const getStatusColor = (status: string) => {
    switch (status) {
      case "done":
        return "bg-emerald-100 text-emerald-700 border-emerald-200";
      case "failed":
        return "bg-red-100 text-red-700 border-red-200";
      case "pending":
        return "bg-gray-100 text-gray-700 border-gray-200";
      default:
        return "bg-blue-100 text-blue-700 border-blue-200"; // extracting, chunking, embedding
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case "done":
        return <CheckCircle2 size={16} />;
      case "failed":
        return <XCircle size={16} />;
      case "pending":
        return <Clock size={16} />;
      default:
        return <Cpu size={16} className="animate-pulse" />;
    }
  };

  return (
    <div className="p-6 max-w-7xl mx-auto flex flex-col h-full overflow-hidden">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-3">
          <Database className="text-blue-600" />
          Indexing Monitor
        </h1>
        <p className="text-sm text-gray-500 mt-1">
          Monitor document chunking and embedding processes to Vector Database
          in real-time.
        </p>
      </div>

      <div className="bg-white rounded-2xl border border-gray-200 shadow-sm flex-1 overflow-hidden flex flex-col">
        <div className="overflow-x-auto flex-1">
          <table className="w-full text-left text-sm whitespace-nowrap">
            <thead className="bg-gray-50 text-gray-600 font-medium sticky top-0 border-b border-gray-200">
              <tr>
                <th className="py-3 px-4">Job ID</th>
                <th className="py-3 px-4">Document ID</th>
                <th className="py-3 px-4">Process Status</th>
                <th className="py-3 px-4 w-1/3">Progress</th>
                <th className="py-3 px-4">Start Time</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {isLoading && (
                <tr>
                  <td colSpan={5} className="py-12 text-center">
                    <Loader2 className="animate-spin h-8 w-8 text-blue-600 mx-auto" />
                    <p className="text-gray-500 mt-2">
                      Loading process data...
                    </p>
                  </td>
                </tr>
              )}

              {response?.data.map((job: IndexingJob) => (
                <tr
                  key={job.id}
                  className="hover:bg-gray-50/50 transition-colors"
                >
                  <td className="py-4 px-4 font-medium text-gray-900">
                    #{job.id}
                  </td>
                  <td className="py-4 px-4">
                    <p className="font-medium text-gray-900 truncate max-w-50" title={job.document_name}>
                      {job.document_name || "Unknown Document"}
                    </p>
                    <p className="text-gray-400 text-[10px] mt-0.5 font-mono">
                      ID: {job.document_id.split("-")[0]}
                    </p>
                  </td>
                  <td className="py-4 px-4">
                    <span
                      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md border text-xs font-semibold uppercase tracking-wider ${getStatusColor(job.status)}`}
                    >
                      {getStatusIcon(job.status)}
                      {job.status}
                    </span>
                  </td>
                  <td className="py-4 px-4">
                    <div className="flex items-center gap-3">
                      <div className="flex-1 h-2 bg-gray-100 rounded-full overflow-hidden">
                        <div
                          className="h-full rounded-full transition-all duration-500 ease-out"
                          style={{
                            width: `${job.progress_pct}%`,
                            backgroundColor:
                              job.status === "failed"
                                ? "#ef4444"
                                : job.status === "done"
                                  ? "#10b981"
                                  : APP_COLORS.ITB_NAVY,
                          }}
                        />
                      </div>
                      <span className="text-xs font-medium text-gray-600 w-10">
                        {Math.round(job.progress_pct)}%
                      </span>
                    </div>
                    {job.error_msg && (
                      <p
                        className="text-xs text-red-500 mt-1 truncate max-w-xs"
                        title={job.error_msg}
                      >
                        Error: {job.error_msg}
                      </p>
                    )}
                  </td>
                  <td className="py-4 px-4 text-gray-500 text-xs">
                    {job.created_at
                      ? new Date(job.created_at).toLocaleString("en-US")
                      : "-"}
                  </td>
                </tr>
              ))}

              {response?.data.length === 0 && !isLoading && (
                <tr>
                  <td colSpan={5} className="py-12 text-center text-gray-500">
                    No indexing history yet.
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
