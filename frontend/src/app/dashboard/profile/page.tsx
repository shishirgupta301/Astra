"use client";

import { FormEvent, useEffect, useState } from "react";

import { ApiError, apiFetch } from "@/lib/api";
import type { User } from "@/types/auth";
import { useDashboard } from "../layout";
import styles from "../dashboard.module.scss";

interface ProfileForm {
  first_name: string;
  last_name: string;
  telegram_chat_id: string;
  phone_number: string;
}

export default function ProfilePage() {
  const { user, refreshUser } = useDashboard();
  const [form, setForm] = useState<ProfileForm>({
    first_name: "",
    last_name: "",
    telegram_chat_id: "",
    phone_number: "",
  });
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (user) {
      setForm({
        first_name: user.first_name,
        last_name: user.last_name,
        telegram_chat_id: user.profile?.telegram_chat_id ?? "",
        phone_number: user.profile?.phone_number ?? "",
      });
    }
  }, [user]);

  function update(field: keyof ProfileForm) {
    return (e: React.ChangeEvent<HTMLInputElement>) =>
      setForm((prev) => ({ ...prev, [field]: e.target.value }));
  }

  async function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setSaving(true);
    setSaved(false);
    setError(null);
    try {
      await apiFetch<User>("/api/v1/auth/profile/", {
        method: "PUT",
        body: JSON.stringify(form),
      });
      await refreshUser();
      setSaved(true);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? `${err.message}${err.errors ? ` — ${JSON.stringify(err.errors)}` : ""}`
          : "Could not reach the server.",
      );
    } finally {
      setSaving(false);
    }
  }

  return (
    <div>
      <h2 className={styles.heading}>Profile</h2>
      <p className={styles.subheading}>
        Update your personal details. Email and username are managed by the
        backend.
      </p>

      <form className={styles.formCard} onSubmit={handleSubmit}>
        {error && (
          <div className={styles.errorNote} role="alert">
            {error}
          </div>
        )}
        {saved && (
          <div className={styles.successNote}>Profile saved successfully.</div>
        )}

        <div className={styles.row}>
          <div className={styles.field}>
            <label className={styles.label} htmlFor="firstName">
              First name
            </label>
            <input
              id="firstName"
              className={styles.input}
              value={form.first_name}
              onChange={update("first_name")}
              autoComplete="given-name"
            />
          </div>
          <div className={styles.field}>
            <label className={styles.label} htmlFor="lastName">
              Last name
            </label>
            <input
              id="lastName"
              className={styles.input}
              value={form.last_name}
              onChange={update("last_name")}
              autoComplete="family-name"
            />
          </div>
        </div>

        <div className={styles.field}>
          <label className={styles.label} htmlFor="telegram">
            Telegram chat ID
          </label>
          <input
            id="telegram"
            className={styles.input}
            value={form.telegram_chat_id}
            onChange={update("telegram_chat_id")}
            placeholder="123456789"
          />
        </div>

        <div className={styles.field}>
          <label className={styles.label} htmlFor="phone">
            Phone number
          </label>
          <input
            id="phone"
            className={styles.input}
            value={form.phone_number}
            onChange={update("phone_number")}
            placeholder="+911234567890"
            autoComplete="tel"
          />
        </div>

        <button type="submit" className={styles.saveButton} disabled={saving}>
          {saving ? "Saving..." : "Save changes"}
        </button>
      </form>
    </div>
  );
}
