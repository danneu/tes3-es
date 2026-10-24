// The voice server's JSON API (tools/voice/ui/server.py#Handler) and small
// formatting helpers.

export const enc = (s) => encodeURIComponent(String(s));

export function errText(e) {
  if (!e) return "unknown error";
  return e.message ? e.message : String(e);
}

export async function api(method, url, body) {
  const opts = { method, headers: {} };
  if (body !== undefined) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  let res;
  try {
    res = await fetch(url, opts);
  } catch (e) {
    throw new Error("network error: " + errText(e));
  }
  let data = null;
  if ((res.headers.get("content-type") || "").includes("json")) {
    try { data = await res.json(); } catch { data = null; }
  }
  if (!res.ok) throw new Error(data && data.error ? data.error : res.status + " " + res.statusText);
  return data;
}

export function fmtDur(d) {
  if (d === null || d === undefined || isNaN(d)) return "";
  return Number(d).toFixed(1) + "s";
}

/* m:ss, for the sample tally where totals run into minutes. */
export function fmtClock(d) {
  const total = Math.round(Number(d) || 0);
  const secs = total % 60;
  return Math.floor(total / 60) + ":" + (secs < 10 ? "0" : "") + secs;
}
