import { redirect } from "next/navigation";

import { Home } from "../features/home/Home";
import { isDemoEnabled } from "../lib/demoAccess";
import { HOME_PATH } from "../lib/navigation/returnPath";

export default function HomePage() {
  if (!isDemoEnabled(process.env)) redirect(HOME_PATH);
  return <Home />;
}
