export const defaultPreferences = {
  location: "", miles: 25, salary_min: 0, work_mode: "all",
  career_level: "graduate", job_type: "all", days: 0, include_remote: false,
};

export async function readJson(response) {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message = typeof data.detail === "string" ? data.detail :
      Array.isArray(data.detail) ? data.detail.map(item => item.msg).join("; ") :
      `Request failed (${response.status}).`;
    throw new Error(message);
  }
  return data;
}
export async function jsonRequest(path, method = "GET", body, signal) {
  return readJson(await fetch(path, {
    method, signal, cache: "no-store", credentials: "same-origin",
    headers: { ...(method === "GET" ? {} : {"X-Searchly-Request":"1"}), ...(body === undefined ? {} : {"Content-Type":"application/json"}) },
    ...(body === undefined ? {} : {body: JSON.stringify(body)}),
  }));
}
export async function getCareerPreferences() {
  return {...defaultPreferences, ...await jsonRequest("/api/account/preferences")};
}
export async function saveCareerPreferences(prefs) {
  const {location, miles, salary_min, work_mode, career_level} = prefs;
  const result = await jsonRequest("/api/account/preferences", "PUT", {location, miles, salary_min, work_mode, career_level: ["graduate","internship","experienced","all"].includes(career_level) ? career_level : "graduate"});
  window.dispatchEvent(new Event("searchly:preferences-changed"));
  return result;
}
export function searchParamsFor(query, prefs = {}) {
  const p = {...defaultPreferences, ...prefs};
  const params = new URLSearchParams({q: query || ""});
  for (const key of ["location","miles","salary_min","work_mode","career_level","job_type","days","include_remote"]) {
    if (p[key] !== undefined && p[key] !== null) params.set(key, String(p[key]));
  }
  return params;
}
export function preferencesFromParams(params, saved) {
  const p = {...defaultPreferences, ...saved};
  for (const key of ["location","work_mode","career_level","job_type"]) if (params.has(key)) p[key] = params.get(key);
  for (const key of ["miles","salary_min","days"]) if (params.has(key) && Number.isFinite(Number(params.get(key)))) p[key] = Number(params.get(key));
  if (params.has("include_remote")) p.include_remote = params.get("include_remote") === "true";
  if (![0,5,10,25,50,100].includes(p.miles)) p.miles = 25;
  if (![0,1,3,7,14,30].includes(p.days)) p.days = 0;
  if (!["all","Remote","Hybrid","On-site"].includes(p.work_mode)) p.work_mode = "all";
  if (!["graduate","early","possible","internship","experienced","unknown","all"].includes(p.career_level)) p.career_level = "graduate";
  if (!["all","full_time","part_time","contract"].includes(p.job_type)) p.job_type = "all";
  p.salary_min = Math.min(1000000, Math.max(0, Math.floor(Number(p.salary_min)||0)));
  return p;
}
export function liveQuery(query, prefs, page = 1) {
  const params = searchParamsFor(query, prefs);
  params.delete("q");
  params.set("search", query || "");
  params.set("page", String(page));
  params.set("limit", "200");
  params.set("order", query ? "newest" : "discovery");
  params.set("allow_unknown", "true");
  return params;
}
export function requestCareer(payload, signal) {
  return jsonRequest("/api/career/discover", "POST", payload, signal);
}
