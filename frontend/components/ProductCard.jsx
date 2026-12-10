"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useStore } from "@/lib/store";
import styles from "./Recommendations.module.css";

// Used when Walmart does not return a product photo.
const art = {
  gift: <><path d="M20 45h60v40H20zM14 33h72v15H14z"/><path fill="#ffc220" d="M44 33h12v52H44zM50 32C16 34 22 2 39 16c6 5 9 11 11 16 2-5 5-11 11-16 17-14 23 18-11 16Z"/></>,
  game: <><path d="M31 25h38c12 0 16 15 20 43 2 16-10 17-17 8L61 63H39L28 76c-7 9-19 8-17-8 4-28 8-43 20-43Z"/><path d="M25 45h16m-8-8v16"/><circle fill="#ffc220" cx="64" cy="48" r="4"/><circle fill="#74c6bc" cx="74" cy="39" r="4"/></>,
  movie: <><path d="M17 38h66v46H17zM17 38l-3-14 64-13 3 14z"/><path d="m28 22 10 10m10-14 10 10M17 51h66"/><path fill="#ffc220" d="m44 58 16 9-16 10z"/></>,
  kitchen: <><path d="M21 44h58v22q0 14-14 14H35q-14 0-14-14zM11 50h10m58 0h10M17 42h66"/><path fill="#ffc220" d="M24 41q26-30 52 0z"/><path d="M45 24h10m-5 0v3M32 12q-5 6 0 11m36-11q-5 6 0 11"/></>,
  audio: <><path fill="none" d="M16 60V46a34 34 0 0 1 68 0v14"/><rect x="12" y="48" width="23" height="34" rx="10"/><rect x="65" y="48" width="23" height="34" rx="10"/><path stroke="#0071dc" d="M28 56v18m44-18v18"/></>,
  tech: <><rect x="13" y="19" width="74" height="51" rx="6"/><path fill="#a7d9ff" d="M20 26h60v36H20z"/><path d="M50 70v12m-16 0h32"/><path stroke="white" d="m33 48 10-10m-3 15 14-14"/></>,
  holiday: <><path fill="#79c5ab" d="m50 19 20 25h-9l16 17H65l17 17H18l17-17H23l16-17h-9z"/><path d="M50 78v9"/><path fill="#ffc220" d="m50 7 4 8 9 1-7 6 2 9-8-5-8 5 2-9-7-6 9-1z"/><path stroke="#fff" d="m42 47 1 1m14 8 1 1m-18 9 1 1"/></>,
  care: <><rect x="28" y="33" width="44" height="53" rx="10"/><path d="M43 33V22h14v11m-7-11v-9h20v5"/><path fill="#ffcc80" d="M50 45c-3 6-12 13-12 19a12 12 0 0 0 24 0c0-6-9-13-12-19Z"/></>,
  apparel: <path d="m35 16-24 14 10 21 10-5v38h38V46l10 5 10-21-24-14q-15 21-30 0Z"/>,
  home: <><path d="M20 45 50 17l30 28v38H20zM11 50l39-36 39 36"/><path fill="#ffc220" d="M42 83V57h16v26z"/></>,
};

function artwork(item) {
  const name = item.product_name;
  if (/blu-ray|\bdvd\b/i.test(name)) return "movie";
  if (/headphone|earbud|headset/i.test(name)) return "audio";
  if (/cookware|skillet|saucepan|blender|air fryer|kitchen|bakeware|slow cooker/i.test(name)) return "kitchen";
  return ({
    "Gaming & Movies": "game", "Holiday Shop": "holiday", Electronics: "tech",
    "Personal Care": "care", Beauty: "care", "Clothing, Shoes & Accessories": "apparel",
    "Home, Garden & Tools": "home",
  })[item.product_category] || "gift";
}

export function ProductArt({ item, size = 88 }) {
  return <svg aria-hidden="true" viewBox="0 0 100 100" width={size} height={size} fill="white" stroke="#003b73" strokeWidth="4" strokeLinejoin="round" strokeLinecap="round">{art[artwork(item)]}</svg>;
}

