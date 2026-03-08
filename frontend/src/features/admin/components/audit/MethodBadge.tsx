const METHOD_COLOR: Record<string, string> = {
  POST: "text-green-700 bg-green-100",
  DELETE: "text-red-700 bg-red-100",
  PUT: "text-amber-700 bg-amber-100",
  PATCH: "text-amber-700 bg-amber-100",
  GET: "text-blue-700 bg-blue-100",
};

export const MethodBadge = ({ method }: { method: string }) => (
  <span
    className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase tracking-wider ${
      METHOD_COLOR[method.toUpperCase()] ?? "text-gray-700 bg-gray-100"
    }`}
  >
    {method}
  </span>
);
