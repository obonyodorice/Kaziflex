// JavaScript versions of the Django template filters the pages used:
// date, floatformat, intcomma, naturaltime, pluralize, truncatechars, slice, linebreaksbr ...

const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
const pad = (n) => String(n).padStart(2, "0");

// Accepts "2026-11-20" (a date, no time zone problems) or a full timestamp.
export function toDate(value) {
  if (!value) return null;
  if (value instanceof Date) return value;
  return new Date(/^\d{4}-\d{2}-\d{2}$/.test(value) ? value + "T00:00:00" : value);
}

// {{ value|date:"d M Y" }}   supports the PHP-style letters Django uses: d j m n M F Y y D l H h g i A a
export function dateFmt(value, pattern = "d M Y") {
  const d = toDate(value);
  if (!d || isNaN(d)) return "";
  const hour12 = d.getHours() % 12 || 12;
  const map = {
    d: pad(d.getDate()), j: d.getDate(), m: pad(d.getMonth() + 1), n: d.getMonth() + 1,
    M: MONTHS[d.getMonth()].slice(0, 3), F: MONTHS[d.getMonth()], Y: d.getFullYear(), y: String(d.getFullYear()).slice(-2),
    D: DAYS[d.getDay()].slice(0, 3), l: DAYS[d.getDay()], H: pad(d.getHours()), h: pad(hour12), g: hour12,
    i: pad(d.getMinutes()), A: d.getHours() < 12 ? "AM" : "PM", a: d.getHours() < 12 ? "a.m." : "p.m.",
  };
  return pattern.replace(/\\?[a-zA-Z]/g, (c) => (c[0] === "\\" ? c[1] : c in map ? map[c] : c));
}

// {{ n|intcomma }}  1234567 -> 1,234,567
export const intcomma = (n) => Number(n || 0).toLocaleString("en-US", { maximumFractionDigits: 20 });

// {{ n|floatformat:2 }}  (Django: no argument = one decimal only when needed; a negative argument = only when needed)
export function floatformat(n, places = -1) {
  const v = Number(n);
  if (!isFinite(v)) return "";
  const keepOnlyIfNeeded = places < 0;
  const p = Math.abs(places);
  const rounded = v.toFixed(p);
  if (keepOnlyIfNeeded && Number(rounded) === Math.trunc(Number(rounded))) return String(Math.trunc(Number(rounded)));
  return rounded;
}

// {{ n|floatformat:0|intcomma }}  =>  money(n) "1,500"      and with decimals: money(n, 2) "1,500.50"
export const money = (n, places = 0) => Number(n || 0).toLocaleString("en-US", { minimumFractionDigits: places, maximumFractionDigits: places });

// {{ n|pluralize }}  ->  "" or "s"  (and "y,ies" style with two options)
export const pluralize = (n, suffix = "s") => {
  const [singular, plural] = suffix.includes(",") ? suffix.split(",") : ["", suffix];
  return Number(n) === 1 ? singular : plural;
};

export const truncatechars = (text, n) => (text && text.length > n ? text.slice(0, n - 1) + "…" : text || "");

// {{ value|naturaltime }}  "2 hours ago", "yesterday" style
export function naturaltime(value) {
  const d = toDate(value);
  if (!d) return "";
  const seconds = Math.max(0, Math.floor((Date.now() - d.getTime()) / 1000));
  if (seconds < 60) return seconds <= 1 ? "now" : `${seconds} seconds ago`;
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return minutes === 1 ? "a minute ago" : `${minutes} minutes ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return hours === 1 ? "an hour ago" : `${hours} hours ago`;
  const days = Math.floor(hours / 24);
  if (days < 7) return days === 1 ? "1 day ago" : `${days} days ago`;
  return dateFmt(d, "d M Y");
}

// {{ text|linebreaksbr }}   (use <Br text={...} /> in JSX)
export const lines = (text) => String(text || "").split(/\r?\n/);

export const initial = (name) => (name || "").slice(0, 1).toUpperCase();

// Builds "?a=1&b=2" without empty values (the `querystring` the Django views passed to the pagination include).
export function queryString(params) {
  const q = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => { if (v !== "" && v !== null && v !== undefined) q.set(k, v); });
  const s = q.toString();
  return s ? "?" + s : "";
}

// Today in the visitor's own time zone (Kenya is UTC+3), as YYYY-MM-DD.
export const today = () => {
  const d = new Date();
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
};
