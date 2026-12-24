import { Home } from "../features/home/Home";
import { isDemoEnabled } from "../lib/demoAccess";

export default function HomePage() {
  return <Home showDemo={isDemoEnabled(process.env)} />;
}
