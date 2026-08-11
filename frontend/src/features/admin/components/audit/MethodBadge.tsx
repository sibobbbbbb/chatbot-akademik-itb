const METHOD_COLOR: Record<string, string> = {
  POST: "text-emerald-700 bg-emerald-50 border border-emerald-200",
  DELETE: "text-red-700 bg-red-50 border border-red-200",
  PUT: "text-amber-700 bg-amber-50 border border-amber-200",
  PATCH: "text-amber-700 bg-amber-50 border border-amber-200",
  GET: "text-blue-700 bg-blue-50 border border-blue-200",
};

export const MethodBadge = ({ method }: { method: string }) => (
  <span
    className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase tracking-wider ${
      METHOD_COLOR[method.toUpperCase()] ?? "text-zinc-700 bg-zinc-100 border border-zinc-300"
    }`}
  >
    {method}
  </span>
);
