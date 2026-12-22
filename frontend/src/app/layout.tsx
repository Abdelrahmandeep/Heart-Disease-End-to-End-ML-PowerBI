import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
});

export const metadata: Metadata = {
  title: "Heart Disease Risk Prediction — AI-Powered Medical System",
  description:
    "An intelligent medical system powered by AI for early detection and risk assessment of heart disease. DEPI 2026 Graduation Project.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
