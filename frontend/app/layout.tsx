import type { Metadata } from "next";
import "./style.css";

export const metadata: Metadata = {
  title: "MediBot",
  description: "RBAC-aware Advanced RAG assistant"
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
