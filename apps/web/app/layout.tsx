import "./globals.css";
import type { Metadata } from "next";
export const metadata: Metadata = {
  title: "HumanForge — Human Reconstruction Workspace",
  description: "Evidence-aware human reconstruction and anthropometric geometry workspace."
};
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
