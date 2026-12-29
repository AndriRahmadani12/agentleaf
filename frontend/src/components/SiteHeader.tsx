"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { ThemeToggle } from "@/components/ThemeToggle";

const LINKS = [
  { href: "/", label: "Agents" },
  { href: "/catalog", label: "Catalog" },
  { href: "/models", label: "Models" },
  { href: "/knowledge", label: "Knowledge" },
];

export function SiteHeader() {
  const path = usePathname();
  return (
    <header className="site-header">
      <div className="frame">
        <span className="brand">
          <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">
            <path d="M4 20V9a5 5 0 0 1 5-5h11v11a5 5 0 0 1-5 5H4Z" fill="currentColor" />
            <path d="M4 20 14.5 9.5" stroke="var(--sheet)" strokeWidth="1.5" strokeLinecap="round" />
          </svg>
          agentleaf
        </span>
        <nav className="site-nav" aria-label="Main">
          {LINKS.map((link) => (
            <Link key={link.href} href={link.href} aria-current={path === link.href ? "page" : undefined}>
              {link.label}
            </Link>
          ))}
        </nav>
        <ThemeToggle />
      </div>
    </header>
  );
}
