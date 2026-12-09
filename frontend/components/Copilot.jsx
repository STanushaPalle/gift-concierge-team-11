"use client";
import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { useStore } from "@/lib/store";
import { api } from "@/lib/api";
import Spark from "./Spark";

const QUICK = ["🎂 Birthday under $50", "🎄 Christmas for mom", "🎮 Likes gaming", "🤷 Surprise me"];

export default function Copilot() {
  const { request, setRequest, applyRecommendationResponse } = useStore();
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [showTip, setShowTip] = useState(true);
  const [busy, setBusy] = useState(false);
  const [messages, setMessages] = useState([
    { role: "assistant", content: "Hi! I'm your Walmart Gift Concierge 🎁 Tell me who you're shopping for, an interest, or a budget — or say \"surprise me\"." },
  ]);
  const [input, setInput] = useState("");
  const [note, setNote] = useState(null);
  const chatRef = useRef(null);

  useEffect(() => { const t = setTimeout(() => setShowTip(false), 9000); return () => clearTimeout(t); }, []);
  useEffect(() => { if (chatRef.current) chatRef.current.scrollTop = chatRef.current.scrollHeight; }, [messages, note]);

  const send = async (text) => {
    const content = (text ?? input).trim();
    if (!content || busy) return;
    setInput("");
    setNote(null);
    const history = [...messages, { role: "user", content }];
    setMessages(history);
    setBusy(true);
    const res = await api.chat({
      messages: history.map((m) => ({ role: m.role, content: m.content })),
      request,
      user_id: request.user_id || "demo",
    });
    setBusy(false);
    if (res.ok && res.data) {
      if (res.data.request) setRequest((r) => ({ ...r, ...res.data.request }));
      setMessages((m) => [...m, { role: "assistant", content: res.data.assistant_message || "Updated your preferences." }]);
      if (res.data.results && Array.isArray(res.data.results.results)) {
        applyRecommendationResponse(res.data.results);
        router.push("/results");
      }
    } else {
      setNote(
        res.status === 503
          ? "The AI copilot isn't connected yet (backend returns 503). Your form still works — set preferences and press “Show gift ideas”."
          : res.detail || "Couldn't reach the copilot."
      );
    }
  };

  const live = JSON.stringify(
    {
      occasion: request.occasion, interests: request.interests,
      budget_min: request.budget_min, budget_max: request.budget_max,
      delivery_zip_code: request.delivery_zip_code, desired_arrival_date: request.desired_arrival_date,
      exclude_keywords: request.exclude_keywords, exclude_categories: request.exclude_categories,
      relationship: request.relationship, age_range: request.age_range,
    },
    null,
    1
  );

  return (
    <>
      <div className="fab">
        {showTip && !open ? (
          <div className="tip"><span className="x" onClick={() => setShowTip(false)}>×</span>Not sure where to start?<br />I can help!</div>
        ) : null}
        <button className="pill" onClick={() => { setOpen(true); setShowTip(false); }}>
          <Spark size={20} /> Ask AI Gift Concierge
        </button>
      </div>

      {open ? <div className="drawer-bg" onClick={() => setOpen(false)} /> : null}
      <div className={"drawer" + (open ? " open" : "")}>
        <div className="d-head">
          <Spark size={22} />
          <div><h3>AI Gift Concierge</h3><div className="sub">Synced with your preferences</div></div>
          <button className="x" onClick={() => setOpen(false)}>×</button>
        </div>
        <div className="chat" ref={chatRef}>
          {messages.map((m, i) => (
            <div key={i} className={"msg " + (m.role === "user" ? "user" : "bot")}>{m.content}</div>
          ))}
          {note ? <div className="msg sys">{note}</div> : null}
          {busy ? <div className="msg bot"><span className="spin" style={{ borderTopColor: "#0071dc", borderColor: "#cfe0f5", borderTopWidth: 2 }} /></div> : null}
        </div>
        <div className="quick">
          {QUICK.map((q) => <button key={q} onClick={() => send(q.replace(/^\S+\s/, ""))}>{q}</button>)}
        </div>
        <div className="json-peek">
          <span className="lbl">// request synced with the form</span>{"\n"}{live}
        </div>
        <div className="chat-input">
          <input type="text" placeholder="Birthday gift for my dad under $50…" value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter") send(); }} />
          <button onClick={() => send()}>➤</button>
        </div>
      </div>
    </>
  );
}
