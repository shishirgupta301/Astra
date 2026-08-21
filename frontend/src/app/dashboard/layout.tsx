"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import ThemeToggle from "@/components/ThemeToggle";
import { apiFetch, clearTokens, isAuthenticated } from "@/lib/api";
import type { User } from "@/types/auth";
import styles from "./dashboard.module.scss";

interface DashboardContextValue {
  user: User | null;
  refreshUser: () => Promise<void>;
  logout: () => void;
}

const DashboardContext = createContext<DashboardContextValue>({
  user: null,
  refreshUser: async () => {},
  logout: () => {},
});

export function useDashboard() {
  return useContext(DashboardContext);
}

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", title: "Dashboard" },
  { href: "/dashboard/profile", label: "Profile", title: "Profile" },
  { href: "/dashboard/settings", label: "Settings", title: "Settings" },
];

function IconGrid() {
  return (
    <svg className={styles.icon} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <rect x="3" y="3" width="7" height="7" rx="1.5" />
      <rect x="14" y="3" width="7" height="7" rx="1.5" />
      <rect x="3" y="14" width="7" height="7" rx="1.5" />
      <rect x="14" y="14" width="7" height="7" rx="1.5" />
    </svg>
  );
}

function IconUser() {
  return (
    <svg className={styles.icon} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <circle cx="12" cy="8" r="4" />
      <path d="M4 21c0-4 3.6-6.5 8-6.5s8 2.5 8 6.5" />
    </svg>
  );
}

function IconGear() {
  return (
    <svg className={styles.icon} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <circle cx="12" cy="12" r="3" />
      <path d="M19.4 15a1.7 1.7 0 0 0 .34 1.87l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.7 1.7 0 0 0-1.87-.34 1.7 1.7 0 0 0-1 1.55V21a2 2 0 1 1-4 0v-.09a1.7 1.7 0 0 0-1-1.55 1.7 1.7 0 0 0-1.87.34l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.7 1.7 0 0 0 .34-1.87 1.7 1.7 0 0 0-1.55-1H3a2 2 0 1 1 0-4h.09a1.7 1.7 0 0 0 1.55-1 1.7 1.7 0 0 0-.34-1.87l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.7 1.7 0 0 0 1.87.34h.09a1.7 1.7 0 0 0 1-1.55V3a2 2 0 1 1 4 0v.09a1.7 1.7 0 0 0 1 1.55 1.7 1.7 0 0 0 1.87-.34l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.7 1.7 0 0 0-.34 1.87v.09a1.7 1.7 0 0 0 1.55 1H21a2 2 0 1 1 0 4h-.09a1.7 1.7 0 0 0-1.55 1z" />
    </svg>
  );
}

function IconLogout() {
  return (
    <svg className={styles.icon} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
      <path d="M16 17l5-5-5-5" />
      <path d="M21 12H9" />
    </svg>
  );
}

const NAV_ICONS: Record<string, ReactNode> = {
  "/dashboard": <IconGrid />,
  "/dashboard/profile": <IconUser />,
  "/dashboard/settings": <IconGear />,
};

function initials(user: User | null): string {
  if (!user) return "?";
  const name = `${user.first_name} ${user.last_name}`.trim();
  if (name) {
    return name
      .split(/\s+/)
      .map((p) => p[0])
      .join("")
      .toUpperCase()
      .slice(0, 2);
  }
  return user.username.slice(0, 2).toUpperCase();
}

export default function DashboardLayout({ children }: LayoutProps<"/dashboard">) {
  const router = useRouter();
  const pathname = usePathname();
  const [user, setUser] = useState<User | null>(null);
  const [checking, setChecking] = useState(true);
  const [open, setOpen] = useState(true);

  const refreshUser = useCallback(async () => {
    const me = await apiFetch<User>("/api/v1/auth/profile/");
    setUser(me);
  }, []);

  const logout = useCallback(() => {
    clearTokens();
    router.replace("/login");
  }, [router]);

  useEffect(() => {
    if (!isAuthenticated()) {
      router.replace("/login");
      return;
    }
    refreshUser()
      .catch(() => {
        clearTokens();
        router.replace("/login");
      })
      .finally(() => setChecking(false));
  }, [refreshUser, router]);

  const contextValue = useMemo(
    () => ({ user, refreshUser, logout }),
    [user, refreshUser, logout],
  );

  if (checking) {
    return <div className={styles.loadingScreen}>Loading...</div>;
  }

  const activeTitle =
    NAV_ITEMS.find((item) => pathname.startsWith(item.href))?.title ?? "Dashboard";

  return (
    <DashboardContext.Provider value={contextValue}>
      <div className={styles.shell}>
        <aside
          className={`${styles.sidebar} ${open ? styles.expanded : styles.collapsed}`}
        >
          <div className={styles.sidebarTop}>
            <span className={styles.brandMark}>A</span>
            <span className={styles.brandName}>Astra</span>
          </div>

          <nav className={styles.nav}>
            {NAV_ITEMS.map((item) => {
              const active =
                item.href === "/dashboard"
                  ? pathname === "/dashboard"
                  : pathname.startsWith(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`${styles.navItem} ${active ? styles.navItemActive : ""}`}
                  title={item.label}
                >
                  {NAV_ICONS[item.href]}
                  <span className={styles.label}>{item.label}</span>
                </Link>
              );
            })}
          </nav>

          <div className={styles.sidebarFooter}>
            <button
              type="button"
              className={styles.logoutButton}
              onClick={logout}
              title="Log out"
            >
              <IconLogout />
              <span className={styles.sidebarFooterLabel}>Log out</span>
            </button>
          </div>
        </aside>

        <div className={styles.content}>
          <header className={styles.topbar}>
            <button
              type="button"
              className={styles.hamburger}
              onClick={() => setOpen((v) => !v)}
              aria-label="Toggle sidebar"
            >
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden>
                <path d="M3 6h18M3 12h18M3 18h18" />
              </svg>
            </button>
            <h1 className={styles.pageTitle}>{activeTitle}</h1>
            <span className={styles.userChip}>
              {user?.email}
              <ThemeToggle />
              <span className={styles.avatar}>{initials(user)}</span>
            </span>
          </header>

          <main className={styles.main}>{children}</main>
        </div>
      </div>
    </DashboardContext.Provider>
  );
}
