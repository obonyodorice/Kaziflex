const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
const pad = (n) => String(n).padStart(2, "0");

export function toDate(value) {
  if (!value) return null;
  if (value instanceof Date) return value;
  return new Date(/^\d{4}-\d{2}-\d{2}$/.test(value) ? value + "T00:00:00" : value);
}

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

export const intcomma = (n) => Number(n || 0).toLocaleString("en-US", { maximumFractionDigits: 20 });

export function floatformat(n, places = -1) {
  const v = Number(n);
  if (!isFinite(v)) return "";
  const keepOnlyIfNeeded = places < 0;
  const p = Math.abs(places);
  const rounded = v.toFixed(p);
  if (keepOnlyIfNeeded && Number(rounded) === Math.trunc(Number(rounded))) return String(Math.trunc(Number(rounded)));
  return rounded;
}

export const pluralize = (n, suffix = "s") => {
  const [singular, plural] = suffix.includes(",") ? suffix.split(",") : ["", suffix];
  return Number(n) === 1 ? singular : plural;
};

export const truncatechars = (text, n) => (text && text.length > n ? text.slice(0, n - 1) + "…" : text || "");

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

export const lines = (text) => String(text || "").split(/\r?\n/);

export const today = () => {
  const d = new Date();
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
};
