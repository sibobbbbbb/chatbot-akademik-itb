import { Sun, Moon } from "lucide-react";
import { useTheme } from "@/lib/theme-context";

export const ThemeToggle = () => {
  const { theme, toggleTheme } = useTheme();
  const isDark = theme === "dark";

  return (
    <button
      onClick={toggleTheme}
      aria-label={isDark ? "Ganti ke mode terang" : "Ganti ke mode gelap"}
      className="w-full flex items-center justify-between px-2.5 py-2 rounded-lg text-sm
                 text-muted-foreground hover:bg-black/5 dark:hover:bg-white/5 transition-colors"
    >
      <span className="flex items-center gap-2">
        {isDark ? <Moon size={15} /> : <Sun size={15} />}
        {isDark ? "Dark" : "Light"}
      </span>
      <span
        className={`relative w-9 h-5 rounded-full transition-colors shrink-0 ${
          isDark ? "bg-accent" : "bg-border-strong"
        }`}
      >
        <span
          className={`absolute top-0.5 left-0.5 w-4 h-4 rounded-full bg-white shadow transition-transform ${
            isDark ? "translate-x-4" : "translate-x-0"
          }`}
        />
      </span>
    </button>
  );
};

export const ThemeToggleIconButton = () => {
  const { theme, toggleTheme } = useTheme();
  const isDark = theme === "dark";

  return (
    <button
      onClick={toggleTheme}
      title={isDark ? "Ganti ke mode terang" : "Ganti ke mode gelap"}
      aria-label={isDark ? "Ganti ke mode terang" : "Ganti ke mode gelap"}
      className="w-9 h-9 rounded-full flex items-center justify-center
                 text-muted-foreground hover:bg-black/5 dark:hover:bg-white/5 transition-colors"
    >
      {isDark ? <Moon size={16} /> : <Sun size={16} />}
    </button>
  );
};
