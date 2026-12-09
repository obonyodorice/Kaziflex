import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api, errorText } from "../../api.js";
import { useFlash } from "../../flash.jsx";
import { useApi, useTitle } from "../../hooks.js";
import { dateFmt, naturaltime } from "../../format.js";
import { Br, ErrorNote, Loading, StatusFilter } from "../../components/common.jsx";

function ComplaintCard({ c, statuses, onDone }) {
  const { flash } = useFlash();
  const [status, setStatus] = useState(c.status);
  const [notes, setNotes] = useState(c.admin_notes || "");
  const save = async (e) => {
    e.preventDefault();
    try { await api(`/admin/complaints/${c.id}/update/`, { method: "POST", body: { status, admin_notes: notes } }); flash("success", "Complaint updated."); }
    catch (err) { flash("danger", errorText(err)); }
    onDone();
  };
  const tone = c.status === "open" ? "danger" : c.status === "investigating" ? "warning" : c.status === "resolved" ? "success" : "secondary";
  return (
    <div className="row-card">
      <div className="d-flex flex-wrap justify-content-between align-items-start gap-2">
        <div>
          <h2 className="h6 fw-bold mb-1">{c.subject}</h2>
          <div className="small text-secondary">
            From <strong>{c.filed_by.name}</strong> ({c.filed_by.role_display}, <i className="bi bi-telephone" /> {c.filed_by.phone})
            &middot; {naturaltime(c.created_at)}
            {c.job && <> &middot; about <Link to={`/jobs/${c.job}`}>{c.job_title}</Link></>}
          </div>
        </div>
        <span className={`badge text-bg-${tone}`}>{c.status_display}</span>
      </div>

      <p className="my-3"><Br text={c.description} /></p>

      <form onSubmit={save} className="kf-form border-top pt-3">
        <div className="row g-2 align-items-end">
          <div className="col-md-3"><label className="form-label small mb-1" htmlFor={`status-${c.id}`}>Status</label>
            <select id={`status-${c.id}`} name="status" value={status} onChange={(e) => setStatus(e.target.value)}>{statuses.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}</select></div>
          <div className="col-md-6"><label className="form-label small mb-1" htmlFor={`notes-${c.id}`}>Admin notes</label>
            <textarea id={`notes-${c.id}`} name="admin_notes" rows="2" placeholder="What did you find? What was decided?" value={notes} onChange={(e) => setNotes(e.target.value)} /></div>
          <div className="col-md-3 d-grid"><button className="btn btn-primary">Save and notify</button></div>
        </div>
        {c.resolved_at && <div className="small text-secondary mt-2">Closed {dateFmt(c.resolved_at, "j M Y")}</div>}
      </form>
    </div>
  );
}

// core/admin/complaints.html: complaints and disputes sent in by workers and employers.
export default function AdminComplaints() {
  useTitle("Complaints - KaziFlex Admin");
  const [params] = useSearchParams();
  const status = params.get("status") || "";
  const { data, error, loading, reload } = useApi("/admin/complaints/", { status });
  if (loading && !data) return <Loading />;
  if (error) return <ErrorNote error={error} />;

  return (
    <>
      <div className="page-head mb-3">
        <h1>Complaints &amp; disputes</h1>
        <p className="text-secondary mb-0">Read each complaint, add your notes and update its status. The person who sent it is notified.</p>
      </div>

      <StatusFilter statuses={data.statuses} status={status} />

      {data.results.length === 0 ? (
        <div className="portal-card text-center py-5">
          <i className="bi bi-emoji-smile fs-1 text-secondary" />
          <h2 className="h5 fw-bold mt-2">No complaints {status ? "in this group" : "yet"}</h2>
          <p className="text-secondary mb-0">Complaints sent by workers and employers will appear here.</p>
        </div>
      ) : data.results.map((c) => <ComplaintCard key={c.id} c={c} statuses={data.statuses} onDone={reload} />)}
    </>
  );
}
