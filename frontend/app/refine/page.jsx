"use client";
import { useRouter } from "next/navigation";
import PreferenceForm from "@/components/PreferenceForm";

export default function RefinePage() {
  const router = useRouter();
  return (
    <div className="wrap">
      <div className="crumb"><a onClick={() => router.push("/results")}>Recommendations</a> / Refine</div>
      <div className="hero" style={{ margin: "6px 0 20px" }}>
        <h1 style={{ fontSize: 34 }}>Refine your preferences</h1>
        <p style={{ fontSize: 16 }}>Adjust anything and search again.</p>
      </div>
      <PreferenceForm mode="refine" />
    </div>
  );
}
