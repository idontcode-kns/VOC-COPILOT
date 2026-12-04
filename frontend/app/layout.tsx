import type { Metadata } from "next";
import type { ReactNode } from "react";

import { Shell } from "@/components/Shell";

import { Providers } from "./providers";
import "./globals.css";

export const metadata: Metadata = {
  title: "Copilot Pulse",
  description: "Evidence-backed Voice of Customer intelligence",
};

// Runs before first paint so the saved (or system) theme applies without a flash.
const themeScript = `try{var t=localStorage.getItem("pulse.theme");if(!t){t=window.matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light"}if(t==="dark"){document.documentElement.classList.add("dark")}}catch(e){}`;

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body>
        <Providers>
          <Shell>{children}</Shell>
        </Providers>
      </body>
    </html>
  );
}