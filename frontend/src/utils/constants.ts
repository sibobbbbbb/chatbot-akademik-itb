export const APP_COLORS = {
  ITB_NAVY: '#1e3a5f',
  ITB_GOLD: '#F3C20C',
  CYAN: '#2d9596',
} as const;

// ChatGPT-style neutral light shell, ITB gold as the single accent.
export const LIGHT = {
  BG_APP:      '#ffffff',
  BG_SIDEBAR:  '#f9f9f9',
  BG_SURFACE:  '#f4f4f4',
  BG_ELEVATED: '#ececec',
  BORDER_SUBTLE:   '#ececec',
  BORDER_VISIBLE:  '#e3e3e3',
  TEXT_PRIMARY:    '#0d0d0d',
  TEXT_MUTED:      '#6b7280',
  TEXT_PLACEHOLDER:'#9ca3af',
  // Darkened for AA text contrast on white; ACCENT_GOLD_RING/STRONG stay
  // closer to true ITB gold for non-text/decorative use.
  ACCENT_GOLD:       '#8a6d1f',
  ACCENT_GOLD_RING:  '#b8860b',
  ACCENT_GOLD_STRONG:'#F3C20C',
  ACCENT_GOLD_SOFT:  'rgba(138,109,31,0.10)',
} as const;
