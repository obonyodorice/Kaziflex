import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api, errorText } from "../../api.js";
import { useFlash } from "../../flash.jsx";
import { useApi, useTitle } from "../../hooks.js";
import { floatformat } from "../../format.js";
import { ErrorNote, Loading } from "../../components/common.jsx";

// One job's row. The note box belongs to this row, so it keeps its own text.
function ModerationRow({ job, onDone }) {
  const { flash } = useFlash();
  const [note, setNote] = useState("");
  const act = async (action) => {
    try {
      const updated = await api(`/admin/jobs/${job.id}/moderate/`, { method: "POST", body: { action, note } });
      flash("success", `'${updated.title}': ${updated.moderation_display}.`);
    } catch (err) { flash("danger", errorText(err)); }
    setNote(""); onDone();
  };
  const tone = job.moderation === "approved" ? "success" : job.moderation === "flagged" ? "warning" : "danger";
  return (
    <div className="row-card">
      <div className="row g-3 align-items-center">
        <div className="col-lg-5 d-flex gap-3">
          <img className="thumb" style={{ width: "4rem", height: "4rem" }} src={job.image_url} alt="" />
          <div>
            <Link className="fw-bold text-navy" to={`/jobs/${job.id}`}>{job.title}</Link>
            <div className="small text-secondary">{job.employer.business_name} &middot; {job.category.name} &middot; {job.location}</div>
            <div className="mt-1">
              <span className={`badge text-bg-${job.status_style}`}>{job.status_display}</span>{" "}
              <span className={`badge text-bg-${tone}`}>{job.moderation_display}</span>
              <span className="small text-secondary ms-1">{job.workers_recruited}/{job.workers_required} hired &middot; KES {floatformat(job.pay_amount, 0)} {job.pay_basis_display}</span>
            </div>
            {job.admin_note && <div className="small fst-italic mt-1">Note: {job.admin_note}</div>}
          </div>
        </div>
        <div className="col-lg-7">
          <form className="kf-form" onSubmit={(e) => e.preventDefault()}>
            <div className="row g-2">
              <div className="col-md-5"><input type="text" name="note" maxLength="200" placeholder="Note to the employer (optional)" value={note} onChange={(e) => setNote(e.target.value)} /></div>
              <div className="col-md-7 d-flex gap-2">
                <button type="button" className="btn btn-success btn-sm flex-fill" disabled={job.moderation === "approved"} onClick={() => act("approve")}>Approve</button>
                <button type="button" className="btn btn-warning btn-sm flex-fill" disabled={job.moderation === "flagged"} onClick={() => act("flag")}>Flag</button>
                <button type="button" className="btn btn-danger btn-sm flex-fill" disabled={job.moderation === "removed"} onClick={() => act("remove")}>Remove</button>
              </div>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}

// core/admin/jobs.html: job moderation. Approve, flag or remove a job (and tell the employer why).
export default function AdminJobs() {
  useTitle("Job moderation - KaziFlex Admin");
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const moderation = params.get("moderation") || "", status = params.get("status") || "";
  const { data, error, loading, reload } = useApi("/admin/jobs/", { moderation, status });

  const filter = (e) => {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const next = new URLSearchParams();
    ["moderation", "status"].forEach((k) => { const v = form.get(k); if (v) next.set(k, v); });
    navigate({ pathname: "/portal/jobs", search: next.toString() ? "?" + next.toString() : "" });
  };

  return (
    <>
      <div className="page-head mb-3">
        <h1>Job moderation</h1>
        <p className="text-secondary mb-0">Check job posts. A flagged or removed job is hidden from workers and the employer is notified.</p>
      </div>

      <form method="get" className="portal-card kf-form mb-4" onSubmit={filter} key={params.toString()}>
        <div className="row g-2 align-items-end">
          <div className="col-md-4"><label className="form-label" htmlFor="moderation">Moderation</label>
            <select id="moderation" name="moderation" defaultValue={moderation}><option value="">All</option>{(data ? data.moderations : []).map((m) => <option key={m.value} value={m.value}>{m.label}</option>)}</select></div>
          <div className="col-md-4"><label className="form-label" htmlFor="status">Job status</label>
            <select id="status" name="status" defaultValue={status}><option value="">All</option>{(data ? data.statuses : []).filter((s) => s.value !== "draft").map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}</select></div>
          <div className="col-md-2 d-grid"><button className="btn btn-primary">Filter</button></div>
        </div>
      </form>

      {loading && !data ? <Loading /> : error ? <ErrorNote error={error} /> : (
        <>
          {data.results.length === 0
            ? <div className="portal-card text-center py-5 text-secondary"><i className="bi bi-briefcase fs-1 d-block" />No jobs match these filters.</div>
            : data.results.map((job) => <ModerationRow key={job.id} job={job} onDone={reload} />)}
          <p className="small text-secondary">Showing up to 100 jobs.</p>
        </>
      )}
    </>
  );
}
