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
        className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none"
      />
      <input
        type="text"
        placeholder={searchPlaceholder}
        value={globalFilter}
        onChange={(e) => onGlobalFilterChange(e.target.value)}
        className="w-full pl-9 pr-4 py-2 text-sm border border-gray-200 rounded-xl bg-white outline-none focus:ring-2 focus:ring-[#083785]/20 focus:border-[#083785] transition-all"
      />
    </div>

    {/* Filter Pills */}
    {filterOptions && onFilterChange && filterValue !== undefined && (
      <div className="flex items-center gap-1 bg-gray-100 p-1 rounded-xl shrink-0">
        {filterOptions.map(({ value, label }) => (
          <button
            key={value}
            onClick={() => onFilterChange(value)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
              filterValue === value
                ? "bg-white text-gray-900 shadow-sm"
                : "text-gray-500 hover:text-gray-700"
            }`}
          >
            {label}
          </button>
        ))}
      </div>
    )}
  </div>
);
