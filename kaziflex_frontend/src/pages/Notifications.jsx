import { useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { useApi, useTitle } from "../hooks.js";
import { naturaltime } from "../format.js";
import { ErrorNote, Loading } from "../components/common.jsx";
import ShowMore from "../components/ShowMore.jsx";

// accounts/notifications.html
export default function Notifications() {
  useTitle("Notifications - KaziFlex");
  const navigate = useNavigate();
  const { setUnread } = useAuth();
  const { data, error, loading, reload } = useApi("/notifications/");
  if (loading && !data) return <Loading />;
  if (error) return <ErrorNote error={error} />;

  // Opening a notification marks it as read, then goes to the page it points to.
  const open = async (n) => {
    if (!n.is_read) await api(`/notifications/${n.id}/read/`, { method: "POST" }).catch(() => {});
    if (n.link) navigate(n.link); else reload();
  };
  const readAll = async (e) => { e.preventDefault(); await api("/notifications/read-all/", { method: "POST" }); setUnread(0); reload(); };

  return (
    <>
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
        <div>
          <h1 className="h4 fw-bold text-navy mb-0">Notifications</h1>
          <p className="text-secondary mb-0">Updates about your applications, jobs and payments</p>
        </div>
        {data.unread > 0 && <form onSubmit={readAll}><button className="btn btn-outline-primary btn-sm"><i className="bi bi-check2-all me-1" /> Mark all as read</button></form>}
      </div>

      <div style={{ maxWidth: "48rem" }}>
        {data.results.length === 0 ? (
          <div className="portal-card text-center py-5">
            <i className="bi bi-bell-slash fs-1 text-secondary" />
            <h2 className="h5 fw-bold mt-2">No notifications yet</h2>
            <p className="text-secondary mb-0">When an employer replies to your application, or something happens with your jobs, you will see it here.</p>
          </div>
        ) : <ShowMore limit={10} noun="notifications">{data.results.map((n) => (
          <form key={n.id} onSubmit={(e) => { e.preventDefault(); open(n); }}>
            <button type="submit" className={`notice ${!n.is_read ? "notice-unread" : ""}`}>
              <span className="notice-icon"><i className={`bi ${n.is_read ? "bi-bell" : "bi-bell-fill"}`} /></span>
              <span className="notice-text"><strong>{n.title}</strong>{n.body && <small>{n.body}</small>}</span>
              <span className="notice-time">{naturaltime(n.created_at)}</span>
            </button>
          </form>
        ))}</ShowMore>}
      </div>
    </>
  );
}
