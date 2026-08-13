import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { useNavigate } from 'react-router-dom';
import { MoreHorizontal, Pencil, Trash2 } from 'lucide-react';
import type { ChatSession } from '@/features/chat/types';
import { useI18n } from '@/lib/i18n-context';
import { useDeleteSession, useRenameSession } from '@/features/chat/api/sessions';
import { useChatStream } from '@/features/chat/api/chat-stream-context';
import { ConfirmDialog } from '@/components/ConfirmDialog';

const MENU_WIDTH = 176;

export const SessionItem = ({
  session,
  isActive,
  onClick,
}: {
  session: ChatSession;
  isActive: boolean;
  onClick: () => void;
}) => {
  const { t } = useI18n();
  const navigate = useNavigate();
  const { isStreaming, finishedElsewhere } = useChatStream();
  const rename = useRenameSession();
  const remove = useDeleteSession();

  const [menuOpen, setMenuOpen] = useState(false);
  const [anchor, setAnchor] = useState<{ top: number; left: number } | null>(null);
  const [isEditing, setIsEditing] = useState(false);
  const [draft, setDraft] = useState(session.title);
  const [confirmOpen, setConfirmOpen] = useState(false);

  const streaming = isStreaming(session.id);
  const justFinished = finishedElsewhere.includes(session.id);

  const menuButtonRef = useRef<HTMLButtonElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!menuOpen) return;
    const onPointerDown = (event: MouseEvent) => {
      const target = event.target as Node;
      if (
        menuButtonRef.current?.contains(target) ||
        menuRef.current?.contains(target)
      ) {
        return;
      }
      setMenuOpen(false);
    };
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setMenuOpen(false);
    };
    document.addEventListener('mousedown', onPointerDown);
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('mousedown', onPointerDown);
      document.removeEventListener('keydown', onKeyDown);
    };
  }, [menuOpen]);

  useEffect(() => {
    if (isEditing) inputRef.current?.select();
  }, [isEditing]);

  const openMenu = (event: React.MouseEvent) => {
    event.stopPropagation();
    const rect = menuButtonRef.current?.getBoundingClientRect();
    if (rect) {
      setAnchor({
        top: rect.bottom + 4,
        left: Math.min(rect.left, window.innerWidth - MENU_WIDTH - 8),
      });
    }
    setMenuOpen((prev) => !prev);
  };

  const startRename = () => {
    setDraft(session.title);
    setMenuOpen(false);
    setIsEditing(true);
  };

  const commitRename = () => {
    const title = draft.trim();
    setIsEditing(false);
    // Nothing to do for an unchanged or emptied title — leave the original.
    if (!title || title === session.title) return;
    rename.mutate({ id: session.id, title });
  };

  const confirmDelete = () => {
    remove.mutate(session.id, {
      onSuccess: () => {
        setConfirmOpen(false);
        // The open conversation just disappeared, so step back to a new chat.
        if (isActive) navigate('/chat');
      },
    });
  };

  if (isEditing) {
    return (
      <input
        ref={inputRef}
        value={draft}
        autoFocus
        maxLength={120}
        aria-label={t('chat.rename')}
        title={t('chat.renameHint')}
        onChange={(e) => setDraft(e.target.value)}
        onBlur={commitRename}
        onKeyDown={(e) => {
          if (e.key === 'Enter') commitRename();
          if (e.key === 'Escape') setIsEditing(false);
        }}
        className="w-full px-2.5 py-2 rounded-lg text-sm bg-background text-foreground
                   border border-itb outline-none"
      />
    );
  }

  return (
    <>
      <div
        className={`group relative flex items-center rounded-lg transition-colors
                    ${isActive ? 'bg-bubble' : 'hover:bg-black/5 dark:hover:bg-white/5'}`}
      >
        <button
          onClick={onClick}
          data-testid="chat-history-item"
          className="flex-1 min-w-0 text-left px-2.5 py-2"
        >
          <p
            className={`text-sm truncate ${
              isActive ? 'text-foreground font-medium' : 'text-foreground-secondary'
            }`}
          >
            {session.title}
          </p>
        </button>

        {streaming && (
          <span
            title={t('chat.preparing')}
            aria-label={t('chat.preparing')}
            className="shrink-0 mr-1.5 inline-flex gap-0.5"
          >
            <span className="typing-dot w-1 h-1 rounded-full bg-faint-foreground" />
            <span className="typing-dot w-1 h-1 rounded-full bg-faint-foreground" />
            <span className="typing-dot w-1 h-1 rounded-full bg-faint-foreground" />
          </span>
        )}
        {justFinished && (
          <span
            title={t('chat.answerReady')}
            aria-label={t('chat.answerReady')}
            className="shrink-0 mr-1.5 w-1.5 h-1.5 rounded-full bg-itb"
          />
        )}

        <button
          ref={menuButtonRef}
          onClick={openMenu}
          aria-label={t('chat.sessionOptions')}
          aria-haspopup="menu"
          aria-expanded={menuOpen}
          /* Revealed on hover/focus so the list stays quiet at rest, but kept
             mounted so keyboard users can still reach it. */
          className={`shrink-0 mr-1 p-1 rounded-md text-muted-foreground
                      hover:bg-black/10 dark:hover:bg-white/10 hover:text-foreground
                      transition-opacity focus-visible:opacity-100
                      ${menuOpen || isActive ? 'opacity-100' : 'opacity-0 group-hover:opacity-100'}`}
        >
          <MoreHorizontal size={15} />
        </button>
      </div>

      {menuOpen &&
        anchor &&
        createPortal(
          <div
            ref={menuRef}
            role="menu"
            style={{ top: anchor.top, left: anchor.left, width: MENU_WIDTH }}
            className="fixed z-50 rounded-xl border border-border bg-surface shadow-xl p-1.5"
          >
            <button
              role="menuitem"
              onClick={startRename}
              className="w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-sm
                         text-foreground-secondary hover:bg-black/5 dark:hover:bg-white/5
                         hover:text-foreground transition-colors"
            >
              <Pencil size={15} />
              {t('chat.rename')}
            </button>
            <button
              role="menuitem"
              onClick={() => {
                setMenuOpen(false);
                setConfirmOpen(true);
              }}
              className="w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-sm
                         text-foreground-secondary hover:bg-black/5 dark:hover:bg-white/5
                         hover:text-red-600 dark:hover:text-red-400 transition-colors"
            >
              <Trash2 size={15} />
              {t('common.delete')}
            </button>
          </div>,
          document.body,
        )}

      <ConfirmDialog
        open={confirmOpen}
        variant="danger"
        icon={<Trash2 size={18} />}
        title={t('chat.deleteTitle')}
        description={t('chat.deleteBody', { name: session.title })}
        confirmLabel={t('common.delete')}
        isPending={remove.isPending}
        onConfirm={confirmDelete}
        onCancel={() => setConfirmOpen(false)}
      />
    </>
  );
};
