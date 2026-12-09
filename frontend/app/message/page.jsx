"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { useStore } from "@/lib/store";
import { api } from "@/lib/api";
import styles from "@/components/Recommendations.module.css";

const TONES = ["Warm", "Funny", "Short & sweet", "Heartfelt", "Formal"];

export default function MessagePage() {
  const router = useRouter();
  const { selected, request, toast } = useStore();
  const [recipientName, setRecipientName] = useState("");
  const [tone, setTone] = useState("Warm");
  const [message, setMessage] = useState(null);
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
    setBusy(true); setNote(null);
    const res = await api.giftMessage({
      recipient_name: recipientName || null,
      relationship: request.relationship || null,
      occasion: request.occasion || null,
      product_id: selected.product_id,
      product_category: selected.product_category,
      tone,
    });
    setBusy(false);
    if (res.ok && res.data?.message) setMessage(res.data.message);
    else setNote(res.detail || "We couldn’t draft a note. Please try again.");
  };

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(message);
      toast("Gift note copied");
    } catch {
      document.getElementById("gift-note")?.select();
      toast("Use your device’s Copy command to copy the selected note.");
    }
  };

  return (
    <div className="wrap">
      <div className="crumb"><a onClick={() => router.push("/results")}>Recommendations</a> / Gift message</div>
      <div className="card" style={{ maxWidth: 640, margin: "16px auto" }}>
        <div className="card-pad">
          <div className="card-title"><div className="ic">✉️</div><h2>Write a gift message</h2></div>
          <p className="results-sub" style={{ marginTop: -8 }}>For <b>{selected.product_name}</b></p>

          <div className="field" style={{ marginBottom: 16 }}>
            <label htmlFor="recipient-name">Recipient name (optional)</label>
            <div className="control"><input id="recipient-name" type="text" disabled={busy} placeholder="e.g. Dad" value={recipientName} onChange={(e) => setRecipientName(e.target.value)} /></div>
          </div>
          <div className="field" style={{ marginBottom: 16 }}>
            <label>Tone</label>
            <div className="chips">
              {TONES.map((t) => (
                <button key={t} disabled={busy} aria-pressed={tone === t} className={"chip" + (tone === t ? " on" : "")} onClick={() => setTone(t)}>
                  <span className="ck" aria-hidden="true">✓</span>{t}
                </button>
              ))}
            </div>
          </div>

          <button className="btn" onClick={generate} disabled={busy}>
            {busy ? <span className="spin" /> : null} {message == null ? "Draft gift note" : "Replace draft"}
          </button>

          {note ? <div className="notice err" style={{ marginTop: 18 }}>{note}</div> : null}
          {message != null ? (
            <div className={styles.note}>
              <label htmlFor="gift-note">Make it your own</label>
              <textarea id="gift-note" rows={5} disabled={busy} value={message} onChange={(e) => setMessage(e.target.value)} />
              <button className="btn ghost sm" disabled={busy || !message.trim()} onClick={copy}>Copy gift note</button>
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}
