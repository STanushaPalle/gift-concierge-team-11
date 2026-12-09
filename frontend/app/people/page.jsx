"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useStore } from "@/lib/store";
import { api } from "@/lib/api";
import { titleCase } from "@/lib/constants";

const COLORS = ["#2e6fd6", "#d6792e", "#6a4fc0", "#1e9e6a", "#c0396b", "#0071dc"];
const colorFor = (i) => COLORS[i % COLORS.length];
const initial = (n) => (n || "?").trim().slice(0, 1).toUpperCase();

const EMPTY_FORM = { display_name: "", relationship: "", age_range: "", interests: "", exclude_categories: [], previous_gifts: [] };

export default function PeoplePage() {
  const router = useRouter();
  const { request, patch, categories, toast } = useStore();
  const userId = request.user_id || "demo";

  const [consent, setConsent] = useState(null);
  const [recipients, setRecipients] = useState([]);
  const [currentId, setCurrentId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [modal, setModal] = useState(null); // null | {editingId, ...form}
  const [exclChoice, setExclChoice] = useState({}); // cosmetic per-gift exclusion scope

  const reload = async () => {
    const c = await api.getConsent(userId);
    if (c.ok) setConsent(c.data);
    const r = await api.listRecipients(userId);
    if (r.ok && r.data) {
      setRecipients(r.data.recipients || []);
      setCurrentId((id) => id || (r.data.recipients && r.data.recipients[0] && r.data.recipients[0].recipient_id) || null);
    }
    setLoading(false);
  };
  useEffect(() => { reload(); /* eslint-disable-next-line */ }, [userId]);

  const saving = consent && consent.save_preferences;
  const current = recipients.find((r) => r.recipient_id === currentId) || null;

  const enableSaving = async () => {
    const res = await api.putConsent(userId, { save_preferences: true, share_location: !!(consent && consent.share_location) });
    if (res.ok) { setConsent(res.data); toast("Saving turned on"); }
    else toast(res.detail || "Couldn't update consent");
  };

  const openModal = (r) => {
    if (r) setModal({
      editingId: r.recipient_id, display_name: r.display_name, relationship: r.relationship || "",
      age_range: r.age_range || "", interests: (r.interests || []).join(", "),
      exclude_categories: r.exclude_categories || [], previous_gifts: r.previous_gifts || [],
    });
    else setModal({ editingId: null, ...EMPTY_FORM });
  };

  const saveModal = async () => {
    const body = {
      display_name: modal.display_name.trim(),
      relationship: modal.relationship || null,
      age_range: modal.age_range || null,
      interests: modal.interests.split(",").map((s) => s.trim()).filter(Boolean),
      exclude_categories: modal.exclude_categories,
      previous_gifts: modal.previous_gifts.map((g) => ({ product_name: g.product_name, occasion: g.occasion || null, given_year: g.given_year || null })),
    };
    if (!body.display_name) { toast("Enter a name"); return; }
    const res = modal.editingId
      ? await api.updateRecipient(modal.editingId, body)
      : await api.createRecipient(userId, body);
    if (res.ok && res.data) {
      const ignored = [...(res.data.ignored_interests || []), ...(res.data.ignored_categories || [])];
      if (ignored.length) toast("Not in catalog, skipped: " + ignored.join(", "));
      else toast("Saved");
      setCurrentId(res.data.recipient.recipient_id);
      setModal(null);
      reload();
    } else if (res.status === 409) {
      toast("Turn on saving first.");
    } else {
      toast(res.detail || "Couldn't save");
    }
  };

  const removeRecipient = async (id) => {
    if (!confirm("Delete this profile?")) return;
    const res = await api.deleteRecipient(id);
    if (res.ok || res.status === 204) { setCurrentId(null); toast("Profile deleted"); reload(); }
    else toast(res.detail || "Couldn't delete");
  };

  const shopFor = (r) => {
    patch({
      relationship: r.relationship || null,
      age_range: r.age_range || null,
      interests: r.interests || [],
      exclude_categories: r.exclude_categories || [],
      recipient_id: r.recipient_id,
      exclude_keywords: (r.previous_gifts || []).map((g) => g.product_name),
    });
    toast(`Loaded ${r.display_name}'s preferences`);
    router.push("/");
  };

  // ---- modal helpers ----
  const toggleModalCat = (c) =>
    setModal((m) => ({ ...m, exclude_categories: m.exclude_categories.includes(c) ? m.exclude_categories.filter((x) => x !== c) : [...m.exclude_categories, c] }));
  const addGift = () => setModal((m) => ({ ...m, previous_gifts: [...m.previous_gifts, { product_name: "", occasion: "", given_year: "" }] }));
  const setGift = (i, field, val) => setModal((m) => {
    const g = [...m.previous_gifts]; g[i] = { ...g[i], [field]: field === "given_year" ? (val ? Number(val) : "") : val }; return { ...m, previous_gifts: g };
  });
  const rmGift = (i) => setModal((m) => ({ ...m, previous_gifts: m.previous_gifts.filter((_, idx) => idx !== i) }));

  return (
    <div className="wrap">
      <div className="crumb"><a onClick={() => router.push("/")}>Gift Concierge</a> / Your People</div>
      <h1 style={{ fontSize: 34, marginBottom: 4 }}>Your people</h1>
      <p style={{ color: "var(--muted)", margin: "0 0 22px" }}>Manage the people you shop for and their gift history.</p>

      {!loading && !saving ? (
        <div className="consent-banner">
          <div style={{ flex: 1 }}>
            <b>Saving is off.</b> Turn it on to create and keep recipient profiles. Nothing is stored until you do.
          </div>
          <button className="btn sm" onClick={enableSaving}>Turn on saving</button>
        </div>
      ) : null}

      <div className="people-layout">
        <div className="person-list">
          {recipients.map((r, i) => (
            <div key={r.recipient_id} className={"person" + (r.recipient_id === currentId ? " on" : "")} onClick={() => setCurrentId(r.recipient_id)}>
              <div className="av" style={{ background: colorFor(i) }}>{initial(r.display_name)}</div>
              <b>{r.display_name}</b><span className="chev">›</span>
            </div>
          ))}
          <div className="person add" onClick={() => (saving ? openModal(null) : enableSaving())}>
            <div className="av">＋</div> Add recipient
          </div>
          {loading ? <p style={{ color: "var(--muted)", fontSize: 13 }}>Loading…</p> : null}
          {!loading && !recipients.length && saving ? <p style={{ color: "var(--muted)", fontSize: 13 }}>No profiles yet. Add one.</p> : null}
        </div>

        <div className="detail">
          {!current ? (
            <div className="empty" style={{ padding: "40px 10px" }}>
              <div style={{ fontSize: 44 }}>👥</div>
              <p>Select a person, or add one to get started.</p>
            </div>
          ) : (
            <>
              <div className="dhead">
                <div className="av" style={{ background: colorFor(recipients.indexOf(current)) }}>{initial(current.display_name)}</div>
                <div>
                  <h2>{current.display_name}</h2>
                  <div className="rel">Relationship: {current.relationship || "—"}{current.age_range ? ` · Age ${current.age_range}` : ""}</div>
                </div>
                <button className="btn ghost sm edit" onClick={() => openModal(current)}>✏️ Edit profile</button>
              </div>

              <div className="block">
                <div className="bt"><h3>Saved preferences</h3></div>
                <div className="chips">
                  {(current.interests || []).length ? current.interests.map((t) => (
                    <span key={t} className="chip on"><span className="ck">✓</span>{titleCase(t)}</span>
                  )) : <span style={{ color: "var(--muted)" }}>No interests saved</span>}
                </div>
              </div>

              <div className="block">
                <h3 style={{ marginBottom: 12 }}>Gift history</h3>
                {(current.previous_gifts || []).length ? current.previous_gifts.map((g, gi) => (
                  <div key={g.gift_id || gi}>
                    <div className="gift">
                      <div className="gpic">🎁</div>
                      <div className="ginfo"><b>{g.product_name}</b><span>{[g.occasion, g.given_year].filter(Boolean).join(" · ") || "—"}</span></div>
                    </div>
                    <div className="excl-panel">
                      <div className="lbl">Don&apos;t recommend this again:</div>
                      <div className="excl-opts">
                        {[["exact", "Exact item", "This specific item"], ["similar", "Similar items", "Other items like it"], ["category", "Entire category", "All of this category"]].map(([v, t, d]) => {
                          const on = (exclChoice[g.gift_id || gi] || "exact") === v;
                          return (
                            <div key={v} className={"excl-opt" + (on ? " on" : "")} onClick={() => setExclChoice((m) => ({ ...m, [g.gift_id || gi]: v }))}>
                              <div className="radio" /><div><b>{t}</b><span>{d}</span></div>
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  </div>
                )) : <span style={{ color: "var(--muted)" }}>No gift history recorded.</span>}
              </div>

              <div className="block" style={{ borderBottom: 0 }}>
                <h3 style={{ marginBottom: 12 }}>Categories to avoid</h3>
                <div className="chips">
                  {(current.exclude_categories || []).length ? current.exclude_categories.map((c) => (
                    <span key={c} className="chip on"><span className="ck">✓</span>{c}</span>
                  )) : <span style={{ color: "var(--muted)" }}>None</span>}
                </div>
              </div>

              <div className="dfoot">
                <button className="btn sm" onClick={() => shopFor(current)}>Shop for {current.display_name} →</button>
                <button className="btn danger" onClick={() => removeRecipient(current.recipient_id)}>Delete profile</button>
                <span className="consent">🔒 Only saved with your permission.</span>
              </div>
            </>
          )}
        </div>
      </div>

      {modal ? (
        <div className="modal-bg" onClick={(e) => { if (e.target.classList.contains("modal-bg")) setModal(null); }}>
          <div className="modal">
            <div className="mhead"><h2>{modal.editingId ? "Edit recipient" : "New recipient"}</h2><button className="x" onClick={() => setModal(null)}>×</button></div>
            <div className="mbody">
              <div><label>Name</label><div className="control"><input type="text" value={modal.display_name} onChange={(e) => setModal({ ...modal, display_name: e.target.value })} placeholder="e.g. Dad" /></div></div>
              <div className="row2">
                <div><label>Relationship</label><div className="control"><input type="text" value={modal.relationship} onChange={(e) => setModal({ ...modal, relationship: e.target.value })} placeholder="Father" /></div></div>
                <div><label>Age range</label><div className="control"><input type="text" value={modal.age_range} onChange={(e) => setModal({ ...modal, age_range: e.target.value })} placeholder="50-64" /></div></div>
              </div>
              <div><label>Interests <span style={{ fontWeight: 400, color: "var(--muted)" }}>(comma separated catalog tags)</span></label>
                <div className="control"><input type="text" value={modal.interests} onChange={(e) => setModal({ ...modal, interests: e.target.value })} placeholder="cooking, technology" /></div>
              </div>
              <div>
                <label>Categories to avoid</label>
                <div className="chips">
                  {categories.map((c) => (
                    <div key={c} className={"chip" + (modal.exclude_categories.includes(c) ? " on" : "")} onClick={() => toggleModalCat(c)} style={{ fontSize: 13 }}>
                      <span className="ck">✓</span>{c}
                    </div>
                  ))}
                </div>
              </div>
              <div>
                <label>Previous gifts</label>
                {modal.previous_gifts.map((g, i) => (
                  <div key={i} className="row2" style={{ gridTemplateColumns: "2fr 1fr auto", marginBottom: 8, alignItems: "center" }}>
                    <input type="text" placeholder="Gift name" value={g.product_name} onChange={(e) => setGift(i, "product_name", e.target.value)} />
                    <input type="text" placeholder="Year" value={g.given_year} onChange={(e) => setGift(i, "given_year", e.target.value)} />
                    <button className="btn danger sm" onClick={() => rmGift(i)}>×</button>
                  </div>
                ))}
                <button className="btn ghost sm" onClick={addGift}>＋ Add previous gift</button>
              </div>
            </div>
            <div className="mfoot">
              {modal.editingId ? <button className="btn danger sm" style={{ marginRight: "auto" }} onClick={() => { removeRecipient(modal.editingId); setModal(null); }}>Delete</button> : null}
              <button className="btn ghost sm" onClick={() => setModal(null)}>Cancel</button>
              <button className="btn sm" onClick={saveModal}>Save</button>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
