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
        className="absolute left-3 top-1/2 -translate-y-1/2 text-[#5a7080] pointer-events-none"
      />
      <input
        type="text"
        placeholder={searchPlaceholder}
        value={globalFilter}
        onChange={(e) => onGlobalFilterChange(e.target.value)}
        className="w-full pl-9 pr-4 py-2 text-sm border border-[#1e2d3d] rounded-xl bg-[#162030] text-[#c8c0b4] placeholder:text-[#5a7080] outline-none focus:ring-2 focus:ring-[#2d9596]/30 focus:border-[#2d9596] transition-all"
      />
    </div>

    {/* Filter Pills — horizontally scrollable on mobile */}
    {filterOptions && onFilterChange && filterValue !== undefined && (
      <div className="overflow-x-auto shrink-0 mx-0 sm:mx-0">
        <div className="flex items-center gap-1 bg-[#162030] border border-[#1e2d3d] p-1 rounded-xl min-w-max sm:min-w-0">
          {filterOptions.map(({ value, label }) => (
            <button
              key={value}
              onClick={() => onFilterChange(value)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all whitespace-nowrap ${
                filterValue === value
                  ? "bg-[#1e3a5f]/40 text-[#2d9596] border border-[#1e3a5f]/50"
                  : "text-[#5a7080] hover:text-[#8a9bb0]"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>
    )}
  </div>
);
