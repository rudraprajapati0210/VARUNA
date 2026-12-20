import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import "../tokens/tokens.css";
import "./globals.css";

export const metadata: Metadata = { title: "VARUNA", description: "Conversational Earth and climate intelligence" };
export const viewport: Viewport = { width: "device-width", initialScale: 1, themeColor: "#07131a" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="en" data-theme="dark" suppressHydrationWarning><body>{children}</body></html>;
}
