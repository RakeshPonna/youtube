import type { Metadata } from "next";
import "./globals.css";
import Sidebar from "@/components/Sidebar";

export const metadata: Metadata = {
  title: "Zeal_into_myworld — YouTube Automation",
  description: "AI-powered YouTube automation system: research, script, voiceover, render, publish — fully autonomous.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <div className="app-shell">
          <Sidebar />
          <main className="main-content grid-bg">
            {children}
          </main>
        </div>
      </body>
    </html>
  );
}
