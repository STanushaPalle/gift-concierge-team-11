"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useStore } from "@/lib/store";
import { titleCase } from "@/lib/constants";
import ProductCard from "./ProductCard";
import styles from "./Recommendations.module.css";

export default function ResultsBody() {
  const router = useRouter();
  const { request, results, budgetExpanded, ignoredInterests, ignoredCategories, lastError, resultsStale, submitRecommendations } = useStore();
  const [refreshing, setRefreshing] = useState(false);

  async function refresh() {
    setRefreshing(true);
    try {
      if ((await submitRecommendations()).ok) window.scrollTo(0, 0);
    } finally {
      setRefreshing(false);
    }
  }

  const tags = [];
  if (request.occasion) tags.push(request.occasion);
  if (request.relationship) tags.push("For " + request.relationship);
  (request.interests || []).forEach((t) => tags.push(titleCase(t)));
  if (request.budget_min != null || request.budget_max != null)
    tags.push(request.budget_max == null ? `From $${request.budget_min}` :
      request.budget_min == null ? `Up to $${request.budget_max}` : `$${request.budget_min}–$${request.budget_max}`);
  if (request.desired_arrival_date) tags.push("By " + request.desired_arrival_date);
  if (request.delivery_zip_code) tags.push("ZIP " + request.delivery_zip_code);
  (request.exclude_categories || []).forEach((c) => tags.push("No " + c));

  const has = Array.isArray(results) && results.length > 0;

  return (
    <div className={`wrap ${styles.page}`}>
      <div className="crumb"><a onClick={() => router.push("/")}>Gift Concierge</a> / Recommendations</div>
      <div className="results-top">
        <h1>{resultsStale ? "Update your gift ideas" : has ? `${results.length} gift idea${results.length === 1 ? "" : "s"} for you` : "Recommendations"}</h1>
        <button className="btn ghost sm" style={{ marginLeft: "auto" }} onClick={() => router.push("/refine")}>← Refine preferences</button>
      </div>
      {tags.length ? <div className="summary-tags">{tags.map((t, i) => <span key={i} className="st">{t}</span>)}</div> : null}
      {has && <p className={styles.summary}>Picks are ranked using preferences and shopping trends. Photos come from Walmart. Check Walmart for current prices and delivery.</p>}
      {lastError && <div className="notice err" role="alert">{lastError}</div>}
      {(resultsStale || lastError) && (
        <div className={`notice ${styles.refresh}`} role="status">
          {resultsStale ? "Your preferences changed. Any gifts below are from the previous search." : "Try your search again."}
          <button className="btn sm" disabled={refreshing} onClick={refresh}>{refreshing ? "Updating…" : "Refresh gift ideas"}</button>
        </div>
      )}
      {!resultsStale && budgetExpanded ? <div className="notice">No gifts fit the original budget. These alternatives may fall outside your price range.</div> : null}
      {!resultsStale && ignoredInterests.length ? <div className="notice">The catalog has no interest tags for {ignoredInterests.join(", ")}. These interests did not affect the ranking.</div> : null}
      {!resultsStale && ignoredCategories.length ? <div className="notice">Unknown categories ignored: {ignoredCategories.join(", ")}.</div> : null}

      {has ? (
        <div className={"results-grid" + (resultsStale ? " stale" : "")}>
          {results.map((item, i) => (
            <ProductCard key={`${item.product_id}-${item.product_category}`} item={item} index={i} />
          ))}
        </div>
      ) : !lastError && !resultsStale ? (
        <div className="results-grid">
          <div className="empty">
            <div style={{ fontSize: 50 }}>🔍</div>
            <h2 style={{ margin: "10px 0" }}>{results ? "No gifts matched this search" : "No gift ideas yet"}</h2>
            <p>{results ? "Try a later delivery date or remove a category exclusion." : "Choose a few preferences to get started."}</p>
            <button className="btn" style={{ marginTop: 14 }} onClick={() => router.push(results ? "/refine" : "/")}>{results ? "Adjust preferences" : "Start a search"}</button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
