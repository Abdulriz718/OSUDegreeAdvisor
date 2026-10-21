import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "OSU CSE Degree Advisor | AI-Powered Course Planning",
  description: "Campus-specific course and degree advisor for Ohio State Computer Science & Engineering students with cited RAG answers.",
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
