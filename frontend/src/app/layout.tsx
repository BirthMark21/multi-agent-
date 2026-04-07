import type { Metadata } from "next";
import "./globals.css";
import ProtectedRoute from "@/components/ProtectedRoute";
import Sidebar from "@/components/Sidebar";

export const metadata: Metadata = {
  title: "AI Content Platform",
  description: "AI-powered research and content creation platform",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="bg-gray-900 text-gray-100 antialiased">
        <ProtectedRoute>
          <div className="flex h-screen">
            <Sidebar />
            <main className="flex-1 overflow-y-auto">{children}</main>
          </div>
        </ProtectedRoute>
      </body>
    </html>
  );
}
