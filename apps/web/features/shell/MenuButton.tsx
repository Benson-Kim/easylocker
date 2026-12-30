import type { ComponentType, ReactNode } from "react";

import styles from "./MenuList.module.css";

export function MenuButton({
  Icon,
  onClick,
  children,
}: {
  Icon: ComponentType<{ className?: string; "aria-hidden"?: boolean }>;
  onClick: () => void;
  children: ReactNode;
}) {
  return (
    <button type="button" className={styles.row} onClick={onClick}>
      <Icon className={styles.icon ?? ""} aria-hidden />
      {children}
    </button>
  );
}
