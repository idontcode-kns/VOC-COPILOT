"use client";

import clsx from "clsx";
import {
  AlertTriangle,
  Bot,
  CalendarClock,
  Layers,
  LayoutDashboard,
  Menu,
  MessageSquareText,
  Moon,
  Package,
  Radio,
  Settings,
  ShieldCheck,
  Sun,
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState, type ReactNode } from "react";

import { useProduct } from "@/hooks/useProduct";
import { useTheme } from "@/hooks/useTheme";

const NAV = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/products", label: "Products", icon: Package },
  { href: "/reviews", label: "Feedback", icon: MessageSquareText },
  { href: "/themes", label: "Themes", icon: Layers },
  { href: "/problems", label: "Problems", icon: AlertTriangle },
  { href: "/sources", label: "Sources", icon: Radio },
  { href: "/events", label: "Events", icon: CalendarClock },
  { href: "/evidence", label: "Evidence", icon: ShieldCheck },
  { href: "/copilot", label: "Copilot", icon: Bot },
  { href: "/settings", label: "Settings", icon: Settings },
];

function NavList({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  return (
    <nav className="flex flex-col gap-0.5 px-3">
      {NAV.map(({ href, label, icon: Icon }) => {
        const active = pathname === href || pathname.startsWith(`${href}/`);
        return (
          <Link
            key={href}
            href={href}
            onClick={onNavigate}
            className={clsx(
              "flex items-center gap-2.5 rounded-md px-3 py-2 text-sm font-medium",
              active ? "bg-accent/15 text-accent" : "text-muted hover:bg-subtle hover:text-fg",
            )}
          >
            <Icon className="h-4 w-4" aria-hidden />
            {label}
          </Link>
        );
      })}
    </nav>
  );
}

function Brand() {
  return (
    <div className="px-6 py-5">
      <p className="text-base font-semibold tracking-tight">Copilot Pulse</p>
      <p className="mt-0.5 text-xs text-muted">Evidence-backed product intelligence</p>
    </div>
  );
}

export function Shell({ children }: { children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const { theme, toggle } = useTheme();
  const { products, slug, setSlug } = useProduct();

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[232px_1fr]">
      <aside className="hidden border-r border-line bg-surface lg:sticky lg:top-0 lg:flex lg:h-screen lg:flex-col">
        <Brand />
        <NavList />
        <p className="mt-auto px-6 py-4 text-xs text-muted">
          Insight → Evidence → Diagnosis → Decision → Verification
        </p>
      </aside>

      {open && (
        <div className="fixed inset-0 z-30 flex lg:hidden">
          <div className="flex w-64 flex-col bg-surface shadow-xl">
            <div className="flex items-center justify-between pr-3">
              <Brand />
              <button
                type="button"
                aria-label="Close menu"
                onClick={() => setOpen(false)}
                className="rounded-md p-1.5 hover:bg-subtle"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <NavList onNavigate={() => setOpen(false)} />
          </div>
          <button
            type="button"
            aria-label="Close menu"
            className="flex-1 bg-black/40"
            onClick={() => setOpen(false)}
          />
        </div>
      )}

      <div className="flex min-w-0 flex-col">
        <header className="sticky top-0 z-20 flex items-center gap-3 border-b border-line bg-surface/90 px-4 py-2.5 backdrop-blur">
          <button
            type="button"
            aria-label="Open menu"
            onClick={() => setOpen(true)}
            className="rounded-md p-1.5 hover:bg-subtle lg:hidden"
          >
            <Menu className="h-5 w-5" />
          </button>
          {products.length > 0 && slug && (
            <label className="flex items-center gap-2 text-xs font-medium text-muted">
              Product
              <select
                value={slug}
                onChange={(e) => setSlug(e.target.value)}
                className="rounded-md border border-line bg-surface px-2 py-1.5 text-sm text-fg focus:outline-none focus:ring-2 focus:ring-accent/40"
              >
                {products.map((p) => (
                  <option key={p.id} value={p.slug}>
                    {p.name}
                  </option>
                ))}
              </select>
            </label>
          )}
          <button
            type="button"
            onClick={toggle}
            aria-label="Toggle dark mode"
            className="ml-auto rounded-md border border-line p-1.5 hover:bg-subtle"
          >
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
        </header>
        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6">{children}</main>
      </div>
    </div>
  );
}