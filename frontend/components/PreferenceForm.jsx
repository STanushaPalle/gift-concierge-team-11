"use client";
import { useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { useStore } from "@/lib/store";
import {
  OCCASIONS, RELATIONSHIPS, AGE_RANGES, FEATURED_TAG_LABELS, titleCase,
} from "@/lib/constants";

export default function PreferenceForm({ mode = "home" }) {
  const router = useRouter();
  const { request, patch, categories, interestTags, submitRecommendations, toast } = useStore();
  const [submitting, setSubmitting] = useState(false);
  const [otherQ, setOtherQ] = useState("");
  const [kwInput, setKwInput] = useState("");

  // ----- interests -----
  const featured = useMemo(
    () => Object.keys(FEATURED_TAG_LABELS).filter((t) => interestTags.includes(t)),
    [interestTags]
  );
  const extraSelected = (request.interests || []).filter((t) => !featured.includes(t));
  const toggleInterest = (tag) => {
    const has = (request.interests || []).includes(tag);
    patch({ interests: has ? request.interests.filter((t) => t !== tag) : [...request.interests, tag] });
  };
  const otherHits = otherQ.trim()
    ? interestTags.filter((t) => t.includes(otherQ.trim().toLowerCase()) && !(request.interests || []).includes(t)).slice(0, 8)
    : [];

  // ----- budget slider -----
  const lo = request.budget_min ?? 0;
  const hi = request.budget_max ?? 200;
  const setBudget = (nlo, nhi) => {
    let a = Math.min(nlo, nhi), b = Math.max(nlo, nhi);
    patch({ budget_min: a > 0 ? a : null, budget_max: b < 200 ? b : null });
  };
  const pct = (v) => (v / 200) * 100;
  const budgetLabel = lo === 0 && hi >= 200 ? "Any" : `$${lo} – ${hi >= 200 ? "$200+" : "$" + hi}`;

  // ----- exclude keywords -----
  const addKeyword = () => {
    const v = kwInput.trim();
    if (!v) return;
    if (!(request.exclude_keywords || []).some((k) => k.toLowerCase() === v.toLowerCase()))
      patch({ exclude_keywords: [...request.exclude_keywords, v] });
    setKwInput("");
  };

  // ----- exclude categories -----
  const toggleCategory = (c) => {
    const has = (request.exclude_categories || []).includes(c);
    patch({ exclude_categories: has ? request.exclude_categories.filter((x) => x !== c) : [...request.exclude_categories, c] });
  };

  const submit = async () => {
    setSubmitting(true);
    const r = await submitRecommendations();
    setSubmitting(false);
    if (!r.ok && r.status !== 503) toast(r.detail || "Something went wrong");
    router.push("/results");
  };

  return (
    <div className="card">
      <div className="card-pad">
        <div className="card-title">
          <div className="ic">🎁</div>
          <h2>Gift preferences</h2>
        </div>

        <div className="form-grid">
          {/* LEFT */}
          <div>
            <div className="field" style={{ marginBottom: 26 }}>
              <label htmlFor="f_recipient">Who is it for?</label>
              <div className="control">
                <select id="f_recipient" value={request.relationship || ""}
                  onChange={(e) => patch({ relationship: e.target.value || null })}>
                  <option value="">Anyone</option>
                  {RELATIONSHIPS.map((r) => <option key={r} value={r}>{r === "Other" ? "Someone else" : r}</option>)}
                </select>
              </div>
            </div>

            <div className="field" style={{ marginBottom: 26 }}>
              <div className="budget-head"><label style={{ margin: 0 }}>Budget</label><span className="val">{budgetLabel}</span></div>
              <div className="slider">
                <div className="track" />
                <div className="fill" style={{ left: pct(lo) + "%", width: pct(hi) - pct(lo) + "%" }} />
                <input type="range" min="0" max="200" step="5" value={lo}
                  onChange={(e) => setBudget(+e.target.value, hi)} />
                <input type="range" min="0" max="200" step="5" value={hi}
                  onChange={(e) => setBudget(lo, +e.target.value)} />
              </div>
              <div className="slider-ends"><span>$0</span><span>$200+</span></div>
            </div>

            <div className="field" style={{ marginBottom: 26 }}>
              <label htmlFor="f_zip">Delivery ZIP</label>
              <div className="control">
                <span className="lead">
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 21s-7-5.2-7-11a7 7 0 1114 0c0 5.8-7 11-7 11z" /><circle cx="12" cy="10" r="2.5" /></svg>
                </span>
                <input type="text" id="f_zip" maxLength={5} placeholder="94704"
                  value={request.delivery_zip_code || ""}
                  onChange={(e) => patch({ delivery_zip_code: e.target.value.trim() || null })} />
              </div>
            </div>

            <div className="field">
              <label htmlFor="f_age">Age range</label>
              <div className="control">
                <select id="f_age" value={request.age_range || ""}
                  onChange={(e) => patch({ age_range: e.target.value || null })}>
                  <option value="">Any age</option>
                  {AGE_RANGES.map((a) => <option key={a} value={a}>{a}</option>)}
                </select>
              </div>
            </div>
          </div>

          {/* RIGHT */}
          <div>
            <div className="field" style={{ marginBottom: 26 }}>
              <label htmlFor="f_occasion">Occasion</label>
              <div className="control">
                <select id="f_occasion" value={request.occasion || ""}
                  onChange={(e) => patch({ occasion: e.target.value || null })}>
                  <option value="">Any occasion</option>
                  {OCCASIONS.map((o) => <option key={o} value={o}>{o}</option>)}
                </select>
              </div>
            </div>

            <div className="field" style={{ marginBottom: 26 }}>
              <label>Interests</label>
              <div className="chips">
                {featured.map((tag) => {
                  const on = (request.interests || []).includes(tag);
                  return (
                    <div key={tag} className={"chip" + (on ? " on" : "")} onClick={() => toggleInterest(tag)}>
                      <span className="ck">✓</span>{FEATURED_TAG_LABELS[tag]}
                    </div>
                  );
                })}
                {extraSelected.map((tag) => (
                  <div key={tag} className="chip on" onClick={() => toggleInterest(tag)}>
                    <span className="ck">✓</span>{titleCase(tag)}
                  </div>
                ))}
              </div>
              <div className="other-wrap">
                <input type="text" placeholder="Other… search gift interests" value={otherQ}
                  onChange={(e) => setOtherQ(e.target.value)} autoComplete="off" />
                {otherQ.trim() ? (
                  <div className="tag-pop">
                    {otherHits.length ? otherHits.map((t) => (
                      <div key={t} onClick={() => { toggleInterest(t); setOtherQ(""); }}>{titleCase(t)}</div>
                    )) : <div className="none">No matching catalog interest</div>}
                  </div>
                ) : null}
              </div>
            </div>

            <div className="field">
              <label htmlFor="f_date">Arrival date</label>
              <div className="control">
                <span className="lead">
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M3 9h18M8 3v4M16 3v4" /></svg>
                </span>
                <input type="date" id="f_date" value={request.desired_arrival_date || ""}
                  onChange={(e) => patch({ desired_arrival_date: e.target.value || null })} />
              </div>
            </div>
          </div>
        </div>

        {/* exclusions + privacy */}
        <div className="form-grid" style={{ marginTop: 26 }}>
          <div className="field">
            <label>Gifts to avoid</label>
            <div className="control">
              <input type="text" placeholder="Type a product keyword, press Enter" value={kwInput}
                onChange={(e) => setKwInput(e.target.value)}
                onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); addKeyword(); } }} />
            </div>
            <div className="chips" style={{ marginTop: 10 }}>
              {(request.exclude_keywords || []).map((k) => (
                <span key={k} className="chip on">{k}
                  <span className="rm" onClick={() => patch({ exclude_keywords: request.exclude_keywords.filter((x) => x !== k) })}>×</span>
                </span>
              ))}
            </div>
          </div>

          <div className="field">
            <label>Categories to avoid</label>
            <div className="chips">
              {categories.length ? categories.map((c) => {
                const on = (request.exclude_categories || []).includes(c);
                return (
                  <div key={c} className={"chip" + (on ? " on" : "")} onClick={() => toggleCategory(c)}>
                    <span className="ck">✓</span>{c}
                  </div>
                );
              }) : <span style={{ color: "var(--muted)", fontSize: 13 }}>Loading categories from the API…</span>}
            </div>
          </div>
        </div>

        <div className="privacy" style={{ marginTop: 22 }}>
          <div className="t">🔒 Save these preferences for future gift searches?</div>
          <label><input type="radio" name="save" checked={request.save_preferences === true}
            onChange={() => patch({ save_preferences: true })} /> Yes, save them to my account</label>
          <label><input type="radio" name="save" checked={request.save_preferences !== true}
            onChange={() => patch({ save_preferences: false })} /> No, use them for this search only</label>
          <div className="note">Saving requires consent. Location, if given, is used only for regional trends — you can leave it blank.</div>
        </div>

        <div className="submit-row">
          <button className="btn" onClick={submit} disabled={submitting}>
            {submitting ? <span className="spin" /> : null}
            {mode === "refine" ? "Update recommendations" : "Show gift ideas"}
          </button>
        </div>
      </div>
    </div>
  );
}
