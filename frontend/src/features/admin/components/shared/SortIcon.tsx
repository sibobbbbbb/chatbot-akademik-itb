import { ChevronUp, ChevronDown, ChevronsUpDown } from "lucide-react";

interface SortIconProps {
  sorted: false | "asc" | "desc";
}

export const SortIcon = ({ sorted }: SortIconProps) => {
  if (sorted === "asc")
    return <ChevronUp size={13} className="text-foreground" />;
  if (sorted === "desc")
    return <ChevronDown size={13} className="text-foreground" />;
  return <ChevronsUpDown size={13} className="text-faint-foreground" />;
};
