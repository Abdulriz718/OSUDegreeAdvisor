import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "OSU CSE Degree Advisor",
  description: "Check prerequisites and degree requirements for Ohio State CSE courses, with sources.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="antialiased selection:bg-osu-scarlet selection:text-white">
        {children}
      </body>
    </html>
  );
}
