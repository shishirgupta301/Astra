"use client";

import { useDashboard } from "./layout";
import styles from "./dashboard.module.scss";

export default function DashboardPage() {
  const { user } = useDashboard();

  return (
    <div>
      <h2 className={styles.heading}>
        Hello{user?.first_name ? `, ${user.first_name}` : ""}!
      </h2>
      <p className={styles.subheading}>
        This is your dashboard. The sidebar slides open and closed — try the
        toggle in the top bar.
      </p>

      <div className={styles.grid}>
        <section className={styles.panel}>
          <p className={styles.panelLabel}>Email</p>
          <p className={styles.panelValue}>{user?.email ?? "—"}</p>
        </section>
        <section className={styles.panel}>
          <p className={styles.panelLabel}>Username</p>
          <p className={styles.panelValue}>{user?.username ?? "—"}</p>
        </section>
        <section className={styles.panel}>
          <p className={styles.panelLabel}>Phone</p>
          <p className={styles.panelValue}>{user?.profile?.phone_number || "—"}</p>
        </section>
        <section className={styles.panel}>
          <p className={styles.panelLabel}>Telegram chat ID</p>
          <p className={styles.panelValue}>
            {user?.profile?.telegram_chat_id || "—"}
          </p>
        </section>
      </div>
    </div>
  );
}
