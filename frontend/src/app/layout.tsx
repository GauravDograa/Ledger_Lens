import type { Metadata } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import { ToastProvider } from "@/components/ui/ToastProvider";
import { Spinner } from "@/components/ui/Spinner";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap"
});

const jetbrains = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-jetbrains-mono",
  display: "swap"
});

export const metadata: Metadata = {
  title: "LedgerLens AI",
  description: "Autonomous enterprise document processing platform"
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html className={`${inter.variable} ${jetbrains.variable}`} lang="en">
      <body>
        <ToastProvider>
          <Spinner>{children}</Spinner>
        </ToastProvider>
      </body>
    </html>
  );
}
