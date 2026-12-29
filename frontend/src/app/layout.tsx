import type { Metadata } from "next";
import { Instrument_Sans, Newsreader } from "next/font/google";

import { THEME_BOOT_SCRIPT } from "@/lib/theme";

import "@xyflow/react/dist/style.css";
import "../styles.css";

const newsreader = Newsreader({ subsets: ["latin"], variable: "--font-newsreader" });
const instrument = Instrument_Sans({ subsets: ["latin"], variable: "--font-instrument" });

export const metadata: Metadata = {
  title: "Deepagents builder",
  description: "Describe an agent, edit its flow, and run it.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={`${newsreader.variable} ${instrument.variable}`} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_BOOT_SCRIPT }} />
      </head>
      <body>{children}</body>
    </html>
  );
}
