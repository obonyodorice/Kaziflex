import { Link, useParams, useSearchParams } from "react-router-dom";
import { api, errorText } from "../../api.js";
import { useFlash } from "../../flash.jsx";
import { useApi, useTitle } from "../../hooks.js";
import { dateFmt, floatformat, naturaltime, pluralize } from "../../format.js";
import { ErrorNote, Loading, StatusFilter } from "../../components/common.jsx";

// jobs/employer/applicants.html: applicants for ONE job. Shortlist, accept or reject.
// The rule "never accept more workers than the job needs" is enforced by the server (jobs/services.py).
export default function Applicants() {
  const { id } = useParams();
  const [params] = useSearchParams();
  const status = params.get("status") || "";
  const { flash } = useFlash();
  const { data, error, loading, reload } = useApi(`/employer/jobs/${id}/applicants/`, { status });
  useTitle(data ? `Applicants: ${data.job.title} - KaziFlex` : "KaziFlex");
  if (loading && !data) return <Loading />;
  if (error) return <ErrorNote error={error} />;
  const { job, statuses, results: applications } = data;

  const decide = async (a, decision) => {
    if (decision === "reject" && a.status === "accepted" && !window.confirm("Remove this worker from the job? Their place will be free again.")) return;
    try { await api(`/employer/applications/${a.id}/decide/`, { method: "POST", body: { decision } }); flash("success", "Done. The worker has been notified."); }
    catch (err) { flash("danger", errorText(err)); }
    reload();
  };

  return (
    <>
      <Link to="/employer/jobs" className="small"><i className="bi bi-arrow-left" /> Back to my jobs</Link>

      <div className="portal-card mt-2 mb-4">
        <div className="row align-items-center g-3">
          <div className="col-lg-6 d-flex align-items-center gap-3">
            <img className="thumb" style={{ width: "4.5rem", height: "4.5rem" }} src={job.image_url} alt="" />
            <div>
              <h1 className="h5 fw-bold mb-1">{job.title}</h1>
              <span className={`badge text-bg-${job.status_style}`}>{job.status_display}</span>
              <span className="small text-secondary ms-1"><i className="bi bi-geo-alt" /> {job.location} &middot; {dateFmt(job.job_date, "j M Y")}</span>
            </div>
          </div>
          <div className="col-lg-4">
            <div className="d-flex justify-content-between small">
              <span>{job.workers_recruited} of {job.workers_required} hired</span>
              <strong className={job.positions_remaining === 0 ? "text-danger" : ""}>{job.positions_remaining === 0 ? "Full" : `${job.positions_remaining} place${pluralize(job.positions_remaining)} left`}</strong>
            </div>
            <div className="progress mt-1" style={{ height: ".6rem" }} role="progressbar" aria-label="Positions filled" aria-valuenow={job.fill_percent} aria-valuemin="0" aria-valuemax="100">
              <div className={`progress-bar ${job.status === "full" ? "bg-danger" : job.status === "almost_full" ? "bg-warning" : "bg-success"}`} style={{ width: `${job.fill_percent}%` }} />
            </div>
          </div>
          <div className="col-lg-2 text-lg-end"><Link className="btn btn-outline-primary btn-sm" to={`/jobs/${job.id}`}>View job post</Link></div>
        </div>
        {job.status === "full" && (
          <div className="alert alert-danger mt-3 mb-0 py-2 small"><i className="bi bi-people-fill" /> All positions are filled, so workers can no longer apply. To hire someone else, reject an accepted worker to free a place.</div>
        )}
      </div>

      <StatusFilter statuses={statuses} status={status} />

      {applications.length === 0 ? (
        <div className="portal-card text-center py-5">
          <i className="bi bi-inbox fs-1 text-secondary" />
          <h2 className="h5 fw-bold mt-2">No applicants {status ? "in this group" : "yet"}</h2>
          <p className="text-secondary mb-0">Workers who apply for this job will appear here.</p>
        </div>
      ) : applications.map((a) => (
        <div className="row-card" key={a.id}>
          <div className="row g-3 align-items-center">
            <div className="col-lg-7 d-flex gap-3">
              {a.worker.photo ? <img className="avatar" src={a.worker.photo} alt="" /> : <span className="avatar">{a.worker.name.slice(0, 1).toUpperCase()}</span>}
              <div>
                <Link className="fw-bold text-navy" to={`/accounts/worker/${a.worker.id}`}>{a.worker.name}</Link>{" "}
                {a.worker.is_verified && <i className="bi bi-patch-check-fill text-primary" title="Verified by KaziFlex" />}
                <span className={`badge text-bg-${a.status_style} ms-1`}>{a.status_display}</span>
                <div className="small text-secondary">
                  <i className="bi bi-geo-alt" /> {a.worker.location} &middot; {a.worker.experience_years} yr{pluralize(a.worker.experience_years)} experience
                  &middot; {a.worker.jobs_completed} job{pluralize(a.worker.jobs_completed)} done
                  {a.worker.average_rating ? <> &middot; <i className="bi bi-star-fill text-warning" /> {floatformat(a.worker.average_rating, 1)}</> : null}
                </div>
                <div className="mt-1">{a.worker.skills.map((s) => <span key={s.id} className="badge text-bg-light border me-1">{s.name}</span>)}</div>
                {a.note && <p className="mb-0 mt-2 small fst-italic">&ldquo;{a.note}&rdquo;</p>}
                <div className="small text-secondary mt-1"><i className="bi bi-telephone" /> {a.worker.phone} &middot; applied {naturaltime(a.applied_at)}</div>
              </div>
            </div>

            <div className="col-lg-5 d-flex flex-wrap gap-2 justify-content-lg-end">
              {a.status === "applied" && <button className="btn btn-outline-primary btn-sm" onClick={() => decide(a, "shortlist")}><i className="bi bi-star me-1" /> Shortlist</button>}
              {a.status !== "accepted" && a.status !== "withdrawn" && (
                job.status === "open" || job.status === "almost_full"
                  ? <button className="btn btn-success btn-sm" onClick={() => decide(a, "accept")}><i className="bi bi-check-lg me-1" /> Accept</button>
                  : <button className="btn btn-success btn-sm" disabled title="No places left or job is not recruiting"><i className="bi bi-check-lg me-1" /> Accept</button>
              )}
              {a.status !== "rejected" && a.status !== "withdrawn" && (
                <button className="btn btn-outline-danger btn-sm" onClick={() => decide(a, "reject")}><i className="bi bi-x-lg me-1" /> {a.status === "accepted" ? "Remove" : "Reject"}</button>
              )}
            </div>
          </div>
        </div>
      ))}
    </>
  );
}
