"use client";

import { usePathname } from "next/navigation";
import Nav from "@/components/Nav";

export default function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const showNav = pathname !== "/login";

  return (
    <>
      {showNav && <Nav />}
      {children}
    </>
  );
}
