import { ChevronUp, ChevronDown, ChevronsUpDown } from "lucide-react";

interface SortIconProps {
  sorted: false | "asc" | "desc";
}

export const SortIcon = ({ sorted }: SortIconProps) => {
  if (sorted === "asc")
    return <ChevronUp size={13} className="text-[#06b6d4]" />;
  if (sorted === "desc")
    return <ChevronDown size={13} className="text-[#06b6d4]" />;
  return <ChevronsUpDown size={13} className="text-[#444444]" />;
};
