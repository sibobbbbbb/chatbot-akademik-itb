import { ChevronUp, ChevronDown, ChevronsUpDown } from "lucide-react";

interface SortIconProps {
  sorted: false | "asc" | "desc";
}

export const SortIcon = ({ sorted }: SortIconProps) => {
  if (sorted === "asc")
    return <ChevronUp size={13} className="text-[#0d0d0d]" />;
  if (sorted === "desc")
    return <ChevronDown size={13} className="text-[#0d0d0d]" />;
  return <ChevronsUpDown size={13} className="text-[#9ca3af]" />;
};
