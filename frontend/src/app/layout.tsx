import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "NyayaAI — Indian Law Research Prototype",
  description:
    "An educational Indian-law research prototype with structured analysis and a selective local source corpus.",
  keywords: [
    "NyayaAI",
    "Indian Law AI",
    "Constitution of India",
    "Staged Pipeline",
    "IRAC Analysis",
    "Legal Tech India",
    "Legal Research Prototype",
  ],
  authors: [{ name: "NyayaAI Research Team" }],
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" data-theme="light">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
      </head>
      <body>
        <div className="ambient-glow" />
        {children}
      </body>
    </html>
  );
}
