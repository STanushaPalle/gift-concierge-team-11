"use client";
import { useEffect, useRef, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { useStore } from "@/lib/store";
import { api } from "@/lib/api";
import { titleCase } from "@/lib/constants";
import { ProductArt } from "./ProductCard";
import Spark from "./Spark";
import styles from "./Copilot.module.css";

const QUICK = ["🎂 Birthday under $50", "🎄 Christmas for mom", "🎮 Likes gaming", "✨ Surprise me"];
const OFFLINE = /^Offline demo mode\.\s*/i;

function budgetLabel({ budget_min: min, budget_max: max }) {
  if (min != null && max != null) return `$${min}–$${max}`;
  if (min != null) return `From $${min}`;
  return max != null ? `Up to $${max}` : "";
}

function preferences(r) {
  return [r.relationship, r.age_range, r.occasion, ...(r.interests || []).map(titleCase),
    budgetLabel(r), r.desired_arrival_date && "By " + r.desired_arrival_date,
    r.delivery_zip_code && "ZIP " + r.delivery_zip_code,
    ...[...(r.exclude_keywords || []), ...(r.exclude_categories || [])].map(x => "Skip " + x)
  ].filter(Boolean);
}

function Preferences({ request, busy, edit, remove }) {
  const [expanded, setExpanded] = useState(false);
  const summary = preferences(request);
  return (
    <section className={styles.preferences} aria-label="Gift preferences">
      <div className={styles.row}>
        <button aria-expanded={expanded} onClick={() => setExpanded(!expanded)}>
          Gift preferences {expanded ? "▴" : "▾"}
        </button>
        <button disabled={busy} className={styles.edit} onClick={edit}>Edit</button>
      </div>
      {!expanded && <p className={styles.summary}>{summary.join(" · ") || "Add details here or tell me in the chat."}</p>}
      {expanded && <div className={styles.details}>
        <div>For {[request.relationship, request.age_range].filter(Boolean).join(" · ") || "anyone"} · {request.occasion || "Any occasion"}</div>
        <div>{budgetLabel(request) || "Any budget"} · {request.desired_arrival_date ? "By " + request.desired_arrival_date : "Any date"}{request.delivery_zip_code && " · ZIP " + request.delivery_zip_code}</div>
        <div className={styles.tags}>
          {request.interests?.length ? request.interests.map(tag =>
            <button key={tag} disabled={busy} aria-label={"Remove " + tag} onClick={() => remove(tag)}>{titleCase(tag)} ×</button>
          ) : "All interests"}
        </div>
        {[...request.exclude_keywords, ...request.exclude_categories].length > 0 &&
          <div>Skip {[...request.exclude_keywords, ...request.exclude_categories].join(", ")}</div>}
      </div>}
    </section>
  );
}

function Picks({ items, view }) {
  return (
    <section className={styles.picks} aria-label="Top gift ideas">
      <strong>Your top picks</strong>
      {items.slice(0, 3).map(item => (
        <div className={styles.product} key={JSON.stringify([item.product_id, item.product_category])}>
          <span aria-hidden="true"><ProductArt item={item} size={34} /></span>
          <span title={item.product_name}>{item.product_name}</span>
          <strong>{item.price == null ? "See price" : "$" + Number(item.price).toFixed(2)}
            {item.budget_excess > 0 && <small>Over budget</small>}
          </strong>
        </div>
      ))}
      <button className={styles.action} onClick={view}>View all gift ideas ({items.length}) →</button>
    </section>
  );
}

export default function Copilot() {
  const { request, setRequest, results, resultsStale, lastError, applyRecommendationResponse, submitRecommendations } = useStore();
  const router = useRouter();
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const [showTip, setShowTip] = useState(true);
  const [busy, setBusy] = useState(false);
  const [offline, setOffline] = useState(null);
  const [messages, setMessages] = useState([
    { role: "assistant", content: "Who are you shopping for? Tell me what they like and how much you’d like to spend." },
  ]);
  const [input, setInput] = useState("");
  const [note, setNote] = useState("");
  const dialog = useRef(null);
  const chat = useRef(null);
  const latestRequest = useRef(request);
  latestRequest.current = request;
  const hasSearch = Array.isArray(results);
  const showPicks = !busy && !resultsStale && !lastError && results?.length > 0;

  useEffect(() => { const t = setTimeout(() => setShowTip(false), 9000); return () => clearTimeout(t); }, []);
  useEffect(() => {
    api.config().then(({ data }) => {
      if (data?.chat_mode) setOffline(previous => previous ?? (data.chat_mode === "demo"));
    });
  }, []);
  useEffect(() => {
    if (!open) return;
    const panel = dialog.current;
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    panel.showModal();
    return () => { panel.close(); document.body.style.overflow = previous; };
  }, [open]);
  useEffect(() => {
    if (open) chat.current.scrollTop = chat.current.scrollHeight;
  }, [open, messages, busy, note, results]);

  function navigate(path) {
    setOpen(false);
    if (pathname === path) window.scrollTo(0, 0);
    else router.push(path, { scroll: true });
  }

  function reply(content) {
    setMessages(m => [...m, { role: "assistant", content }]);
  }

  async function refresh(next) {
    const res = await submitRecommendations(next);
    if (res.superseded) return;
    if (!res.ok) {
      setNote(res.detail || "I couldn’t refresh your gifts. Please try again.");
      return;
    }
    const count = res.data.results.length;
    const alternatives = next.interests?.length && !res.data.results.some(item => item.matched_interests?.length);
    reply(count ? `I refreshed your picks and found ${count} gift ${count === 1 ? "idea" : "ideas"}.` +
      (alternatives ? " None match those interest tags, so these are alternatives." : "") +
      (res.data.budget_expanded ? " I included some options above your budget." : "")
      : "No matches this time. Try widening your budget or adjusting your preferences.");
    if (pathname !== "/results") router.push("/results");
  }

  async function remove(tag) {
    const next = { ...request, interests: request.interests.filter(t => t !== tag) };
    setRequest(next);
    setNote("");
    reply("Removed " + titleCase(tag) + " from your interests.");
    if (!hasSearch) return;
    setBusy(true);
    try { await refresh(next); } finally { setBusy(false); }
  }

  async function send(text) {
    const content = text.trim();
    if (!content || busy) return;
    setInput("");
    setNote("");
    const history = [...messages, { role: "user", content }];
    setMessages(history);
    setBusy(true);
    try {
      const res = await api.chat({ messages: history.slice(-20), request, user_id: request.user_id || "demo" });
      if (!res.ok || !res.data) {
        setNote("I couldn’t update your preferences. Try again or use Edit to search with the form.");
        return;
      }
      const { assistant_message = "", request: returned, results: found } = res.data;
      setOffline(OFFLINE.test(assistant_message));
      // The shopper may have closed the drawer and edited the form while waiting.
      if (JSON.stringify(latestRequest.current) !== JSON.stringify(request)) {
        setNote("Your form changed while I was working. I kept your newer edits. Please try again.");
        return;
      }
      const answer = assistant_message.replace(OFFLINE, "");
      const next = { ...request, ...returned };
      setRequest(next);
      if (Array.isArray(found?.results)) {
        applyRecommendationResponse(found, next);
        reply(answer);
        if (pathname !== "/results") router.push("/results");
        return;
      }
      const changed = JSON.stringify(preferences(next)) !== JSON.stringify(preferences(request));
      const needsDelivery = next.desired_arrival_date && (!next.delivery_zip_code ||
        next.desired_arrival_date < new Intl.DateTimeFormat("sv-SE", { timeZone: "America/Los_Angeles" }).format(new Date()));
      if (hasSearch && changed && !needsDelivery) {
        reply(answer.replace(/\s*Say [“'"]show gift ideas[”'"].*$/i, ""));
        await refresh(next);
      } else reply(answer);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <div className="fab">
        {showTip && !open && <div className="tip"><button className="x" aria-label="Dismiss tip" onClick={() => setShowTip(false)}>×</button>Not sure where to start?<br />I can help!</div>}
        <button className="pill" aria-haspopup="dialog" onClick={() => { setOpen(true); setShowTip(false); }}>
          <Spark size={20} /> Ask AI Gift Concierge
        </button>
      </div>
      <dialog ref={dialog} className={"drawer open " + styles.panel} aria-labelledby="concierge-title"
        onCancel={() => setOpen(false)}
        onClick={e => { if (e.target === dialog.current && e.clientX < dialog.current.getBoundingClientRect().left) setOpen(false); }}>
        <div className="d-head">
          <Spark size={22} />
          <div><h3 id="concierge-title">AI Gift Concierge</h3>
            <div className="sub">{offline ? "Demo mode · Guided chat with catalog data" : "Chat and form share your preferences"}</div>
          </div>
          <button className="x" aria-label="Close gift concierge" onClick={() => setOpen(false)}>×</button>
        </div>
        <Preferences request={request} busy={busy} edit={() => navigate("/refine")} remove={remove} />
        <div className={"chat " + styles.thread} ref={chat} role="log" aria-label="Gift conversation">
          {messages.map((m, i) => <div key={i} className={"msg " + (m.role === "user" ? "user" : "bot")}>{m.content}</div>)}
          {note && <div className="msg sys">{note}</div>}
          {busy && <div className="msg bot">Checking your preferences…</div>}
          {showPicks && <Picks items={results} view={() => navigate("/results")} />}
          {!busy && resultsStale && <div className="msg sys">Your preferences changed. Refresh to see matching gifts.</div>}
          {!busy && !showPicks && <button className={styles.action} onClick={() => send("show gift ideas")}>Show gift ideas →</button>}
          <div className={"quick " + styles.suggestions}>
            {QUICK.map(q => <button key={q} disabled={busy} onClick={() => send(q.slice(q.indexOf(" ") + 1))}>{q}</button>)}
          </div>
        </div>
        <form className={"chat-input " + styles.input} onSubmit={e => { e.preventDefault(); send(input); }}>
          <input aria-label="Message the gift concierge" maxLength={4000} placeholder="Tell me more about them…" value={input}
            onChange={e => setInput(e.target.value)} />
          <button aria-label="Send message" disabled={busy || !input.trim()}>➤</button>
        </form>
      </dialog>
    </>
  );
}
