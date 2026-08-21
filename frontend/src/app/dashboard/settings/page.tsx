"use client";

import styles from "../dashboard.module.scss";

export default function SettingsPage() {
  return (
    <div>
      <h2 className={styles.heading}>Settings</h2>
      <p className={styles.subheading}>
        Workspace preferences will live here — notifications, security, and
        integrations.
      </p>

      <section className={styles.panel}>
        <p className={styles.panelLabel}>Coming soon</p>
        <p className={styles.panelValue}>
          Nothing to configure yet. Extend this page as your product grows.
        </p>
      </section>
    </div>
  );
}
