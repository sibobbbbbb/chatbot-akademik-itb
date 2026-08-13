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
import { useI18n } from "@/lib/i18n-context";
import type { TranslationKey } from "@/lib/dictionary";
import { ConfirmDialog } from "@/components/ConfirmDialog";
import { useUsers, useUpdateUserRole } from "../../api/useAdminQueries";
import { useAuthUser } from "@/features/auth/api/auth";
import { useAdminColumns } from "./useAdminColumns";
import { AdminMobileCard } from "./AdminMobileCard";
import { TableToolbar } from "../shared/TableToolbar";
import { GenericDesktopTable } from "../shared/GenericDesktopTable";
import { GenericMobileCardList } from "../shared/GenericMobileCardList";

type AccessFilter = "all" | "admin" | "regular";

const ACCESS_FILTER_OPTIONS: { value: AccessFilter; labelKey: TranslationKey }[] = [
  { value: "all", labelKey: "common.all" as const },
  { value: "admin", labelKey: "user.filter.admin" as const },
  { value: "regular", labelKey: "user.filter.regular" as const },
];

type ConfirmState = {
  identityNumber: string;
  currentIsAdmin: boolean;
  userName: string;
};

export const AdminManagementView = () => {
  "use no memo";
  const [sorting, setSorting] = useState<SortingState>([]);
  const { t } = useI18n();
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

  // eslint-disable-next-line react-hooks/incompatible-library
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
          <h1 className="font-serif text-2xl text-foreground">{t("user.title")}</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Kelola hak akses pengguna. Jadikan pengguna sebagai Admin, atau kembalikan Admin menjadi pengguna biasa.
          </p>
        </div>

        {/* Toolbar */}
        <TableToolbar
          globalFilter={globalFilter}
          onGlobalFilterChange={setGlobalFilter}
          searchPlaceholder={t("user.search")}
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
          entityLabel={t("common.entity.user")}
          loadingText={t("user.loading")}
          errorText={t("user.loadFailed")}
          emptyText={t("user.empty")}
          emptyFilterText={t("user.noMatch")}
          EmptyIcon={<Users size={36} className="text-border-strong" />}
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
          entityLabel={t("common.entity.user")}
          loadingText={t("user.loading")}
          errorText={t("user.loadFailed")}
          emptyText={t("user.empty")}
          emptyFilterText={t("user.noMatch")}
          EmptyIcon={<Users size={36} className="text-border-strong" />}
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
            <UserX size={18} />
          ) : (
            <UserCheck size={18} />
          )
        }
        title={
          confirmState?.currentIsAdmin
            ? t("user.revoke")
            : t("user.grant")
        }
        description={
          confirmState?.currentIsAdmin ? (
            <>
              Cabut akses admin dari{" "}
              <span className="font-medium text-foreground">
                {confirmState.userName}
              </span>
              ? Mereka akan menjadi pengguna biasa.
            </>
          ) : (
            <>
              Berikan akses admin kepada{" "}
              <span className="font-medium text-muted-foreground">
                {confirmState?.userName}
              </span>
              ? Mereka bisa mengelola dokumen dan pengguna.
            </>
          )
        }
        confirmLabel={
          confirmState?.currentIsAdmin ? t("user.revokeConfirm") : t("user.grantConfirm")
        }
        isPending={roleMutation.isPending}
        onConfirm={handleConfirm}
        onCancel={() => setConfirmState(null)}
      />
    </>
  );
};
