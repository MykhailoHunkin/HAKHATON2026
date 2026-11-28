import type { Metadata } from "next";
import { Bricolage_Grotesque, Geist, Geist_Mono } from "next/font/google";
import AppShell from "@/components/AppShell";
import "./globals.css";

const body = Geist({ variable: "--font-body", subsets: ["latin"] });
const mono = Geist_Mono({ variable: "--font-mono", subsets: ["latin"] });
const display = Bricolage_Grotesque({ variable: "--font-display", subsets: ["latin"], weight: ["500", "700", "800"] });

export const metadata: Metadata = {
  title: "SkillForge — learn it, don't just look it up",
  description: "An AI tutor for middle school that never gives away the answer: logical chains, hint ladders, skill cards and a teacher dashboard.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className={`${body.variable} ${mono.variable} ${display.variable} min-w-[1100px] font-sans text-[16.5px] antialiased`}>
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}
