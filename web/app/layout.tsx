import type { Metadata } from "next";
import { Familjen_Grotesk, Sometype_Mono } from "next/font/google";
import "./globals.css";

const sans = Familjen_Grotesk({ variable: "--font-sans", subsets: ["latin"] });
const mono = Sometype_Mono({ variable: "--font-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Code Intelligence",
  description: "Ask a GitHub repo how its code works, find bugs and review pull requests.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${sans.variable} ${mono.variable}`}>
      <body>{children}</body>
    </html>
  );
}
