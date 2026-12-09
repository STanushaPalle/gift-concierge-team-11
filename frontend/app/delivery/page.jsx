"use client";
import { useRouter } from "next/navigation";
import { useStore } from "@/lib/store";
import { emojiFor } from "@/lib/constants";

export default function DeliveryPage() {
  const router = useRouter();
  const { selected, request } = useStore();

  if (!selected) {
    return (
      <div className="wrap">
        <div className="empty">
          <div style={{ fontSize: 48 }}>🚚</div>
          <h2 style={{ margin: "10px 0" }}>No product selected</h2>
          <button className="btn" onClick={() => router.push("/results")}>Back to results</button>
        </div>
      </div>
    );
  }

  const days = selected.estimated_delivery_days;
  let arrival = null;
  if (days != null) {
    const d = new Date();
    d.setDate(d.getDate() + days);
    arrival = d.toLocaleDateString(undefined, { weekday: "long", month: "short", day: "numeric" });
  }

  return (
    <div className="wrap">
      <div className="crumb"><a onClick={() => router.push("/results")}>Recommendations</a> / Delivery</div>
      <div className="card" style={{ maxWidth: 640, margin: "16px auto" }}>
        <div className="card-pad">
          <div className="gift">
            <div className="gpic">{emojiFor(selected.product_category, selected.matched_interests)}</div>
            <div className="ginfo">
              <b>{selected.product_name}</b>
              <span>{selected.product_category} · {selected.price != null ? "$" + Number(selected.price).toFixed(2) : "See price"}</span>
            </div>
          </div>
          <div style={{ marginTop: 18, display: "flex", flexDirection: "column", gap: 12 }}>
            <div className="notice" style={{ margin: 0 }}>
              <b>Availability:</b> {selected.availability}
            </div>
            <div className="notice" style={{ margin: 0, background: "#f1faf1", borderColor: "#cdeccd", color: "#256b1a" }}>
              🚚 {days != null ? `Estimated delivery in ~${days} day${days > 1 ? "s" : ""}` : "Delivery estimate shown at checkout"}
              {arrival ? ` — arriving around ${arrival}` : ""}
              {request.delivery_zip_code ? ` to ZIP ${request.delivery_zip_code}` : " (simulated data is for ZIP 94704)"}
            </div>
            {request.desired_arrival_date ? (
              <div className="notice" style={{ margin: 0 }}>
                Requested by <b>{request.desired_arrival_date}</b>.
              </div>
            ) : null}
          </div>
          <div style={{ display: "flex", gap: 10, marginTop: 20 }}>
            <button className="btn" onClick={() => selected.url && window.open(selected.url, "_blank")}>View on Walmart</button>
            <button className="btn ghost" onClick={() => router.push("/message")}>Write a gift message</button>
          </div>
        </div>
      </div>
    </div>
  );
}
