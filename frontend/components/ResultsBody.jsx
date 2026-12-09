"use client";
import { useRouter } from "next/navigation";
import { useStore } from "@/lib/store";
import { titleCase } from "@/lib/constants";
import ProductCard from "./ProductCard";

export default function ResultsBody() {
  const router = useRouter();
  const { request, results, budgetExpanded, ignoredInterests, ignoredCategories, lastError } = useStore();

  const tags = [];
  if (request.occasion) tags.push(request.occasion);
  if (request.relationship) tags.push("For " + request.relationship);
  (request.interests || []).forEach((t) => tags.push(titleCase(t)));
  if (request.budget_min != null || request.budget_max != null)
    tags.push(`${request.budget_min != null ? "$" + request.budget_min : "$0"}–${request.budget_max != null ? "$" + request.budget_max : "$200+"}`);
  if (request.desired_arrival_date) tags.push("By " + request.desired_arrival_date);
  if (request.delivery_zip_code) tags.push("ZIP " + request.delivery_zip_code);
  (request.exclude_categories || []).forEach((c) => tags.push("No " + c));

  const has = Array.isArray(results) && results.length > 0;

  return (
    <div className="wrap">
      <div className="crumb"><a onClick={() => router.push("/")}>Gift Concierge</a> / Recommendations</div>
      <div className="results-top">
        <h1>{has ? `${results.length} gift ideas for you` : "Recommendations"}</h1>
        <button className="btn ghost sm" style={{ marginLeft: "auto" }} onClick={() => router.push("/refine")}>← Refine preferences</button>
      </div>
      {tags.length ? <div className="summary-tags">{tags.map((t, i) => <span key={i} className="st">{t}</span>)}</div> : null}
      <div className="results-sub">
        Ranked by the backend: S = 0.5·Preference + 0.3·Trend + 0.2·Quality. Each card shows why it was recommended.
      </div>

      {lastError ? (
        <div className="notice err">
          {lastError}
          {" "}The recommendation engine is not connected yet — the form, Your People, and consent still work.
        </div>
      ) : null}
      {budgetExpanded ? <div className="notice">Nothing matched your budget, so it was widened. Rows marked “over” exceed your original max.</div> : null}
      {ignoredInterests.length ? <div className="notice">Not in the catalog, so not ranked: {ignoredInterests.join(", ")}.</div> : null}
      {ignoredCategories.length ? <div className="notice">Unknown categories ignored: {ignoredCategories.join(", ")}.</div> : null}

      {has ? (
        <div className="results-grid">
          {results.map((item, i) => (
            <ProductCard key={`${item.product_id}-${item.product_category}`} item={item} index={i} />
          ))}
        </div>
      ) : !lastError ? (
        <div className="results-grid">
          <div className="empty">
            <div style={{ fontSize: 50 }}>🔍</div>
            <h2 style={{ margin: "10px 0" }}>No gift ideas yet</h2>
            <p>Set a few preferences and hit “Show gift ideas”, or leave fields blank for broader picks.</p>
            <button className="btn" style={{ marginTop: 14 }} onClick={() => router.push("/")}>Start a search</button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
