import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api, errorText } from "../../api.js";
import { useFlash } from "../../flash.jsx";
import { useApi, useTitle } from "../../hooks.js";
import { dateFmt } from "../../format.js";
import { ErrorNote, Loading } from "../../components/common.jsx";

// core/admin/users.html: all workers and employers, with verification and suspension.
export default function AdminUsers() {
  useTitle("Users - KaziFlex Admin");
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { flash } = useFlash();
  const q = params.get("q") || "", role = params.get("role") || "", verified = params.get("verified") || "";
  const { data, error, loading, reload } = useApi("/admin/users/", { q, role, verified });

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
                        {u.is_verified ? <span className="badge text-bg-primary"><i className="bi bi-patch-check-fill" /> Verified</span> : <span className="badge text-bg-secondary">Not verified</span>}{" "}
                        {!u.is_active && <span className="badge text-bg-danger">Suspended</span>}
                      </td>
                      <td className="text-nowrap small">{dateFmt(u.date_joined, "j M Y")}</td>
                      <td className="text-end text-nowrap">
                        {u.is_verified
                          ? <button className="btn btn-outline-secondary btn-sm" onClick={() => act(u, "unverify")}>Remove verification</button>
                          : <button className="btn btn-primary btn-sm" onClick={() => act(u, "verify")}><i className="bi bi-patch-check me-1" /> Verify</button>}{" "}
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
          <p className="small text-secondary mt-2">Showing up to 100 of the newest users. Use the search to find someone older.</p>
        </>
      )}
    </>
  );
}
