"use client";
import { createContext, useContext, useEffect, useState, useCallback, useRef } from "react";
import { api } from "./api";
import { emptyRequest } from "./constants";

const Ctx = createContext(null);
export const useStore = () => useContext(Ctx);

function searchKey(r) {
  return JSON.stringify([
    r.occasion, r.relationship, r.age_range, r.budget_min, r.budget_max,
    r.delivery_zip_code, r.desired_arrival_date,
    ...[r.interests, r.exclude_keywords, r.exclude_categories].map(xs => [...(xs || [])].sort()),
  ]);
}

export function StoreProvider({ children }) {
  const [request, setRequest] = useState(emptyRequest);
  const [results, setResults] = useState(null);
  const [searched, setSearched] = useState(null);
  const sequence = useRef(0);
  const resultsStale = searched !== null && searched !== searchKey(request);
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
  const applyRecommendationResponse = useCallback((data, submitted) => {
    sequence.current++;
    const effective = { ...submitted, ...data.ranking_request };
    setSearched(searchKey(effective));
    // An edit made during a slow search must survive its response.
    setRequest(current => searchKey(current) === searchKey(submitted)
      ? { ...current, ...data.ranking_request } : current);
    setResults(data.results || []);
    setBudgetExpanded(!!data.budget_expanded);
    setIgnoredInterests(data.ignored_interests || []);
    setIgnoredCategories(data.ignored_categories || []);
    setLastError(null);
  }, []);

  // Call POST /recommendations and store the response.
  const submitRecommendations = useCallback(async (override) => {
    const body = override || request;
    const id = ++sequence.current;
    setLastError(null);
    const res = await api.recommend(body);
    if (sequence.current !== id) return { ok: false, superseded: true };
    if (res.ok && res.data) {
      applyRecommendationResponse(res.data, body);
      return { ok: true, data: res.data };
    }
    setSearched(null);
    setResults([]);
    setBudgetExpanded(false);
    setIgnoredInterests([]);
    setIgnoredCategories([]);
    setLastError(res.detail || `Request failed (${res.status}).`);
    return { ok: false, detail: res.detail, status: res.status };
  }, [request, applyRecommendationResponse]);

  const value = {
    request, setRequest, patch,
    results, setResults, resultsStale,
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
