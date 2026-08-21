"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useCallback, useEffect, useState } from "react";

import ThemeToggle from "@/components/ThemeToggle";
import PasswordField from "@/components/PasswordField";
import {
  ApiError,
  apiFetch,
  fetchCaptcha,
  isAuthenticated,
  setTokens,
  type CaptchaChallenge,
} from "@/lib/api";
import type { TokenPair } from "@/types/auth";
import styles from "@/styles/auth.module.scss";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [captcha, setCaptcha] = useState<CaptchaChallenge | null>(null);
  const [captchaAnswer, setCaptchaAnswer] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const loadCaptcha = useCallback(async () => {
    setCaptchaAnswer("");
    try {
      setCaptcha(await fetchCaptcha());
    } catch {
      setCaptcha(null);
    }
  }, []);

  useEffect(() => {
    loadCaptcha();
  }, [loadCaptcha]);

  // Already logged in? Go straight to the dashboard.
  if (isAuthenticated()) {
    router.replace("/dashboard");
  }

  async function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!captcha) return;
    setError(null);
    setSubmitting(true);
    try {
      const tokens = await apiFetch<TokenPair>("/api/v1/auth/jwt/create/", {
        method: "POST",
        body: JSON.stringify({
          email,
          password,
          captcha_id: captcha.id,
          captcha_answer: captchaAnswer,
        }),
      });
      setTokens(tokens.access, tokens.refresh);
      router.replace("/dashboard");
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Could not reach the server. Is the backend running?");
      }
      // Captchas are single-use — always present a fresh one after a failure.
      await loadCaptcha();
      setSubmitting(false);
    }
  }

  return (
    <div className={styles.wrapper}>
      <div className="bg-shades" aria-hidden />
      <div className="bg-dots" aria-hidden />
      <span className={styles.themeSlot}>
        <ThemeToggle />
      </span>

      <div className={styles.card}>
        <div className={styles.brandRow}>
          <span className={styles.brandMark}>A</span>
          <span className={styles.brandName}>Astra</span>
        </div>
        <h1 className={styles.title}>Welcome back</h1>
        <p className={styles.subtitle}>Log in to continue to your dashboard.</p>

        <form className={styles.form} onSubmit={handleSubmit} noValidate>
          {error && (
            <div className={styles.alert} role="alert">
              {error}
            </div>
          )}

          <div className={styles.field}>
            <label className={styles.label} htmlFor="email">
              Email
            </label>
            <input
              id="email"
              className={styles.input}
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
            />
          </div>

          <PasswordField
            id="password"
            label="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
            required
            placeholder="Your password"
          />

          <div className={styles.field}>
            <label className={styles.label} htmlFor="captcha">
              Captcha
            </label>
            <div className={styles.captchaRow}>
              <span
                className={styles.captchaBox}
                aria-label="CAPTCHA challenge"
                dangerouslySetInnerHTML={{
                  __html:
                    captcha?.svg ??
                    '<span style="font-size:0.8rem;opacity:.6">Loading…</span>',
                }}
              />
              <button
                type="button"
                className={styles.captchaRefresh}
                onClick={loadCaptcha}
                aria-label="Get a new captcha"
                title="New captcha"
              >
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
                  <path d="M21 12a9 9 0 1 1-2.64-6.36" />
                  <path d="M21 3v6h-6" />
                </svg>
              </button>
              <input
                id="captcha"
                className={styles.input}
                type="text"
                inputMode="numeric"
                required
                value={captchaAnswer}
                onChange={(e) => setCaptchaAnswer(e.target.value)}
                placeholder="Answer"
                autoComplete="off"
              />
            </div>
          </div>

          <button
            className={styles.submit}
            type="submit"
            disabled={submitting || !captcha}
          >
            {submitting ? "Logging in..." : "Log in"}
          </button>
        </form>

        <p className={styles.switchLine}>
          No account yet?{" "}
          <Link href="/register" className={styles.switchLink}>
            Create one
          </Link>
        </p>
      </div>
    </div>
  );
}
