"use client";
import { useState } from "react";

export function ToggleSquash({ label, checked, onChange, swatch }: {
  label: string; checked: boolean; onChange: (v: boolean) => void; swatch?: string;
}) {
  const [squash, setSquash] = useState(false);
  return (
    <button type="button" role="switch" aria-checked={checked} data-on={checked} className="tsq"
      onClick={() => { setSquash(true); onChange(!checked); }}>
      <span className="tsq-track"><span className={"tsq-knob" + (squash ? " tsq-squash" : "")} onAnimationEnd={() => setSquash(false)} /></span>
      {swatch && <span className="tsq-swatch" style={{ background: swatch }} aria-hidden />}
      <span>{label}</span>
    </button>
  );
}
