"use client";
import type { ReactNode } from "react";

export function SkeletonBar({ w = "100%", h = 12 }: { w?: string | number; h?: number }) {
  return <span className="sk-bar" style={{ width: w, height: h }} />;
}
/** Skeleton and content share one grid cell, so swapping never shifts layout. */
export function SkeletonHandoff({ loading, skeleton, children, className }: {
  loading: boolean; skeleton: ReactNode; children: ReactNode; className?: string;
}) {
  return (
    <div className={"sk " + (className ?? "")} aria-busy={loading}>
      <div className="sk-ph" data-hide={!loading} aria-hidden>{skeleton}</div>
      <div className="sk-real" data-show={!loading}>{children}</div>
    </div>
  );
}
