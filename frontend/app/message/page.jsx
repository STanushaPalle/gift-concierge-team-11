"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { useStore } from "@/lib/store";
import { api } from "@/lib/api";

const TONES = ["Warm", "Funny", "Short & sweet", "Heartfelt", "Formal"];

export default function MessagePage() {
  const router = useRouter();
  const { selected, request } = useStore();
  const [recipientName, setRecipientName] = useState("");
  const [tone, setTone] = useState("Warm");
  const [message, setMessage] = useState("");
  const [note, setNote] = useState(null);
  const [busy, setBusy] = useState(false);

  if (!selected) {
    return (
      <div className="wrap">
        <div className="empty">
          <div style={{ fontSize: 48 }}>✉️</div>
          <h2 style={{ margin: "10px 0" }}>No product selected</h2>
          <button className="btn" onClick={() => router.push("/results")}>Back to results</button>
        </div>
      </div>
    );
  }

  const generate = async () => {
    setBusy(true); setNote(null); setMessage("");
    const res = await api.giftMessage({
      recipient_name: recipientName || null,
      relationship: request.relationship || null,
      occasion: request.occasion || null,
      product_id: selected.product_id,
      product_category: selected.product_category,
      tone,
    });
    setBusy(false);
    if (res.ok && res.data) setMessage(res.data.message || "");
    else setNote(res.status === 503
      ? "The gift-message writer isn't connected yet (backend returns 503). This page is ready — it will work once the agents are implemented."
      : res.detail || "Couldn't generate a message.");
  };

  return (
    <div className="wrap">
      <div className="crumb"><a onClick={() => router.push("/results")}>Recommendations</a> / Gift message</div>
      <div className="card" style={{ maxWidth: 640, margin: "16px auto" }}>
        <div className="card-pad">
          <div className="card-title"><div className="ic">✉️</div><h2>Write a gift message</h2></div>
          <p className="results-sub" style={{ marginTop: -8 }}>For <b>{selected.product_name}</b></p>

          <div className="field" style={{ marginBottom: 16 }}>
            <label>Recipient name</label>
            <div className="control"><input type="text" placeholder="e.g. Dad" value={recipientName} onChange={(e) => setRecipientName(e.target.value)} /></div>
          </div>
          <div className="field" style={{ marginBottom: 16 }}>
            <label>Tone</label>
            <div className="chips">
              {TONES.map((t) => (
                <div key={t} className={"chip" + (tone === t ? " on" : "")} onClick={() => setTone(t)}>
                  <span className="ck">✓</span>{t}
                </div>
              ))}
            </div>
          </div>

          <button className="btn" onClick={generate} disabled={busy}>
            {busy ? <span className="spin" /> : null} Generate message
          </button>

          {note ? <div className="notice err" style={{ marginTop: 18 }}>{note}</div> : null}
          {message ? (
            <div className="notice" style={{ marginTop: 18, background: "#f1faf1", borderColor: "#cdeccd", color: "#1a4d12", whiteSpace: "pre-wrap" }}>
              {message}
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}
