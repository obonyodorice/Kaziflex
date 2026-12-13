import { Link, useSearchParams } from "react-router-dom";
import { api, errorText } from "../../api.js";
import { useFlash } from "../../flash.jsx";
import { useApi, useTitle } from "../../hooks.js";
import { useAuth } from "../../auth.jsx";
import { dateFmt } from "../../format.js";
import { ErrorNote, JobStatusBadge, Loading, StatusFilter } from "../../components/common.jsx";

export default function EmployerJobs() {
  useTitle("My Jobs and Applicants - KaziFlex");
  const [params] = useSearchParams();
  const status = params.get("status") || "";
  const { flash } = useFlash();
  const { user } = useAuth();
  const { data, error, loading, reload } = useApi("/employer/jobs/", { status });
  if (loading && !data) return <Loading />;
  if (error) return <ErrorNote error={error} />;
  const jobs = data.results;

  const act = async (job, action) => {
    if (action === "cancel" && !window.confirm("Cancel this job? Applicants will be told.")) return;
    try {
      const updated = await api(`/employer/jobs/${job.id}/action/`, { method: "POST", body: { action } });
      flash("success", action === "toggle_recruitment"
        ? (updated.recruitment_closed ? "Applications are now closed." : "Applications are open again.")
        : `Job updated: ${updated.status_display}.`);
    } catch (err) { flash("danger", errorText(err)); }
    reload();
  };

  return (
    <>
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
        <div className="page-head">
          <h1>My Jobs &amp; Applicants</h1>
          <p className="text-secondary mb-0">Manage your job posts and choose your workers.</p>
        </div>
        <Link to="/employer/jobs/new" className="btn btn-accent"><i className="bi bi-plus-lg me-1" /> Post a Job</Link>
      </div>

      <StatusFilter statuses={data.statuses} status={status} />

      <div className="portal-card p-0">
        <div className="table-responsive">
          <table className="table table-hover mb-0">
            <thead className="table-light"><tr>
              <th>Job</th><th>Date</th><th>Status</th><th style={{ minWidth: "10rem" }}>Workers</th><th>Applicants</th><th className="text-end">Actions</th>
            </tr></thead>
            <tbody>
              {jobs.length === 0 && (
                <tr><td colSpan="6" className="text-center py-5 text-secondary">
                  <i className="bi bi-briefcase fs-1 d-block" />No jobs here yet. <Link to="/employer/jobs/new">Post your first job</Link>.</td></tr>
              )}
              {jobs.map((job) => (
                <tr key={job.id} className={job.status === "completed" ? "job-done" : ""}>
                  <td>
                    <div className="d-flex align-items-center gap-2">
                      <img className="thumb" src={job.image_url} alt="" />
                      <div><Link className="fw-bold text-navy" to={`/jobs/${job.id}`}>{job.title}</Link>
                        <div className="small text-secondary">{job.location}{job.recruitment_closed && <> &middot; <span className="text-danger">applications closed</span></>}</div></div>
                    </div>
                  </td>
                  <td className="text-nowrap">{dateFmt(job.job_date, "j M Y")}{job.end_date > job.job_date && <> to {dateFmt(job.end_date, "j M Y")}</>}</td>
                  <td><JobStatusBadge job={job} />
                    {job.moderation !== "approved" && <div><span className="badge text-bg-danger mt-1">{job.moderation_display}</span></div>}</td>
                  <td>
                    <div className="small">{job.workers_recruited} of {job.workers_required} hired</div>
                    <div className="progress mini-progress" role="progressbar" aria-label="Positions filled" aria-valuenow={job.fill_percent} aria-valuemin="0" aria-valuemax="100">
                      <div className={`progress-bar ${job.status === "full" ? "bg-danger" : job.status === "almost_full" ? "bg-warning" : "bg-success"}`} style={{ width: `${job.fill_percent}%` }} />
                    </div>
                  </td>
                  <td>{job.applicant_count}{job.new_count ? <> <span className="badge text-bg-warning">{job.new_count} new</span></> : null}</td>
                  <td className="text-end text-nowrap">
                    {job.status === "draft"
                      ? <Link className="btn btn-primary btn-sm" to={`/employer/jobs/${job.id}/confirm`}>Publish</Link>
                      : <Link className="btn btn-primary btn-sm" to={`/employer/jobs/${job.id}/applicants`}>Applicants</Link>}{" "}
                    {user.one_time && job.workers_recruited > 0 && job.status !== "cancelled" && <><Link className="btn btn-primary btn-sm" to={`/employer/jobs/${job.id}/manage`}>Attendance &amp; pay</Link>{" "}</>}
                    <div className="dropdown d-inline-block">
                      <button className="btn btn-outline-secondary btn-sm dropdown-toggle" type="button" data-bs-toggle="dropdown" data-bs-popper-config='{"strategy":"fixed"}' aria-expanded="false">More</button>
                      <ul className="dropdown-menu dropdown-menu-end shadow border-0">
                        {job.is_editable && <li><Link className="dropdown-item" to={`/employer/jobs/${job.id}/edit`}><i className="bi bi-pencil me-2" />Edit job</Link></li>}
                        {(job.status === "open" || job.status === "almost_full") && (
                          <li><button className="dropdown-item" type="button" onClick={() => act(job, "toggle_recruitment")}><i className="bi bi-door-closed me-2" />{job.recruitment_closed ? "Open applications again" : "Close applications"}</button></li>
                        )}
                        {["open", "almost_full", "full"].includes(job.status) && (
                          <li><button className="dropdown-item" type="button" onClick={() => act(job, "start")}><i className="bi bi-play-circle me-2" />Start job</button></li>
                        )}
                        {job.status === "in_progress" && (
                          <li><button className="dropdown-item" type="button" onClick={() => act(job, "complete")}><i className="bi bi-check2-circle me-2" />Mark as completed</button></li>
                        )}
                        {job.status !== "completed" && job.status !== "cancelled" && (
                          <>
                            <li><hr className="dropdown-divider" /></li>
                            <li><button className="dropdown-item text-danger" type="button" onClick={() => act(job, "cancel")}><i className="bi bi-x-circle me-2" />Cancel job</button></li>
                          </>
                        )}
                      </ul>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
