import { Search } from "lucide-react";

interface FilterOption<T extends string = string> {
  value: T;
  label: string;
}

interface TableToolbarProps<T extends string = string> {
  globalFilter: string;
  onGlobalFilterChange: (value: string) => void;
  searchPlaceholder?: string;
  filterValue?: T;
  onFilterChange?: (value: T) => void;
  filterOptions?: FilterOption<T>[];
}

export const TableToolbar = <T extends string = string>({
  globalFilter,
  onGlobalFilterChange,
  searchPlaceholder = "Search...",
  filterValue,
  onFilterChange,
  filterOptions,
}: TableToolbarProps<T>) => (
  <div className="flex flex-col sm:flex-row gap-3 mb-4">
    {/* Global Search */}
    <div className="relative flex-1">
      <Search
        size={15}
        className="absolute left-3 top-1/2 -translate-y-1/2 text-[#71717a] pointer-events-none"
      />
      <input
        type="text"
        placeholder={searchPlaceholder}
        value={globalFilter}
        onChange={(e) => onGlobalFilterChange(e.target.value)}
        className="w-full pl-9 pr-4 py-2 text-sm border border-[#333333] rounded-xl bg-[#1a1a1a] text-[#e4e4e7] placeholder:text-[#71717a] outline-none focus:ring-2 focus:ring-[#06b6d4]/30 focus:border-[#06b6d4] transition-all"
      />
    </div>

    {/* Filter Pills */}
    {filterOptions && onFilterChange && filterValue !== undefined && (
      <div className="flex items-center gap-1 bg-[#1a1a1a] border border-[#333333] p-1 rounded-xl shrink-0">
        {filterOptions.map(({ value, label }) => (
          <button
            key={value}
            onClick={() => onFilterChange(value)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
              filterValue === value
                ? "bg-[#1e3a5f]/40 text-[#06b6d4] border border-[#1e3a5f]/50"
                : "text-[#71717a] hover:text-[#a1a1aa]"
            }`}
          >
            {label}
          </button>
        ))}
      </div>
    )}
  </div>
);
