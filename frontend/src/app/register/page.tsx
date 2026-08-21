"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";

import ThemeToggle from "@/components/ThemeToggle";
import PasswordField from "@/components/PasswordField";
import {
  ApiError,
  apiFetch,
  setTokens,
} from "@/lib/api";
import type { TokenPair } from "@/types/auth";
import styles from "@/styles/auth.module.scss";

interface RegisterResponse {
  id: number;
  email: string;
}

export default function RegisterPage() {
  const router = useRouter();
  const [form, setForm] = useState({
    email: "",
    username: "",
    firstName: "",
    lastName: "",
    password: "",
  });
  const [fieldErrors, setFieldErrors] = useState<Record<string, string[]>>({});
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  function update(field: keyof typeof form) {
    return (e: React.ChangeEvent<HTMLInputElement>) =>
      setForm((prev) => ({ ...prev, [field]: e.target.value }));
  }

  async function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    setFieldErrors({});
    setSubmitting(true);
    try {
      await apiFetch<RegisterResponse>("/api/v1/auth/register/", {
        method: "POST",
        body: JSON.stringify({
          email: form.email,
          username: form.username,
          first_name: form.firstName,
          last_name: form.lastName,
          password: form.password,
        }),
      });

      // Auto-login after successful registration.
      const tokens = await apiFetch<TokenPair>("/api/v1/auth/jwt/create/", {
        method: "POST",
        body: JSON.stringify({ email: form.email, password: form.password }),
      });
      setTokens(tokens.access, tokens.refresh);
      router.replace("/dashboard");
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
        setFieldErrors(err.errors ?? {});
      } else {
        setError("Could not reach the server. Is the backend running?");
      }
      setSubmitting(false);
    }
  }

  function inputClass(field: string): string {
    return fieldErrors[field]
      ? `${styles.input} ${styles.inputInvalid}`
      : styles.input;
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
        <h1 className={styles.title}>Create your account</h1>
        <p className={styles.subtitle}>
          Use at least 8 characters — common passwords are rejected.
        </p>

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
              className={inputClass("email")}
              type="email"
              autoComplete="email"
              required
              value={form.email}
              onChange={update("email")}
              placeholder="you@example.com"
            />
            {fieldErrors.email && (
              <span className={styles.fieldError}>{fieldErrors.email[0]}</span>
            )}
          </div>

          <div className={styles.field}>
            <label className={styles.label} htmlFor="username">
              Username
            </label>
            <input
              id="username"
              className={inputClass("username")}
              type="text"
              autoComplete="username"
              required
              value={form.username}
              onChange={update("username")}
              placeholder="johndoe"
            />
            {fieldErrors.username && (
              <span className={styles.fieldError}>
                {fieldErrors.username[0]}
              </span>
            )}
          </div>

          <div className={styles.row}>
            <div className={styles.field}>
              <label className={styles.label} htmlFor="firstName">
                First name
              </label>
              <input
                id="firstName"
                className={styles.input}
                type="text"
                autoComplete="given-name"
                value={form.firstName}
                onChange={update("firstName")}
              />
            </div>
            <div className={styles.field}>
              <label className={styles.label} htmlFor="lastName">
                Last name
              </label>
              <input
                id="lastName"
                className={styles.input}
                type="text"
                autoComplete="family-name"
                value={form.lastName}
                onChange={update("lastName")}
              />
            </div>
          </div>

          <PasswordField
            id="password"
            label="Password"
            value={form.password}
            onChange={update("password")}
            autoComplete="new-password"
            required
            placeholder="Minimum 8 characters"
            inputClassName={inputClass("password")}
          />
          {fieldErrors.password && (
            <span className={styles.fieldError}>
              {fieldErrors.password[0]}
            </span>
          )}

          <button
            className={styles.submit}
            type="submit"
            disabled={submitting}
          >
            {submitting ? "Creating account..." : "Create account"}
          </button>
        </form>

        <p className={styles.switchLine}>
          Already have an account?{" "}
          <Link href="/login" className={styles.switchLink}>
            Log in
          </Link>
        </p>
      </div>
    </div>
  );
}
