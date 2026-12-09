"use client";
import { createContext, useContext, useEffect, useState, useCallback } from "react";
import { api } from "./api";
import { emptyRequest } from "./constants";

const Ctx = createContext(null);
export const useStore = () => useContext(Ctx);

export function StoreProvider({ children }) {
  const [request, setRequest] = useState(emptyRequest);
  const [results, setResults] = useState(null);
  const [budgetExpanded, setBudgetExpanded] = useState(false);
  const [ignoredInterests, setIgnoredInterests] = useState([]);
  const [ignoredCategories, setIgnoredCategories] = useState([]);
  const [selected, setSelected] = useState(null);
  const [lastError, setLastError] = useState(null);

  const [categories, setCategories] = useState([]);
  const [interestTags, setInterestTags] = useState([]);
  const [toastMsg, setToastMsg] = useState(null);

  // stable user id (contract: use "demo", stored in localStorage)
  useEffect(() => {
    let id = "demo";
    try {
      id = localStorage.getItem("gift-concierge-user-id") || "demo";
      localStorage.setItem("gift-concierge-user-id", id);
    } catch (_) {}
    setRequest((r) => ({ ...r, user_id: id }));
  }, []);

  // load selector options once
  useEffect(() => {
    api.categories().then((r) => { if (r.ok && r.data) setCategories(r.data.categories || []); });
    api.interestTags().then((r) => { if (r.ok && r.data) setInterestTags(r.data.interest_tags || []); });
  }, []);

  const patch = useCallback((changes) => setRequest((r) => ({ ...r, ...changes })), []);

  const showToast = useCallback((msg) => {
    setToastMsg(msg);
    window.clearTimeout(window.__gcToast);
    window.__gcToast = window.setTimeout(() => setToastMsg(null), 2400);
  }, []);

  // Both form and chat searches return the same recommendation envelope.
  const applyRecommendationResponse = useCallback((data) => {
    setResults(data.results || []);
    setBudgetExpanded(!!data.budget_expanded);
    setIgnoredInterests(data.ignored_interests || []);
    setIgnoredCategories(data.ignored_categories || []);
    setLastError(null);
  }, []);

  // Call POST /recommendations and store the response.
  const submitRecommendations = useCallback(async (override) => {
    const body = override || request;
    setLastError(null);
    const res = await api.recommend(body);
    if (res.ok && res.data) {
      applyRecommendationResponse(res.data);
      // Contract: replace the eight ranking fields from ranking_request,
      // keep context fields as the form already had them.
      const rr = res.data.ranking_request || {};
      setRequest((r) => ({
        ...r,
        occasion: rr.occasion ?? null,
        interests: rr.interests ?? [],
        budget_min: rr.budget_min ?? null,
        budget_max: rr.budget_max ?? null,
        delivery_zip_code: rr.delivery_zip_code ?? null,
        desired_arrival_date: rr.desired_arrival_date ?? null,
        exclude_keywords: rr.exclude_keywords ?? [],
        exclude_categories: rr.exclude_categories ?? [],
      }));
      return { ok: true };
    }
    // 503 (ranking not implemented), network error, etc.
    setResults([]);
    setBudgetExpanded(false);
    setIgnoredInterests([]);
    setIgnoredCategories([]);
    setLastError(res.detail || `Request failed (${res.status}).`);
    return { ok: false, detail: res.detail, status: res.status };
  }, [request, applyRecommendationResponse]);

  const value = {
    request, setRequest, patch,
    results, setResults,
    budgetExpanded, ignoredInterests, ignoredCategories,
    selected, setSelected,
    lastError, setLastError,
    categories, interestTags,
    submitRecommendations, applyRecommendationResponse,
    toast: showToast,
  };
  return (
    <Ctx.Provider value={value}>
      {children}
      {toastMsg ? <div className="toast">{toastMsg}</div> : null}
    </Ctx.Provider>
  );
}
