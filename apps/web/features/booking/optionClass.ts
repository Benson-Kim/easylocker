import styles from "./Booking.module.css";

export function optionClass(isChosen: boolean, isDisabled = false): string {
  const look = isChosen ? styles.chosen : isDisabled ? styles.blocked : "";
  return `${styles.option} ${look}`.trim();
}
