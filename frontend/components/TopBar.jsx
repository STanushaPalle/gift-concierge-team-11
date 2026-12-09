"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import Spark from "./Spark";
import { useStore } from "@/lib/store";

export default function TopBar() {
  const router = useRouter();
  const { toast } = useStore();
  return (
    <div className="topbar">
      <Link href="/" className="brand">
        <Spark size={26} />
        Walmart <span className="divider" /> <span className="gc">Gift Concierge</span>
      </Link>
      <div className="search">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <circle cx="11" cy="11" r="7" /><path d="M21 21l-4-4" />
        </svg>
        <input type="text" placeholder="Search Walmart" />
      </div>
      <div className="right">
        <button onClick={() => router.push("/people")}>👥 Your People</button>
        <button className="cart">🛒<span className="dot">0</span></button>
        <button aria-label="account">👤</button>
        <a className="back" onClick={() => toast("← Back to Walmart.com (demo)")}>
          <span>Back to Walmart</span>
        </a>
      </div>
    </div>
  );
}
