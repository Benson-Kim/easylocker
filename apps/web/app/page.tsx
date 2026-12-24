import { describeEnvironment } from "@/lib/environment";

export default function HomePage() {
  return (
    <main>
      <h1>EasyLocker</h1>
      <p>{describeEnvironment(process.env.NODE_ENV)}</p>
    </main>
  );
}
