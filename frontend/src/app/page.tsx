import { Chat } from "../components/Chat";
import { EligibilityPanel } from "../components/EligibilityPanel";
import { Header } from "../components/Header";

export default function Home() {
  return (
    <>
      <Header />
      <main className="mx-auto grid max-w-7xl gap-8 px-4 py-6 sm:px-6 lg:grid-cols-[minmax(0,1fr)_360px]">
        <Chat />
        <EligibilityPanel />
      </main>
    </>
  );
}
