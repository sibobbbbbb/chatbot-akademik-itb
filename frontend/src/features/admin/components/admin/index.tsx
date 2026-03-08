import { useState, useMemo } from "react";
import {
  useReactTable,
  getCoreRowModel,
  getFilteredRowModel,
  getPaginationRowModel,
  getSortedRowModel,
  type SortingState,
} from "@tanstack/react-table";
import { Users, UserCheck, UserX } from "lucide-react";
import { ConfirmDialog } from "@/components/ConfirmDialog";
import { useUsers, useUpdateUserRole } from "../../api/useAdminQueries";
import { useAuthUser } from "@/features/auth/api/auth";
import { useAdminColumns } from "./useAdminColumns";
import { AdminMobileCard } from "./AdminMobileCard";
import { TableToolbar } from "../shared/TableToolbar";
import { GenericDesktopTable } from "../shared/GenericDesktopTable";
import { GenericMobileCardList } from "../shared/GenericMobileCardList";

type AccessFilter = "all" | "admin" | "regular";

const ACCESS_FILTER_OPTIONS: { value: AccessFilter; label: string }[] = [
  { value: "all", label: "All" },
  { value: "admin", label: "Admin" },
  { value: "regular", label: "Regular" },
];

type ConfirmState = {
  identityNumber: string;
  currentIsAdmin: boolean;
  userName: string;
};

export const AdminManagementView = () => {
  "use no memo";
  const [sorting, setSorting] = useState<SortingState>([]);
  const [globalFilter, setGlobalFilter] = useState("");
  const [accessFilter, setAccessFilter] = useState<AccessFilter>("all");
  const [confirmState, setConfirmState] = useState<ConfirmState | null>(null);

  const { data: currentUser } = useAuthUser();
  const { data: response, isLoading, isError } = useUsers(0, 100);
  const roleMutation = useUpdateUserRole();

  const tableData = useMemo(() => {
    const users = response?.data ?? [];
    if (accessFilter === "admin")
      return users.filter((u) => u.is_admin || u.is_super_admin);
    if (accessFilter === "regular")
      return users.filter((u) => !u.is_admin && !u.is_super_admin);
    return users;
  }, [response?.data, accessFilter]);

  const handleToggleRole = (
    identityNumber: string,
    currentIsAdmin: boolean,
    userName: string,
  ) => {
    setConfirmState({ identityNumber, currentIsAdmin, userName });
  };

  const handleConfirm = () => {
    if (!confirmState) return;
    roleMutation.mutate({
      identityNumber: confirmState.identityNumber,
      action: confirmState.currentIsAdmin ? "demote" : "promote",
    });
    setConfirmState(null);
  };

  const columns = useAdminColumns({
    currentUserIdentity: currentUser?.identity_number,
    onToggleRole: handleToggleRole,
    isMutating: roleMutation.isPending,
  });

  const table = useReactTable({
    data: tableData,
    columns,
    state: { sorting, globalFilter },
    onSortingChange: setSorting,
    onGlobalFilterChange: setGlobalFilter,
    getCoreRowModel: getCoreRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    initialState: { pagination: { pageSize: 10 } },
  });

  const hasFilter = !!(globalFilter || accessFilter !== "all");

  return (
    <>
      <div className="p-6 flex flex-col h-full overflow-hidden">
        {/* Page Header */}
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900">Admin Management</h1>
          <p className="text-sm text-gray-500 mt-1">
            Manage user permissions. Promote students to Admin, or demote Admins
            back to regular users.
          </p>
        </div>

        {/* Toolbar */}
        <TableToolbar
          globalFilter={globalFilter}
          onGlobalFilterChange={setGlobalFilter}
          searchPlaceholder="Search by name, NIM, or email..."
          filterValue={accessFilter}
          onFilterChange={setAccessFilter}
          filterOptions={ACCESS_FILTER_OPTIONS}
        />

        {/* Mobile Card List */}
        <GenericMobileCardList
          table={table}
          isLoading={isLoading}
          isError={isError}
          hasFilter={hasFilter}
          entityLabel="user"
          loadingText="Loading user data..."
          errorText="Failed to load user data."
          emptyText="No registered users found."
          emptyFilterText="No users match your search or filter."
          EmptyIcon={<Users size={36} className="text-gray-200" />}
          renderCard={(row) => (
            <AdminMobileCard
              key={row.original.id}
              row={row}
              currentUserIdentity={currentUser?.identity_number}
              onToggleRole={handleToggleRole}
              isMutating={roleMutation.isPending}
            />
          )}
        />

        {/* Desktop Table */}
        <GenericDesktopTable
          table={table}
          columnCount={columns.length}
          isLoading={isLoading}
          isError={isError}
          hasFilter={hasFilter}
          entityLabel="user"
          loadingText="Loading user data..."
          errorText="Failed to load user data. Please try again."
          emptyText="No registered users found."
          emptyFilterText="No users match your search or filter."
          EmptyIcon={<Users size={36} className="text-gray-200" />}
          colgroup={
            <colgroup>
              <col style={{ width: "40%" }} />
              <col style={{ width: "13%" }} />
              <col style={{ width: "20%" }} />
              <col style={{ width: "27%" }} />
            </colgroup>
          }
        />
      </div>

      <ConfirmDialog
        open={!!confirmState}
        variant={confirmState?.currentIsAdmin ? "danger" : "info"}
        icon={
          confirmState?.currentIsAdmin ? (
            <UserX size={22} />
          ) : (
            <UserCheck size={22} />
          )
        }
        title={
          confirmState?.currentIsAdmin
            ? "Revoke Admin Access"
            : "Grant Admin Access"
        }
        description={
          confirmState?.currentIsAdmin ? (
            <>
              Remove admin privileges from{" "}
              <span className="font-medium text-gray-700">
                {confirmState.userName}
              </span>
              ? They will become a regular user.
            </>
          ) : (
            <>
              Grant admin access to{" "}
              <span className="font-medium text-gray-700">
                {confirmState?.userName}
              </span>
              ? They will be able to manage documents and users.
            </>
          )
        }
        confirmLabel={
          confirmState?.currentIsAdmin ? "Yes, Revoke" : "Yes, Grant"
        }
        isPending={roleMutation.isPending}
        onConfirm={handleConfirm}
        onCancel={() => setConfirmState(null)}
      />
    </>
  );
};
