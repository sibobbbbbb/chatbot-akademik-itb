import { useState, useEffect, useRef, useCallback } from "react";
import {
  X,
  Upload,
  FileText,
  FileSpreadsheet,
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
} from "lucide-react";
import { useUploadDocument, useDocuments } from "../../api/useAdminQueries";
import { type AccessLevel } from "../../types";

interface UploadModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess?: (documentName: string) => void;
}

const formatFileSize = (bytes: number) => {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
};

const INPUT_BASE =
  "w-full px-3 py-2.5 bg-subtle border text-foreground placeholder:text-faint-foreground rounded-lg outline-none transition-colors focus:ring-2 focus:ring-black/10 dark:focus:ring-white/10 focus:border-primary";
const INPUT_ERROR =
  "border-red-500/60 focus:ring-red-500/20 focus:border-red-500/80";
const INPUT_NORMAL = "border-border";

export const UploadDocumentModal = ({
  isOpen,
  onClose,
  onSuccess,
}: UploadModalProps) => {
  const uploadMutation = useUploadDocument();
  const { data: docsResponse } = useDocuments();
  const activeDocs = (docsResponse?.data ?? []).filter(
    (d) => d.status === "ACTIVE",
  );

  const [file, setFile] = useState<File | null>(null);
  const [name, setName] = useState("");
  const [version, setVersion] = useState("");
  const [year, setYear] = useState<string>("");
  const [category, setCategory] = useState("");
  const accessLevel: AccessLevel = "public";
  const [replacesId, setReplacesId] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [showConfirm, setShowConfirm] = useState(false);
  const [showSuccess, setShowSuccess] = useState(false);

  // Drag & drop
  const [isDragging, setIsDragging] = useState(false);

  // Inline validation errors
  const [nameError, setNameError] = useState<string | null>(null);
  const [versionError, setVersionError] = useState<string | null>(null);

  // Searchable dropdown
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const [docSearch, setDocSearch] = useState("");
  const dropdownRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const [dropdownPos, setDropdownPos] = useState<{
    top?: number;
    bottom?: number;
    left: number;
    width: number;
    openUpward: boolean;
  } | null>(null);

  // Auto-focus name after file selected
  const nameInputRef = useRef<HTMLInputElement>(null);

  // Success auto-close
  useEffect(() => {
    if (!showSuccess) return;
    const t = setTimeout(() => {
      setShowSuccess(false);
      onClose();
    }, 2200);
    return () => clearTimeout(t);
  }, [showSuccess, onClose]);

  // Click-outside for dropdown
  useEffect(() => {
    if (!dropdownOpen) return;
    const handleClickOutside = (e: MouseEvent) => {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(e.target as Node)
      ) {
        setDropdownOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, [dropdownOpen]);

  // Auto-focus name field when file is first selected
  useEffect(() => {
    if (file && !name) {
      setTimeout(() => nameInputRef.current?.focus(), 50);
    }
  }, [file, name]);

  // --- File validation ---
  const validateAndSetFile = useCallback((f: File) => {
    const ext = f.name.split(".").pop()?.toLowerCase();
    if (ext !== "pdf" && ext !== "xlsx") {
      setErrorMsg("Format tidak didukung. Gunakan file PDF atau XLSX.");
      return;
    }
    if (f.size > 10 * 1024 * 1024) {
      setErrorMsg(`File terlalu besar (${formatFileSize(f.size)}). Maksimum 10MB.`);
      return;
    }
    setFile(f);
    setErrorMsg(null);
  }, []);

  // --- Drag handlers ---
  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    if (!e.currentTarget.contains(e.relatedTarget as Node)) {
      setIsDragging(false);
    }
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setIsDragging(false);
      const dropped = e.dataTransfer.files[0];
      if (dropped) validateAndSetFile(dropped);
    },
    [validateAndSetFile],
  );

  if (!isOpen) return null;

  const replacesDoc = activeDocs.find((d) => d.id === replacesId) ?? null;
  const filteredDocs = activeDocs.filter((d) =>
    d.name.toLowerCase().includes(docSearch.toLowerCase()),
  );

  // --- Inline field validation ---
  const validateName = () => {
    if (!name.trim()) {
      setNameError("Nama dokumen wajib diisi.");
      return false;
    }
    if (name.trim().length < 3) {
      setNameError("Nama minimal 3 karakter.");
      return false;
    }
    setNameError(null);
    return true;
  };

  const validateVersion = () => {
    if (!version.trim()) {
      setVersionError("Versi wajib diisi.");
      return false;
    }
    setVersionError(null);
    return true;
  };

  const handleClose = () => {
    if (uploadMutation.isPending) return;
    setDropdownOpen(false);
    setDocSearch("");
    onClose();
  };

  const submitForm = () => {
    if (!file || !name || !version) return;
    const formData = new FormData();
    formData.append("file", file);
    formData.append("name", name);
    formData.append("version", version);
    formData.append("access_level", accessLevel);
    if (year) formData.append("year", year);
    if (category) formData.append("category", category);
    if (replacesId) formData.append("replaces_id", replacesId);

    uploadMutation.mutate(formData, {
      onSuccess: () => {
        const uploadedName = name;
        setFile(null);
        setName("");
        setVersion("");
        setYear("");
        setCategory("");
        setReplacesId(null);
        setShowConfirm(false);
        setErrorMsg(null);
        setNameError(null);
        setVersionError(null);
        setDropdownOpen(false);
        setDocSearch("");
        setShowSuccess(true);
        onSuccess?.(uploadedName);
      },
      onError: (err: unknown) => {
        const msg =
          err instanceof Error ? err.message : "Upload gagal. Silahkan coba lagi.";
        setErrorMsg(msg);
        setShowConfirm(false);
      },
    });
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const isNameOk = validateName();
    const isVersionOk = validateVersion();
    if (!file || !isNameOk || !isVersionOk) return;
    if (replacesId && replacesDoc) {
      setShowConfirm(true);
      return;
    }
    submitForm();
  };

  // ── Success view ────────────────────────────────────────────────────────────
  if (showSuccess) {
    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Upload berhasil"
          className="bg-background border border-border rounded-2xl w-full max-w-sm shadow-xl animate-in fade-in zoom-in-95 duration-200"
        >
          <div className="p-10 flex flex-col items-center gap-5 text-center">
            <div className="relative">
              <div className="w-20 h-20 rounded-full bg-emerald-500/15 flex items-center justify-center animate-in zoom-in-50 duration-300">
                <CheckCircle2 size={40} className="text-emerald-600 dark:text-emerald-400" />
              </div>
              <span className="absolute inset-0 rounded-full bg-emerald-500/10 animate-ping" />
            </div>
            <div>
              <h2 className="text-xl font-bold text-foreground">Upload Berhasil!</h2>
              <p className="text-sm text-muted-foreground mt-1.5">
                Dokumen masuk antrian pengindeksan.
              </p>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // ── Confirmation view ───────────────────────────────────────────────────────
  if (showConfirm && replacesDoc) {
    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="confirm-title"
          className="bg-background border border-border rounded-2xl w-full max-w-md shadow-xl animate-in fade-in zoom-in-95 duration-200"
        >
          <div className="p-6 flex flex-col gap-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 bg-amber-500/10 rounded-xl shrink-0">
                <AlertTriangle size={22} className="text-amber-700 dark:text-amber-400" />
              </div>
              <h2 id="confirm-title" className="text-lg font-semibold text-foreground">
                Konfirmasi Penggantian Dokumen
              </h2>
            </div>

            <div className="p-3.5 bg-subtle border border-border rounded-xl">
              <p className="text-xs text-muted-foreground mb-1">Dokumen yang akan digantikan:</p>
              <p className="text-sm font-semibold text-foreground">
                {replacesDoc.name}
                <span className="font-normal text-muted-foreground ml-1">
                  ({replacesDoc.version ?? "-"})
                </span>
              </p>
            </div>

            <p className="text-xs text-muted-foreground">
              Dokumen lama akan ditandai{" "}
              <span className="font-semibold text-amber-700/90 dark:text-amber-400">DIGANTIKAN</span> dan
              tidak bisa diakses pengguna. Tindakan ini tidak dapat dibatalkan.
            </p>

            {errorMsg && (
              <div
                role="alert"
                className="p-3 bg-red-500/10 border border-red-500/30 rounded-lg flex items-start gap-2"
              >
                <AlertTriangle size={14} className="text-red-600 dark:text-red-400 mt-0.5 shrink-0" />
                <p className="text-sm text-red-600 dark:text-red-400">{errorMsg}</p>
              </div>
            )}

            <div className="flex gap-3 pt-1">
              <button
                type="button"
                onClick={() => setShowConfirm(false)}
                disabled={uploadMutation.isPending}
                className="flex-1 px-4 py-2.5 bg-subtle border border-border text-muted-foreground rounded-xl hover:bg-bubble font-medium transition-colors cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Kembali
              </button>
              <button
                type="button"
                onClick={submitForm}
                disabled={uploadMutation.isPending}
                className="flex-1 px-4 py-2.5 bg-primary hover:bg-primary-hover text-primary-foreground rounded-xl font-medium transition-colors cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed flex justify-center items-center gap-2"
              >
                {uploadMutation.isPending ? (
                  <>
                    <span className="w-4 h-4 border-2 border-primary-foreground/30 border-t-primary-foreground rounded-full animate-spin" />
                    Mengupload...
                  </>
                ) : (
                  "Ya, Gantikan"
                )}
              </button>
            </div>
            {uploadMutation.isPending && (
              <p className="text-xs text-center text-muted-foreground">
                Mohon tunggu, proses upload sedang berjalan...
              </p>
            )}
          </div>
        </div>
      </div>
    );
  }

  // ── Main form view ──────────────────────────────────────────────────────────
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="upload-modal-title"
        className="bg-background border border-border rounded-2xl w-full max-w-md shadow-xl animate-in fade-in zoom-in-95 duration-200"
      >
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-bubble">
          <div>
            <h2 id="upload-modal-title" className="text-lg font-semibold text-foreground">
              Upload Dokumen Baru
            </h2>
            <div className="flex items-center gap-1.5 mt-1">
              <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-black/5 dark:bg-white/5 text-foreground-secondary">
                1 Isi Form
              </span>
              <span className="text-border-strong text-xs">→</span>
              <span className="text-xs font-medium px-2 py-0.5 rounded-full text-faint-foreground">
                2 Konfirmasi
              </span>
            </div>
          </div>
          <button
            onClick={handleClose}
            disabled={uploadMutation.isPending}
            aria-label="Tutup modal"
            className="p-1.5 text-faint-foreground hover:text-muted-foreground rounded-lg hover:bg-subtle cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          >
            <X size={20} />
          </button>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="px-5 py-4 space-y-4">
          {/* Global error */}
          {errorMsg && (
            <div
              role="alert"
              className="p-3 bg-red-500/10 border border-red-500/30 rounded-lg flex items-start gap-2"
            >
              <AlertTriangle size={14} className="text-red-600 dark:text-red-400 mt-0.5 shrink-0" />
              <p className="text-sm text-red-600 dark:text-red-400">{errorMsg}</p>
            </div>
          )}

          {/* ── Drag & Drop File Zone ── */}
          <div>
            <label
              htmlFor="file-upload"
              className="block text-sm font-medium text-foreground-secondary mb-1.5"
            >
              File Dokumen (PDF/XLSX){" "}
              <span className="text-red-500" aria-hidden="true">*</span>
            </label>

            {file ? (
              /* Selected file card */
              <div className="flex items-center gap-3 px-4 py-3 bg-subtle border border-black/15 dark:border-white/15 rounded-xl">
                <div className="p-2 rounded-lg bg-black/8 dark:bg-white/10 shrink-0">
                  {file.name.endsWith(".xlsx") ? (
                    <FileSpreadsheet size={20} className="text-foreground-secondary" />
                  ) : (
                    <FileText size={20} className="text-foreground-secondary" />
                  )}
                </div>
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-semibold text-foreground truncate">
                    {file.name}
                  </p>
                  <p className="text-xs text-muted-foreground mt-0.5">
                    {formatFileSize(file.size)} ·{" "}
                    {file.name.split(".").pop()?.toUpperCase()}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => { setFile(null); setErrorMsg(null); }}
                  aria-label="Hapus file yang dipilih"
                  className="p-1.5 rounded-lg text-faint-foreground hover:text-red-600 dark:hover:text-red-400 hover:bg-red-500/10 dark:hover:bg-red-500/15 cursor-pointer transition-colors shrink-0"
                >
                  <X size={15} />
                </button>
              </div>
            ) : (
              /* Drop zone */
              <label
                htmlFor="file-upload"
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                className={`flex flex-col items-center gap-3 px-6 py-7 border-2 border-dashed rounded-xl cursor-pointer transition-all duration-200 select-none ${
                  isDragging
                    ? "border-primary bg-black/5 dark:bg-white/5 scale-[1.015]"
                    : "border-border bg-subtle hover:border-black/30 dark:hover:border-white/30 hover:bg-subtle"
                }`}
              >
                <div
                  className={`p-3 rounded-2xl transition-all duration-200 ${
                    isDragging ? "bg-black/10 dark:bg-white/10 scale-110" : "bg-black/5 dark:bg-white/5"
                  }`}
                >
                  <Upload
                    size={22}
                    className={`transition-colors duration-200 ${
                      isDragging ? "text-primary" : "text-faint-foreground"
                    }`}
                  />
                </div>
                <div className="text-center">
                  {isDragging ? (
                    <p className="text-sm font-semibold text-foreground">
                      Lepaskan file di sini
                    </p>
                  ) : (
                    <p className="text-sm text-muted-foreground">
                      <span className="font-semibold text-foreground">
                        Klik untuk pilih
                      </span>{" "}
                      atau seret file ke sini
                    </p>
                  )}
                  <p className="text-xs text-muted-foreground mt-1">PDF, XLSX · Maks 10MB</p>
                </div>
                <input
                  id="file-upload"
                  type="file"
                  className="sr-only"
                  accept=".pdf,.xlsx"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (f) validateAndSetFile(f);
                    e.target.value = "";
                  }}
                />
              </label>
            )}
          </div>

          {/* ── Name + Version ── */}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label
                htmlFor="doc-name"
                className="block text-sm font-medium text-foreground-secondary mb-1.5"
              >
                Nama / Judul{" "}
                <span className="text-red-500" aria-hidden="true">*</span>
              </label>
              <input
                id="doc-name"
                ref={nameInputRef}
                type="text"
                required
                value={name}
                onChange={(e) => {
                  setName(e.target.value);
                  if (nameError) setNameError(null);
                }}
                onBlur={validateName}
                aria-describedby={nameError ? "name-error" : undefined}
                aria-invalid={!!nameError}
                className={`${INPUT_BASE} ${nameError ? INPUT_ERROR : INPUT_NORMAL}`}
                placeholder="e.g: Panduan Akademik"
              />
              {nameError && (
                <p
                  id="name-error"
                  role="alert"
                  className="mt-1 text-xs text-red-600 dark:text-red-400 flex items-center gap-1"
                >
                  <AlertTriangle size={11} className="shrink-0" />
                  {nameError}
                </p>
              )}
            </div>
            <div>
              <label
                htmlFor="doc-version"
                className="block text-sm font-medium text-foreground-secondary mb-1.5"
              >
                Versi{" "}
                <span className="text-red-500" aria-hidden="true">*</span>
              </label>
              <input
                id="doc-version"
                type="text"
                required
                value={version}
                onChange={(e) => {
                  setVersion(e.target.value);
                  if (versionError) setVersionError(null);
                }}
                onBlur={validateVersion}
                aria-describedby={versionError ? "version-error" : undefined}
                aria-invalid={!!versionError}
                className={`${INPUT_BASE} ${versionError ? INPUT_ERROR : INPUT_NORMAL}`}
                placeholder="e.g: v1, v2"
              />
              {versionError && (
                <p
                  id="version-error"
                  role="alert"
                  className="mt-1 text-xs text-red-600 dark:text-red-400 flex items-center gap-1"
                >
                  <AlertTriangle size={11} className="shrink-0" />
                  {versionError}
                </p>
              )}
            </div>
          </div>

          {/* ── Year + Category ── */}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label
                htmlFor="doc-year"
                className="block text-sm font-medium text-foreground-secondary mb-1.5"
              >
                Tahun{" "}
                <span className="text-faint-foreground font-normal text-xs">(Opsional)</span>
              </label>
              <input
                id="doc-year"
                type="number"
                value={year}
                onChange={(e) => setYear(e.target.value)}
                className={`${INPUT_BASE} ${INPUT_NORMAL}`}
                placeholder="e.g: 2024"
              />
            </div>
            <div>
              <label
                htmlFor="doc-category"
                className="block text-sm font-medium text-foreground-secondary mb-1.5"
              >
                Kategori{" "}
                <span className="text-faint-foreground font-normal text-xs">(Opsional)</span>
              </label>
              <input
                id="doc-category"
                type="text"
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className={`${INPUT_BASE} ${INPUT_NORMAL}`}
                placeholder="e.g: Akademik"
              />
            </div>
          </div>

          {/* ── Searchable Supersession Dropdown ── */}
          <div>
            <label
              htmlFor="replaces-trigger"
              className="block text-sm font-medium text-foreground-secondary mb-1.5"
            >
              Menggantikan Dokumen{" "}
              <span className="text-faint-foreground font-normal text-xs">(Opsional)</span>
            </label>
            <div className="relative" ref={dropdownRef}>
              <button
                id="replaces-trigger"
                ref={triggerRef}
                type="button"
                aria-haspopup="listbox"
                aria-expanded={dropdownOpen}
                onClick={() => {
                  const rect = triggerRef.current?.getBoundingClientRect();
                  if (rect) {
                    const DROPDOWN_MAX_H = 280;
                    const spaceBelow = window.innerHeight - rect.bottom;
                    const openUpward =
                      spaceBelow < DROPDOWN_MAX_H && rect.top > spaceBelow;
                    setDropdownPos(
                      openUpward
                        ? {
                            bottom: window.innerHeight - rect.top + 4,
                            left: rect.left,
                            width: rect.width,
                            openUpward: true,
                          }
                        : {
                            top: rect.bottom + 4,
                            left: rect.left,
                            width: rect.width,
                            openUpward: false,
                          },
                    );
                  }
                  setDropdownOpen((o) => !o);
                  setDocSearch("");
                }}
                onKeyDown={(e) => {
                  if (e.key === "Escape") setDropdownOpen(false);
                }}
                className="w-full flex items-center justify-between px-3 py-2.5 bg-subtle border border-border text-left rounded-lg outline-none cursor-pointer focus:ring-2 focus:ring-black/10 dark:focus:ring-white/10 focus:border-primary transition-colors"
              >
                <span
                  className={
                    replacesDoc ? "text-foreground truncate pr-2 text-sm" : "text-faint-foreground text-sm"
                  }
                >
                  {replacesDoc
                    ? `${replacesDoc.name} (${replacesDoc.version ?? "-"}${replacesDoc.year ? `, ${replacesDoc.year}` : ""})`
                    : "Dokumen Baru"}
                </span>
                <ChevronDown
                  size={16}
                  className={`text-faint-foreground shrink-0 transition-transform duration-200 ${dropdownOpen ? "rotate-180" : ""}`}
                />
              </button>

              {dropdownOpen && dropdownPos && (
                <div
                  role="listbox"
                  aria-label="Pilih dokumen yang digantikan"
                  className={`fixed z-9999 bg-background border border-border rounded-xl shadow-2xl overflow-hidden animate-in fade-in duration-150 ${
                    dropdownPos.openUpward
                      ? "slide-in-from-bottom-1"
                      : "slide-in-from-top-1"
                  }`}
                  style={{
                    top: dropdownPos.top,
                    bottom: dropdownPos.bottom,
                    left: dropdownPos.left,
                    width: dropdownPos.width,
                  }}
                >
                  {/* Search */}
                  <div className="p-2 border-b border-bubble">
                    <input
                      type="text"
                      autoFocus
                      value={docSearch}
                      onChange={(e) => setDocSearch(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Escape") setDropdownOpen(false);
                      }}
                      placeholder="Cari dokumen..."
                      aria-label="Cari dokumen"
                      className="w-full px-3 py-1.5 bg-subtle border border-border text-foreground placeholder:text-faint-foreground rounded-lg text-sm outline-none focus:ring-1 focus:ring-black/10 dark:focus:ring-white/10 focus:border-primary transition-colors"
                    />
                  </div>
                  {/* Options */}
                  <div className="max-h-52 overflow-y-auto">
                    <button
                      type="button"
                      role="option"
                      aria-selected={!replacesId}
                      onClick={() => {
                        setReplacesId(null);
                        setDropdownOpen(false);
                      }}
                      className={`w-full text-left px-3 py-2.5 text-sm cursor-pointer transition-colors hover:bg-subtle ${
                        !replacesId
                          ? "text-foreground font-semibold bg-subtle"
                          : "text-muted-foreground"
                      }`}
                    >
                      Dokumen Baru
                    </button>
                    {filteredDocs.length === 0 ? (
                      <p className="px-3 py-4 text-sm text-muted-foreground text-center">
                        Tidak ada dokumen ditemukan
                      </p>
                    ) : (
                      filteredDocs.map((doc) => (
                        <button
                          type="button"
                          key={doc.id}
                          role="option"
                          aria-selected={replacesId === doc.id}
                          onClick={() => {
                            setReplacesId(doc.id);
                            setDropdownOpen(false);
                          }}
                          className={`w-full text-left px-3 py-2.5 cursor-pointer transition-colors hover:bg-subtle ${
                            replacesId === doc.id ? "bg-subtle" : ""
                          }`}
                        >
                          <p className="text-sm font-medium truncate text-foreground">
                            {doc.name}
                          </p>
                          <p className="text-xs text-muted-foreground mt-0.5">
                            {doc.version ?? "-"}
                            {doc.year ? ` · ${doc.year}` : ""}
                          </p>
                        </button>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* Supersession warning */}
            {replacesDoc && (
              <div className="mt-2 flex items-start gap-2 p-3 bg-amber-500/8 border border-amber-500/25 rounded-xl">
                <AlertTriangle
                  size={14}
                  className="text-amber-700 dark:text-amber-400 mt-0.5 shrink-0"
                />
                <p className="text-xs text-amber-700/90 dark:text-amber-400 leading-relaxed">
                  <span className="font-semibold">{replacesDoc.name}</span> akan
                  ditandai sebagai digantikan dan tidak bisa diakses pengguna.
                </p>
              </div>
            )}
          </div>

          {/* ── Actions ── */}
          <div className="pt-2 flex flex-col gap-2 border-t border-bubble">
            <div className="flex gap-3 pt-2">
              <button
                type="button"
                onClick={handleClose}
                disabled={uploadMutation.isPending}
                className="flex-1 px-4 py-2.5 bg-subtle border border-border text-muted-foreground rounded-xl hover:bg-bubble font-medium transition-colors cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Batal
              </button>
              <button
                type="submit"
                disabled={uploadMutation.isPending || !file}
                className="flex-1 px-4 py-2.5 bg-primary hover:bg-primary-hover text-primary-foreground rounded-xl font-medium transition-colors cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed flex justify-center items-center gap-2"
              >
                {uploadMutation.isPending ? (
                  <>
                    <span className="w-4 h-4 border-2 border-primary-foreground/30 border-t-primary-foreground rounded-full animate-spin" />
                    Mengupload...
                  </>
                ) : (
                  <>
                    <Upload size={16} />
                    Upload & Indeks
                  </>
                )}
              </button>
            </div>
            {uploadMutation.isPending && (
              <p className="text-xs text-center text-muted-foreground">
                Mohon tunggu, pengindeksan sedang berjalan...
              </p>
            )}
          </div>
        </form>
      </div>
    </div>
  );
};
