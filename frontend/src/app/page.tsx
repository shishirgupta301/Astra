import Link from "next/link";

import ThemeToggle from "@/components/ThemeToggle";
import styles from "./page.module.scss";

const features = [
  {
    title: "JWT authentication",
    text: "Register, login, token refresh with rotation and blacklisting — powered by SimpleJWT.",
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
        <rect x="3" y="11" width="18" height="10" rx="2" />
        <path d="M7 11V7a5 5 0 0 1 10 0v4" />
      </svg>
    ),
  },
  {
    title: "Standard response envelope",
    text: "Every API call returns { success, message, data, errors } — predictable contracts for the UI.",
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
        <path d="M21 8a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2z" />
        <path d="M7 9h6M7 13h10" />
      </svg>
    ),
  },
  {
    title: "Global error handling",
    text: "Typed AppExceptions are converted into consistent, documented error responses.",
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
        <path d="M12 9v4M12 17h.01" />
        <path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z" />
      </svg>
    ),
  },
  {
    title: "Built-in pagination",
    text: "Page-number pagination with metadata (count, total_pages, next/previous) out of the box.",
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
        <path d="M3 6h18M3 12h18M3 18h12" />
      </svg>
    ),
  },
  {
    title: "Request tracing",
    text: "X-Request-ID on every request correlates client errors with backend logs.",
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
        <circle cx="11" cy="11" r="7" />
        <path d="m21 21-4.3-4.3" />
      </svg>
    ),
  },
  {
    title: "Docker-ready",
    text: "One command brings up Postgres, the Django API, and this Next.js app — seeded and healthy.",
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
        <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z" />
        <path d="m3.3 7 8.7 5 8.7-5M12 22V12" />
      </svg>
    ),
  },
];

export default function Home() {
  return (
    <div className={styles.main}>
      <div className="bg-shades" aria-hidden />
      <div className="bg-dots" aria-hidden />
      <div className={`${styles.orb} ${styles.orbOne}`} />
      <div className={`${styles.orb} ${styles.orbTwo}`} />

      <nav className={styles.nav}>
        <span className={styles.brand}>
          <span className={styles.brandMark}>A</span>
          Astra
        </span>
        <div className={styles.navActions}>
          <ThemeToggle />
          <Link href="/login">Log in</Link>
          <Link href="/register" className={styles.ctaLink}>
            Get started
          </Link>
        </div>
      </nav>

      <section className={styles.hero}>
        <span className={styles.badge}>Django 6 · REST Framework · Next.js 16</span>
        <h1 className={styles.title}>
          Ship your product,
          <br />
          <span className={styles.titleAccent}>not your plumbing.</span>
        </h1>
        <p className={styles.subtitle}>
          A production-minded starter: secure JWT auth, standardized API
          responses, global exception handling, pagination, tracing, and a
          Dockerized full-stack setup — all wired together.
        </p>
        <div className={styles.ctaRow}>
          <Link href="/register" className={styles.primary}>
            Create an account
          </Link>
          <Link href="/login" className={styles.ghost}>
            Log in
          </Link>
        </div>
      </section>

      <section className={styles.features}>
        {features.map((f) => (
          <article key={f.title} className={styles.card}>
            <span className={styles.cardIcon}>{f.icon}</span>
            <h3 className={styles.cardTitle}>{f.title}</h3>
            <p className={styles.cardText}>{f.text}</p>
          </article>
        ))}
      </section>

      <footer className={styles.footer}>
        <span>Astra — Django + DRF + Next.js</span>
        <span>API docs at /api/docs/</span>
      </footer>
    </div>
  );
}
