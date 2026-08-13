import { useI18n } from "@/lib/i18n-context";
import type { TranslationKey } from "@/lib/dictionary";
import { Search } from "lucide-react";

interface FilterOption<T extends string = string> {
  value: T;
  labelKey: TranslationKey;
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
  searchPlaceholder,
  filterValue,
  onFilterChange,
  filterOptions,
}: TableToolbarProps<T>) => {
  const { t } = useI18n();
  return (
  <div className="flex flex-col sm:flex-row gap-3 mb-4">
    {/* Global Search */}
    <div className="relative flex-1">
      <Search
        size={15}
        className="absolute left-3 top-1/2 -translate-y-1/2 text-faint-foreground pointer-events-none"
      />
      <input
        type="text"
        placeholder={searchPlaceholder ?? t("common.search")}
        value={globalFilter}
        onChange={(e) => onGlobalFilterChange(e.target.value)}
        className="w-full pl-9 pr-4 py-2 text-sm border border-border rounded-xl bg-subtle text-foreground placeholder:text-faint-foreground outline-none focus:ring-2 focus:ring-black/10 dark:focus:ring-white/10 focus:border-primary transition-all"
      />
    </div>

    {/* Filter Pills — horizontally scrollable on mobile */}
    {filterOptions && onFilterChange && filterValue !== undefined && (
      <div className="overflow-x-auto shrink-0 mx-0 sm:mx-0">
        <div className="flex items-center gap-1 bg-subtle border border-border p-1 rounded-xl min-w-max sm:min-w-0">
          {filterOptions.map(({ value, labelKey }) => (
            <button
              key={value}
              onClick={() => onFilterChange(value)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all whitespace-nowrap ${
                filterValue === value
                  ? "bg-background text-foreground border border-border shadow-sm"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              {t(labelKey)}
            </button>
          ))}
        </div>
      </div>
    )}
  </div>
);
};
