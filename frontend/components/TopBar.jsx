"use client";
import Link from "next/link";
import Spark from "./Spark";
import { useStore } from "@/lib/store";

export default function TopBar() {
  const { results } = useStore();
  return (
    <header className="topbar">
      <Link href="/" className="brand">
        <Spark size={26} />
        Walmart <span className="divider" /> <span className="gc">Gift Concierge</span>
      </Link>
      <nav className="right" aria-label="Gift concierge">
        {results && <Link href="/results">Gift ideas</Link>}
        <Link href="/people">Your People</Link>
        <a className="back" href="https://www.walmart.com/" target="_blank" rel="noopener noreferrer">Walmart.com ↗</a>
      </nav>
    </header>
  );
}
