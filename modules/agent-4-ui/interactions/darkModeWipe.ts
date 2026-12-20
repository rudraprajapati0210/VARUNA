export type ThemeName = "dark" | "light";
type VT = { ready: Promise<void> };

/** Circular reveal from the trigger element using View Transitions; plain swap if unsupported or reduced motion. */
export function setThemeWithWipe(theme: ThemeName, origin?: HTMLElement | null) {
  const root = document.documentElement;
  const apply = () => { root.dataset.theme = theme; };
  const doc = document as unknown as { startViewTransition?: (cb: () => void) => VT };
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches || !doc.startViewTransition) return apply();
  const r = origin?.getBoundingClientRect();
  const x = r ? r.left + r.width / 2 : window.innerWidth / 2, y = r ? r.top + r.height / 2 : window.innerHeight / 2;
  const rad = Math.hypot(Math.max(x, window.innerWidth - x), Math.max(y, window.innerHeight - y));
  doc.startViewTransition(apply).ready.then(() =>
    root.animate({ clipPath: [`circle(0px at ${x}px ${y}px)`, `circle(${rad}px at ${x}px ${y}px)`] },
      { duration: 600, easing: "cubic-bezier(.2,.8,.2,1)", pseudoElement: "::view-transition-new(root)" })
  ).catch(() => {});
}
