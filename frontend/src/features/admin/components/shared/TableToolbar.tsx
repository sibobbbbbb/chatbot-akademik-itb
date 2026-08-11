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
        className="absolute left-3 top-1/2 -translate-y-1/2 text-[#9ca3af] pointer-events-none"
      />
      <input
        type="text"
        placeholder={searchPlaceholder}
        value={globalFilter}
        onChange={(e) => onGlobalFilterChange(e.target.value)}
        className="w-full pl-9 pr-4 py-2 text-sm border border-[#e3e3e3] rounded-xl bg-[#f4f4f4] text-[#0d0d0d] placeholder:text-[#9ca3af] outline-none focus:ring-2 focus:ring-black/10 focus:border-[#171717] transition-all"
      />
    </div>

    {/* Filter Pills — horizontally scrollable on mobile */}
    {filterOptions && onFilterChange && filterValue !== undefined && (
      <div className="overflow-x-auto shrink-0 mx-0 sm:mx-0">
        <div className="flex items-center gap-1 bg-[#f4f4f4] border border-[#e3e3e3] p-1 rounded-xl min-w-max sm:min-w-0">
          {filterOptions.map(({ value, label }) => (
            <button
              key={value}
              onClick={() => onFilterChange(value)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all whitespace-nowrap ${
                filterValue === value
                  ? "bg-white text-[#0d0d0d] border border-[#e3e3e3] shadow-sm"
                  : "text-[#6b7280] hover:text-[#0d0d0d]"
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
