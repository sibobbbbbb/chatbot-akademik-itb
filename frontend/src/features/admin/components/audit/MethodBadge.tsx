const METHOD_COLOR: Record<string, string> = {
  POST: "text-emerald-700 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-500/15 border border-emerald-200 dark:border-emerald-500/30",
  DELETE: "text-red-700 dark:text-red-400 bg-red-50 dark:bg-red-500/15 border border-red-200 dark:border-red-500/30",
  PUT: "text-amber-700 dark:text-amber-400 bg-amber-50 dark:bg-amber-500/15 border border-amber-200 dark:border-amber-500/30",
  PATCH: "text-amber-700 dark:text-amber-400 bg-amber-50 dark:bg-amber-500/15 border border-amber-200 dark:border-amber-500/30",
  GET: "text-blue-700 dark:text-blue-400 bg-blue-50 dark:bg-blue-500/15 border border-blue-200 dark:border-blue-500/30",
};

export const MethodBadge = ({ method }: { method: string }) => (
  <span
    className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase tracking-wider ${
      METHOD_COLOR[method.toUpperCase()] ?? "text-zinc-700 dark:text-zinc-400 bg-zinc-100 dark:bg-zinc-500/15 border border-zinc-300 dark:border-zinc-500/30"
    }`}
  >
    {method}
  </span>
);
