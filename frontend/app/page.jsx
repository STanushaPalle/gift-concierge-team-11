"use client";
import { useRouter } from "next/navigation";
import { useStore } from "@/lib/store";
import { TRENDING } from "@/lib/constants";
import PreferenceForm from "@/components/PreferenceForm";
import Spark from "@/components/Spark";

export default function HomePage() {
  const router = useRouter();
  const { patch, request, interestTags, submitRecommendations } = useStore();

  const useTrend = async (t) => {
    const seed = t.seed || {};
    const changes = {};
    if (seed.occasion) changes.occasion = seed.occasion;
    if (seed.budget_max != null) { changes.budget_max = seed.budget_max; changes.budget_min = request.budget_min || null; }
    if (seed.interests) {
      const valid = seed.interests.filter((tag) => interestTags.includes(tag));
      changes.interests = Array.from(new Set([...(request.interests || []), ...valid]));
    }
    const next = { ...request, ...changes };
    patch(changes);
    await submitRecommendations(next);
    router.push("/results");
  };

  return (
    <div className="wrap">
      <div className="hero">
        <h1>Let&apos;s find the perfect gift <Spark size={30} /></h1>
        <p>Tell us a little about them, or let your AI concierge guide you.</p>
      </div>

      <PreferenceForm mode="home" />

      <div className="section-head">
        <Spark size={22} />
        <h2>Trending now</h2>
      </div>
      <div className="trend-row">
        {TRENDING.map((t, i) => (
          <div className="trend" key={i} onClick={() => useTrend(t)}>
            <div className="thumb">{t.emoji}</div>
            <div className="meta">
              <span className={"badge " + t.cls}>📈 {t.badge}</span>
              <div className="nm">{t.name} <span className="chev">›</span></div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
