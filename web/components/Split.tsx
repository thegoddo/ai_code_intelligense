import type { ReactNode } from "react";
import type { Finding, Line } from "@/lib/api";
import { type Focus, Listing } from "./Listing";
import styles from "./Split.module.css";

type Props = {
  isHidden: boolean;
  isBusy: boolean;
  lines: Line[];
  findings?: Finding[];
  focus?: Focus;
  children: ReactNode;
};

/** Questions and results on the left, and the code they're about on the right. */
export function Split({ isHidden, isBusy, lines, findings, focus, children }: Props) {
  return (
    <main className={styles.split} hidden={isHidden}>
      <div className={styles.panel}>{children}</div>
      <div className={styles.desk} data-empty={!lines.length || undefined}>
        <Listing
          lines={lines}
          findings={findings}
          focus={focus}
          isFeeding={isBusy}
          className={styles.sheet}
        />
      </div>
    </main>
  );
}
