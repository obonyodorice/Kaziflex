import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api, apiBlobUrl, errorText } from "../../api.js";
import { useFlash } from "../../flash.jsx";
import { useApi, useTitle } from "../../hooks.js";
import { dateFmt } from "../../format.js";
import { ErrorNote, Loading } from "../../components/common.jsx";

function IdReview({ user, onClose, onDone }) {
  const { flash } = useFlash();
  const [src, setSrc] = useState(null);
  const [failed, setFailed] = useState(false);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let url = null;
    apiBlobUrl(`/admin/users/${user.id}/id-photo/`).then((u) => { url = u; setSrc(u); }).catch(() => setFailed(true));
    return () => { if (url) URL.revokeObjectURL(url); };
  }, [user.id]);

  const decide = async (action) => {
    setBusy(true);
    try {
      await api(`/admin/users/${user.id}/action/`, { method: "POST", body: { action, note } });
      flash("success", action === "verify" ? `${user.name} is now verified.` : `${user.name}'s ID was rejected.`);
      onDone();
    } catch (err) { flash("danger", errorText(err)); setBusy(false); }
  };

  return (
    <div className="modal d-block" style={{ background: "rgba(11,31,75,.55)" }} role="dialog" aria-modal="true" onClick={onClose}>
      <div className="modal-dialog modal-dialog-centered modal-lg" onClick={(e) => e.stopPropagation()}>
        <div className="modal-content border-0 shadow">
          <div className="modal-header">
            <h2 className="modal-title h5">ID check: {user.name}</h2>
            <button type="button" className="btn-close" aria-label="Close" onClick={onClose} />
          </div>
          <div className="modal-body">
            <p className="mb-2"><strong>ID number typed by the worker:</strong> {user.id_number || "none"}</p>
            <p className="small text-secondary">Check that the number on the card matches, the name is the same as the account name, and the photo is clear.</p>
            {failed ? <div className="alert alert-warning">The ID photo could not be loaded.</div>
              : src ? <img className="id-review-img" src={src} alt={`ID of ${user.name}`} /> : <p className="text-secondary">Loading the photo...</p>}
            <label className="form-label mt-3" htmlFor="id_note">Reason (only if you reject)</label>
            <input id="id_note" className="form-control" maxLength={200} value={note} onChange={(e) => setNote(e.target.value)} placeholder="For example: the photo is blurry" />
          </div>
          <div className="modal-footer">
            <button type="button" className="btn btn-outline-danger" disabled={busy || failed} onClick={() => decide("reject_id")}>Reject ID</button>
            <button type="button" className="btn btn-primary" disabled={busy || failed} onClick={() => decide("verify")}><i className="bi bi-patch-check me-1" /> Approve and verify</button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function AdminUsers() {
  useTitle("Users - KaziFlex Admin");
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { flash } = useFlash();
  const q = params.get("q") || "", role = params.get("role") || "", verified = params.get("verified") || "";
  const { data, error, loading, reload } = useApi("/admin/users/", { q, role, verified });
  const [reviewing, setReviewing] = useState(null);

  const filter = (e) => {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const next = new URLSearchParams();
    ["q", "role", "verified"].forEach((k) => { const v = form.get(k); if (v) next.set(k, v); });
    navigate({ pathname: "/portal/users", search: next.toString() ? "?" + next.toString() : "" });
  };
  const act = async (u, action) => {
    if (action === "suspend" && !window.confirm("Suspend this account? They will not be able to log in.")) return;
    try { await api(`/admin/users/${u.id}/action/`, { method: "POST", body: { action } }); flash("success", `${u.name}: ${action} done.`); }
    catch (err) { flash("danger", errorText(err)); }
    reload();
  };

  return (
    <>
      <div className="page-head mb-3">
        <h1>Users</h1>
        <p className="text-secondary mb-0">Verify workers and employers, or suspend an account.</p>
      </div>

      <form method="get" className="portal-card kf-form mb-4" onSubmit={filter} key={params.toString()}>
        <div className="row g-2 align-items-end">
          <div className="col-md-4"><label className="form-label" htmlFor="q">Name or phone</label><input type="text" id="q" name="q" defaultValue={q} placeholder="Search" /></div>
          <div className="col-md-3"><label className="form-label" htmlFor="role">Type</label>
            <select id="role" name="role" defaultValue={role}><option value="">Workers and employers</option><option value="worker">Workers</option><option value="employer">Employers</option></select></div>
          <div className="col-md-3"><label className="form-label" htmlFor="verified">Verification</label>
            <select id="verified" name="verified" defaultValue={verified}><option value="">All</option><option value="no">Not verified</option><option value="yes">Verified</option></select></div>
          <div className="col-md-2 d-grid"><button className="btn btn-primary">Filter</button></div>
        </div>
      </form>

      {loading && !data ? <Loading /> : error ? <ErrorNote error={error} /> : (
        <>
          <div className="portal-card p-0">
            <div className="table-responsive">
              <table className="table table-hover mb-0">
                <thead className="table-light"><tr><th>User</th><th>Type</th><th>Status</th><th>Joined</th><th className="text-end">Actions</th></tr></thead>
                <tbody>
                  {data.results.length === 0 && <tr><td colSpan="5" className="text-center text-secondary py-5">No users match these filters.</td></tr>}
                  {data.results.map((u) => (
                    <tr key={u.id}>
                      <td>
                        <div className="d-flex align-items-center gap-2">
                          <span className="avatar avatar-sm">{u.name.slice(0, 1).toUpperCase()}</span>
                          <div>
                            {u.role === "worker" ? <Link className="fw-semibold" to={`/accounts/worker/${u.worker_profile_id}`}>{u.name}</Link> : <strong>{u.name}</strong>}
                            <div className="small text-secondary"><i className="bi bi-telephone" /> {u.phone}
                              {u.business_name && <> &middot; {u.business_name}</>}
                              {u.role === "worker" && u.location && <> &middot; {u.location}</>}</div>
                          </div>
                        </div>
                      </td>
                      <td><span className="badge text-bg-light border">{u.role_display}</span></td>
                      <td>
                        {u.is_verified ? <span className="badge text-bg-primary"><i className="bi bi-patch-check-fill" /> Verified</span>
                          : u.id_status === "pending" ? <span className="badge text-bg-warning">ID waiting for review</span>
                          : u.id_status === "rejected" ? <span className="badge text-bg-danger">ID rejected</span>
                          : <span className="badge text-bg-secondary">Not verified</span>}{" "}
                        {!u.is_active && <span className="badge text-bg-danger">Suspended</span>}
                      </td>
                      <td className="text-nowrap small">{dateFmt(u.date_joined, "j M Y")}</td>
                      <td className="text-end text-nowrap">
                        {u.role === "worker" && !u.is_verified && (
                          u.has_id_photo
                            ? <button className="btn btn-primary btn-sm" onClick={() => setReviewing(u)}><i className="bi bi-person-vcard me-1" /> Review ID</button>
                            : <span className="small text-secondary me-2">No ID sent</span>
                        )}
                        {u.role === "employer" && !u.is_verified && <button className="btn btn-primary btn-sm" onClick={() => act(u, "verify")}><i className="bi bi-patch-check me-1" /> Verify</button>}
                        {u.is_verified && <button className="btn btn-outline-secondary btn-sm" onClick={() => act(u, "unverify")}>Remove verification</button>}{" "}
                        {u.is_active
                          ? <button className="btn btn-outline-danger btn-sm" onClick={() => act(u, "suspend")}>Suspend</button>
                          : <button className="btn btn-success btn-sm" onClick={() => act(u, "reactivate")}>Reactivate</button>}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
          {reviewing && <IdReview user={reviewing} onClose={() => setReviewing(null)} onDone={() => { setReviewing(null); reload(); }} />}
          <p className="small text-secondary mt-2">Showing up to 100 of the newest users. Use the search to find someone older.</p>
        </>
      )}
    </>
  );
}
