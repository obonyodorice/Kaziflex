import { Link, useSearchParams } from "react-router-dom";
import { lines } from "../format.js";
import { useFlash } from "../flash.jsx";
import { useAuth } from "../auth.jsx";

// ---- logo (includes/logo.html)
export function Logo() {
  return (
    <svg width="34" height="34" viewBox="0 0 32 32" aria-hidden="true">
      <path d="M4 22a12 12 0 0 1 24 0v1H4z" fill="#FBBF24" />
      <rect x="14" y="5" width="4" height="13" rx="2" fill="#F59E0B" />
      <rect x="2" y="22" width="28" height="5" rx="2.5" fill="#F97316" />
    </svg>
  );
}

// ---- messages (includes/messages.html)
export function Messages() {
  const { messages, dismiss } = useFlash();
  const { user } = useAuth();
  if (messages.length === 0) return null;
  return (
    <div className={`container${user ? "-fluid px-0" : ""} pt-3`}>
      {messages.map((m) => (
        <div key={m.id} className={`alert alert-${m.tags || "info"} alert-dismissible fade show`} role="alert">
          {m.text}
          <button type="button" className="btn-close" aria-label="Close" onClick={() => dismiss(m.id)} />
        </div>
      ))}
    </div>
  );
}

// ---- {{ text|linebreaksbr }}
export function Br({ text }) {
  return lines(text).map((line, i, all) => (i < all.length - 1 ? <span key={i}>{line}<br /></span> : <span key={i}>{line}</span>));
}

// ---- shown while a page waits for its data (the Django pages were rendered before they arrived)
export function Loading() {
  return <div className="text-center text-muted py-5"><div className="spinner-border" role="status"><span className="visually-hidden">Loading...</span></div></div>;
}

export function ErrorNote({ error }) {
  if (!error) return null;
  return <div className="alert alert-danger" role="alert">{error.message || String(error)}</div>;
}

// ---- includes/stat_card.html
export function StatCard({ icon, label, value, tone = "primary", noteValue, note }) {
  return (
    <div className="stat-card">
      <span className={`stat-icon bg-${tone}-subtle text-${tone}`}><i className={`bi ${icon}`} /></span>
      <div>
        <div className="stat-value">{value}</div>
        <div className="stat-label">{label}</div>
        {noteValue ? <div className="stat-note">{noteValue} {note}</div> : null}
      </div>
    </div>
  );
}

// ---- includes/status_filter.html     statuses = [{value, label}]
export function StatusFilter({ statuses, status }) {
  return (
    <div className="chip-row mb-3">
      <Link className={`chip ${!status ? "active" : ""}`} to={{ search: "" }}>All</Link>
      {statuses.map((s) => (
        <Link key={s.value} className={`chip ${status === s.value ? "active" : ""}`} to={{ search: `?status=${s.value}` }}>{s.label}</Link>
      ))}
    </div>
  );
}

// ---- includes/pagination.html      data = {count, next, previous}  (what the API sends)
export function Pagination({ data, pageSize }) {
  const [params] = useSearchParams();
  if (!data) return null;
  const pages = Math.ceil(data.count / pageSize);
  if (pages <= 1) return null;
  const number = Number(params.get("page") || 1);
  const to = (n) => { const next = new URLSearchParams(params); next.set("page", n); return { search: "?" + next.toString() }; };
  return (
    <nav aria-label="Pages">
      <ul className="pagination justify-content-center mt-4">
        {data.previous && <li className="page-item"><Link className="page-link" to={to(number - 1)}>Previous</Link></li>}
        <li className="page-item disabled"><span className="page-link">Page {number} of {pages}</span></li>
        {data.next && <li className="page-item"><Link className="page-link" to={to(number + 1)}>Next</Link></li>}
      </ul>
    </nav>
  );
}

// ---- the user's avatar / initial (used by the sidebar and top bar)
export function Initial({ children }) {
  return <>{(children || "").slice(0, 1).toUpperCase()}</>;
}
