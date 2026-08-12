# Code Block Styling (Claude-style) — Design

## Goal
Chat bot responses currently render fenced code blocks with only minimal Tailwind Typography styling (no syntax colors, no copy button). Bring them to Claude/ChatGPT parity: syntax-highlighted, dark code surface, copy button, language label.

## Scope
`frontend/src/features/chat/components/MessageBubble.tsx` only — the assistant-message markdown renderer. No backend changes, no changes to user-message bubbles or inline code styling beyond what's noted below.

## Approach
Use `rehype-highlight` (highlight.js under the hood) as a `rehypePlugins` entry alongside the existing `remarkGfm`. Rejected alternatives:
- `react-syntax-highlighter` — heavier bundle, requires manual per-language registration for a "light build"; unnecessary for this app's occasional code snippets.
- `shiki` — best fidelity (VS Code-grade) but async and heavier; not justified for a document-RAG chatbot where code blocks are incidental.

## Visual design
- **Block code** (fenced ```` ``` ````): wrapped in a custom `pre` renderer —
  - Dark background (`#1e1e1e`-ish) regardless of the app's light theme, matching Claude/ChatGPT convention (code blocks stay dark even on light pages for syntax-highlight contrast).
  - Header row: detected language label (left, e.g. "javascript", parsed from the `language-*` class highlight.js assigns), copy button (right).
  - Rounded corners, monospace font, `overflow-x-auto` for long lines.
  - Copy button: `lucide-react` `Copy`/`Check` icon swap, reads text via a `ref` to the `<code>` DOM node (`.textContent`) rather than walking React children — robust regardless of highlight.js's internal span structure. Reverts to the copy icon ~2s after a click.
- **Inline code** (`` `single backticks` ``): unchanged treatment — small gray pill, monospace, no header/copy button. Distinguished from block code because rehype-highlight only adds a `language-*`/`hljs` class to `code` elements that are children of `pre`; inline `code` nodes have no such class.
- Highlight.js theme: a dark theme (e.g. `atom-one-dark`) imported as CSS, scoped so it only affects `.hljs` — doesn't touch the rest of the light UI.

## Streaming behavior
While a message is mid-stream, `MessageBubble` already renders the full markdown path once `message.content` is non-empty (only the pre-first-token state shows the typing indicator). Code blocks will therefore re-highlight on every token update, same as Claude/ChatGPT's own visible "flash" while a code block is still being written. No debouncing — accepted trade-off given expected code-block frequency and size in this app.

## Out of scope
- Line numbers, diff highlighting, or per-line annotations.
- Changing the user-message bubble style.
- Dark mode for the rest of the app (unrelated to this change; code blocks are dark by design regardless of page theme, same as Claude/ChatGPT).
