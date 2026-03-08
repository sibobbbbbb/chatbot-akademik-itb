export const AccessBadge = ({ level }: { level: string }) => {
  const styles: Record<string, string> = {
    public: "bg-blue-50 text-blue-700",
    dosen: "bg-amber-50 text-amber-700",
    admin: "bg-red-50 text-red-700",
  };

  return (
    <span
      className={`inline-flex px-2 py-1 rounded-md text-xs font-medium capitalize ${
        styles[level] ?? "bg-gray-100 text-gray-600"
      }`}
    >
      {level}
    </span>
  );
};
