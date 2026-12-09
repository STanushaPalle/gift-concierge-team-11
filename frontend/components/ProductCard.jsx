"use client";
import { useRouter } from "next/navigation";
import { useStore } from "@/lib/store";
import { emojiFor } from "@/lib/constants";

function Stars({ rating }) {
  const r = Math.round(rating || 0);
  return (
    <div className="stars">
      {"★".repeat(r)}{"☆".repeat(5 - r)}
      <span>{rating ?? "—"}</span>
    </div>
  );
}

// Build the "why" sentence from the structured fields the backend returns.
// Falls back gracefully when a field is missing (e.g. trend growth not yet exposed).
function composeReason(item) {
  const parts = [];
  const interests = item.matched_interests || [];
  if (interests.length) {
    parts.push(`Matches their love of ${interests.join(" and ")}`);
  } else if ((item.matched_occasion_keywords || []).length) {
    parts.push("A strong fit for the occasion");
  }
  if (item.customer_rating != null && item.review_count) {
    parts.push(`rated ${item.customer_rating} stars by ${Number(item.review_count).toLocaleString()} shoppers`);
  } else if (item.customer_rating != null) {
    parts.push(`rated ${item.customer_rating} stars`);
  }
  let sentence = parts.join(", ");
  // Trend growth % is only shown when the backend provides it (trend_growth_pct).
  const growth = item.trend_growth_pct;
  if (growth != null && growth > 0) {
    sentence += (sentence ? ", and " : "") + `search interest is up ${Math.round(growth)}% this month`;
  }
  if (!sentence) sentence = item.reason || "Popular, well-rated gift idea";
  return sentence.replace(/\.*$/, ".");
}

export default function ProductCard({ item, index }) {
  const router = useRouter();
  const { setSelected } = useStore();
  const s = item.scores || {};
  const fmt = (v) => (v === null || v === undefined ? "–" : Number(v).toFixed(2));

  const pick = (dest) => { setSelected(item); router.push(dest); };

  return (
    <div className="product">
      <div className="pic">
        {emojiFor(item.product_category, item.matched_interests)}
        <span className={"rank" + (index < 5 ? " best" : "")}>
          {index === 0 ? "★ Best match" : "#" + (index + 1)}
        </span>
      </div>
      <div className="body">
        <div className="price">
          {item.price != null ? "$" + Number(item.price).toFixed(2) : "See price"}
          {item.budget_excess != null ? <span className="excess">+${Number(item.budget_excess).toFixed(2)} over</span> : null}
        </div>
        <div className="nm">{item.product_name}</div>
        <Stars rating={item.customer_rating} />
        <div className="why"><b>Why:</b> {composeReason(item)}</div>
        <div className="deliv">
          🚚 {item.estimated_delivery_days != null ? `Arrives in ~${item.estimated_delivery_days} day${item.estimated_delivery_days > 1 ? "s" : ""}` : "Delivery estimate at checkout"}
        </div>
        <div className="score-cap">
          <span>S {fmt(s.final)}</span>
          <span>P {fmt(s.preference)} · T {fmt(s.trend)} · Q {fmt(s.quality)}</span>
        </div>
      </div>
      <button className="cta" onClick={() => item.url && window.open(item.url, "_blank")}>View on Walmart</button>
      <div style={{ display: "flex", gap: 8, margin: "0 15px 15px" }}>
        <button className="cta ghost" style={{ margin: 0, flex: 1, fontSize: 13, padding: 9 }} onClick={() => pick("/delivery")}>🚚 Delivery</button>
        <button className="cta ghost" style={{ margin: 0, flex: 1, fontSize: 13, padding: 9 }} onClick={() => pick("/message")}>✉️ Message</button>
      </div>
    </div>
  );
}
