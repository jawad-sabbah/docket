import type { Metadata } from "next";
import {
  Outfit,
  Instrument_Serif,
  Geist_Mono,
} from "next/font/google";

import "./globals.css";

import { AuthProvider } from "@/features/authentication/providers/AuthProvider";
import { OrganizationProvider } from "@/features/organizations/contexts/OrganizationProvider";

// Main application font
const outfit = Outfit({
  variable: "--font-ui",
  subsets: ["latin"],
  display: "swap",
});

// Accent font for landing and login pages
const instrumentSerif = Instrument_Serif({
  variable: "--font-accent",
  subsets: ["latin"],
  weight: "400",
  style: "italic",
  display: "swap",
});

// Monospace font
const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
  display: "swap",
});

export const metadata: Metadata = {
  title: "Docket",
  description: "Docket - Document Intelligence Platform",
};

export default function RootLayout({
  children,
}: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${outfit.variable} ${instrumentSerif.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col">
        <AuthProvider>
          <OrganizationProvider>
            {children}
          </OrganizationProvider>
        </AuthProvider>
      </body>
    </html>
  );
}