/** Agent 4 design-token bridge. When Agent 4 tokens are present as CSS custom properties
 *  (--vt-*), they win; otherwise the module's own fallbacks apply. Nothing is hard-coded in components. */
export const TOKEN_MAP: Record<string, string> = {
  "--rk-ink": "var(--vt-color-text, #12212b)", "--rk-paper": "var(--vt-color-surface, #eef2f3)",
  "--rk-panel": "var(--vt-color-panel, #ffffff)", "--rk-line": "var(--vt-color-border, #c5d0d6)",
  "--rk-accent": "var(--vt-color-accent, #2f6f8f)", "--rk-warn": "var(--vt-color-warning, #8f5a12)",
  "--rk-danger": "var(--vt-color-danger, #a63d40)", "--rk-font": "var(--vt-font-body, system-ui, sans-serif)",
  "--rk-radius": "var(--vt-radius, 6px)", "--rk-motion": "var(--vt-motion-ms, 320ms)",
};
export const tokenStyle = TOKEN_MAP as unknown as React.CSSProperties;
import type React from "react";
