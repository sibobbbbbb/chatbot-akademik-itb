const METHOD_COLOR: Record<string, string> = {
  POST: "text-emerald-300 bg-emerald-500/20 border border-emerald-500/40",
  DELETE: "text-red-300 bg-red-500/20 border border-red-500/40",
  PUT: "text-amber-300 bg-amber-500/20 border border-amber-500/40",
  PATCH: "text-amber-300 bg-amber-500/20 border border-amber-500/40",
  GET: "text-blue-300 bg-blue-500/20 border border-blue-500/40",
};

export const MethodBadge = ({ method }: { method: string }) => (
  <span
    className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase tracking-wider ${
      METHOD_COLOR[method.toUpperCase()] ?? "text-zinc-400 bg-zinc-500/20 border border-zinc-500/40"
    }`}
  >
    {method}
  </span>
);