export function ProductPhoto({ item, size = 88 }) {
  const [showImage, setShowImage] = useState(Boolean(item?.image_url));
  useEffect(() => { setShowImage(Boolean(item?.image_url)); }, [item?.image_url]);
  if (showImage && item?.image_url) {
    return <img src={item.image_url} alt={item.product_name || "Gift"} onError={() => setShowImage(false)} />;
  }
  return <ProductArt item={item} size={size} />;
}

function composeReason(item) {
  const parts = [];
  const interests = item.matched_interests || [];
  if (interests.length) {
    parts.push(`Matches their love of ${interests.join(" and ")}`);
  }
  if ((item.matched_occasion_keywords || []).length) {
    parts.push(interests.length ? "a strong fit for the occasion" : "A strong fit for the occasion");
  }
  if (item.customer_rating != null && item.review_count) {
    parts.push(`rated ${item.customer_rating} stars by ${Number(item.review_count).toLocaleString()} shoppers`);
  } else if (item.customer_rating != null) {
    parts.push(`rated ${item.customer_rating} stars`);
  }
  let sentence = parts.join(", ");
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
  const pick = (dest) => { setSelected(item); router.push(dest); };
  const kind = artwork(item);
  const scores = item.scores || {};
  const days = item.estimated_delivery_days;
  const count = item.review_count;
  const url = /^https?:\/\//i.test(item.url || "") ? item.url : null;

  return (
    <article className="product">
      <div className={styles.art} data-kind={kind}>
        <span className={"rank" + (index === 0 ? " best" : "")}>{index === 0 ? "Top pick" : "#" + (index + 1)}</span>
        <ProductPhoto item={item} />
        <span>{item.product_category}</span>
      </div>
      <div className="body">
        <div className="price">
          {item.price != null ? "$" + Number(item.price).toFixed(2) : "See price"}
          {item.budget_excess > 0 && <span className="excess">${Number(item.budget_excess).toFixed(2)} over budget</span>}
        </div>
        <h2 className="nm" title={item.product_name}>
          {url ? <a href={url} target="_blank" rel="noopener noreferrer">{item.product_name}</a> : item.product_name}
        </h2>
        <div className={styles.rating}>
          {item.customer_rating != null ? <>
            <span aria-hidden="true">★</span> {item.customer_rating.toFixed(1)} / 5
            {count > 0 && ` · ${count.toLocaleString("en-US")} review${count === 1 ? "" : "s"}`}
          </> : "No customer rating yet"}
        </div>
        <div className="why"><b>Why:</b> {composeReason(item)}</div>
        {item.variant_options?.length > 0 && (
          <details className={styles.options}>
            <summary>Product options</summary>
            {item.variant_options.map((opt, i) => <div key={i}>{opt.option_type} · {opt.option_value}</div>)}
          </details>
        )}
        <div className="deliv">{days == null ? "Check delivery at Walmart" : `Estimated delivery in ${days} day${days === 1 ? "" : "s"}`}</div>
        {scores.final != null && (
          <details className={styles.scores}>
            <summary>How this gift ranked</summary>
            <dl>{Object.entries({ final: "Overall", preference: "Preferences", trend: "Trend", quality: "Quality" }).map(([key, label]) =>
              scores[key] != null && <div key={key}><dt>{label}</dt><dd>{scores[key].toFixed(2)}</dd></div>
            )}</dl>
          </details>
        )}
      </div>
      {url && <a className="cta" style={{ textAlign: "center" }} href={url} target="_blank" rel="noopener noreferrer">View on Walmart</a>}
      <div className={styles.actions}>
        <button className="btn ghost sm" onClick={() => pick("/delivery")}>Delivery</button>
        <button className="btn ghost sm" onClick={() => pick("/message")}>Gift note</button>
      </div>
    </article>
  );
}
