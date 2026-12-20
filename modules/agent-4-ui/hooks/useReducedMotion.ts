"use client";
import { useEffect, useState } from "react";

function useMedia(query: string) {
  const [match, setMatch] = useState(false);
  useEffect(() => {
    const m = window.matchMedia(query);
    setMatch(m.matches);
    const f = () => setMatch(m.matches);
    m.addEventListener("change", f);
    return () => m.removeEventListener("change", f);
  }, [query]);
  return match;
}
export const useReducedMotion = () => useMedia("(prefers-reduced-motion: reduce)");
/** True on devices with a mouse-like pointer (used to disable magnetic/tilt on touch). */
export const useFinePointer = () => useMedia("(hover: hover) and (pointer: fine)");
