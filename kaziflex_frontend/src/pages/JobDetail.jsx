import { useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { api, errorText } from "../api.js";
import { useAuth } from "../auth.jsx";
import { useFlash } from "../flash.jsx";
import { useApi, useTitle } from "../hooks.js";
import { dateFmt, floatformat, intcomma, truncatechars } from "../format.js";
import JobCard from "../components/JobCard.jsx";
import { Br, ErrorNote, Loading } from "../components/common.jsx";

export default function JobDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const { flash } = useFlash();
  const { pathname } = useLocation();
  const { data: job, error, loading, reload } = useApi(`/jobs/${id}/`);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  useTitle(job ? `${job.title} - KaziFlex` : "KaziFlex");

  const act = async (call, ok) => {
    setBusy(true);
    try { await call(); flash("success", ok); setNote(""); await reload(); }
    catch (err) { flash("danger", errorText(err)); }
    setBusy(false);
  };
  const apply = (e) => { e.preventDefault(); act(() => api(`/jobs/${id}/apply/`, { method: "POST", body: { note } }), "Application sent! The employer will reply through your notifications."); };
  const withdraw = (e) => { e.preventDefault(); if (window.confirm("Withdraw your application?")) act(() => api(`/worker/applications/${job.my_application.id}/withdraw/`, { method: "POST" }), "Your application has been withdrawn."); };

  let body;
  if (loading && !job) body = <Loading />;
  else if (error) body = <ErrorNote error={error.status === 404 ? new Error("This job was not found, or it is no longer available.") : error} />;
  else {
    const isOwner = job.is_owner;
    const mine = job.my_application;
    const remaining = job.positions_remaining;
    const rating = job.employer.average_rating;
    body = (
      <>
        <Link to={isOwner ? "/employer/jobs" : "/jobs"} className="small"><i className="bi bi-arrow-left" /> Back to {isOwner ? "my jobs" : "all jobs"}</Link>

        {job.moderation !== "approved" && isOwner && (
          <div className="alert alert-warning mt-3"><i className="bi bi-exclamation-triangle-fill me-1" />
            This job is <strong>{job.moderation_display.toLowerCase()}</strong> and is hidden from workers. {job.admin_note}</div>
        )}
        {job.status === "draft" && isOwner && (
          <div className="alert alert-info mt-3">This job is a draft. Workers cannot see it yet.{" "}
            <Link to={`/employer/jobs/${job.id}/confirm`} className="fw-semibold">Review the posting fee and publish it</Link>.</div>
        )}

        <div className="row g-4 mt-1">

          <div className="col-lg-8">
            <img className="job-hero-img mb-4" src={job.image_url} alt={job.title} />

            <div className="d-flex flex-wrap align-items-center gap-2 mb-2">
              <span className={`badge text-bg-${job.status_style}`}>{job.status_display}</span>
              <span className="badge text-bg-light border"><i className={`bi ${job.category.icon}`} /> {job.category.name}</span>
            </div>
            <h1 className="fw-bold text-navy mb-1">{job.title}</h1>
            <p className="text-secondary"><i className="bi bi-geo-alt" /> {job.location}</p>

            <div className="fact-grid my-4">
              <div className="fact"><small>Pay</small><strong>KES {intcomma(floatformat(job.pay_amount, 0))}</strong> {job.pay_basis_display}</div>
              <div className="fact"><small>Job date</small><strong>{dateFmt(job.job_date, "D, j M Y")}{job.end_date && job.end_date !== job.job_date && <> to {dateFmt(job.end_date, "D, j M Y")} ({job.work_days_display})</>}</strong></div>
              {job.pay_schedule && <div className="fact"><small>Workers are paid</small><strong>{job.pay_schedule_display}</strong></div>}
              <div className="fact"><small>Working hours</small><strong>{job.working_hours}</strong></div>
              <div className="fact"><small>Apply before</small><strong>{dateFmt(job.application_deadline, "j M Y")}</strong></div>
            </div>

            <div className="portal-card mb-4">
              <h2 className="h6 fw-bold">About this job</h2>
              <p className="mb-0"><Br text={job.description} /></p>
              {job.requirements && (<><h2 className="h6 fw-bold mt-4">Skills and requirements</h2><p className="mb-0"><Br text={job.requirements} /></p></>)}
            </div>

            <div className="portal-card">
              <h2 className="h6 fw-bold">About the employer</h2>
              <div className="d-flex align-items-center gap-3">
                {job.employer.logo ? <img className="avatar" src={job.employer.logo} alt={job.employer.business_name} />
                  : <span className="avatar">{job.employer.business_name.slice(0, 1).toUpperCase()}</span>}
                <div>
                  <strong>{job.employer.business_name}</strong>{" "}
                  {job.employer.is_verified && <i className="bi bi-patch-check-fill text-primary" title="Verified employer" />}
                  <div className="text-secondary small"><i className="bi bi-geo-alt" /> {job.employer.location}</div>
                  {rating ? <div className="small"><i className="bi bi-star-fill text-warning" /> {floatformat(rating, 1)} from workers</div> : null}
                </div>
              </div>
              {job.employer.description && <p className="mt-3 mb-0 text-secondary">{truncatechars(job.employer.description, 240)}</p>}
            </div>
          </div>

          <div className="col-lg-4">
            <div className="portal-card mb-4">
              <h2 className="h6 fw-bold">Positions</h2>
              <div className="d-flex justify-content-between">
                <span>{job.workers_recruited} of {job.workers_required} hired</span>
                <strong className={remaining === 0 ? "text-danger" : ""}>{remaining === 0 ? "Full" : `${remaining} left`}</strong>
              </div>
              <div className="progress mt-2" style={{ height: ".6rem" }} role="progressbar" aria-label="Positions filled" aria-valuenow={job.fill_percent} aria-valuemin="0" aria-valuemax="100">
                <div className={`progress-bar ${job.status === "full" ? "bg-danger" : job.status === "almost_full" ? "bg-warning" : "bg-success"}`} style={{ width: `${job.fill_percent}%` }} />
              </div>
            </div>

            <div className="apply-box mb-4">
              {!user ? (
                <>
                  <h2 className="h5 fw-bold">Want this job?</h2>
                  <p className="text-secondary">Log in or create a free account to apply.</p>
                  <Link className="btn btn-primary w-100 mb-2" to={`/accounts/login?next=${encodeURIComponent(pathname)}`}>Log in to apply</Link>
                  <Link className="btn btn-outline-primary w-100" to="/accounts/join/worker">Create a free account</Link>
                </>
              ) : user.is_worker ? (
                mine ? (
                  <>
                    <h2 className="h5 fw-bold">Your application</h2>
                    <span className={`badge text-bg-${mine.status_style} fs-6 mb-2`}>{mine.status_display}</span>
                    {mine.status === "accepted" ? <p className="mb-2"><i className="bi bi-check-circle-fill text-success" /> You have been selected. Please be there on <strong>{dateFmt(job.job_date, "j M")}</strong>, {job.working_hours}.</p>
                      : mine.status === "shortlisted" ? <p className="mb-2">The employer has shortlisted you. You will be notified of the final decision.</p>
                      : mine.status === "rejected" ? <p className="mb-2">You were not selected for this job. Keep looking, there are more jobs waiting.</p>
                      : mine.status === "withdrawn" ? <p className="mb-2">You withdrew your application.</p>
                      : <p className="mb-2">The employer has received your application and will reply in your notifications.</p>}
                    {mine.can_withdraw && <form onSubmit={withdraw}><button className="btn btn-outline-danger btn-sm" disabled={busy}>Withdraw application</button></form>}
                  </>
                ) : job.can_apply ? (
                  <>
                    <h2 className="h5 fw-bold">Apply for this job</h2>
                    <p className="text-secondary small">Free to apply. The employer will see your profile.</p>
                    <form onSubmit={apply} className="kf-form">
                      <label htmlFor="id_note" className="form-label">Short message to the employer (optional)</label>
                      <textarea name="note" rows="2" maxLength="300" placeholder="e.g. I have 2 years' experience in warehouse work." id="id_note" value={note} onChange={(e) => setNote(e.target.value)} />
                      <button className="btn btn-primary btn-lg w-100 mt-3" type="submit" disabled={busy}><i className="bi bi-send me-1" /> Apply Now</button>
                    </form>
                  </>
                ) : (
                  <>
                    <h2 className="h5 fw-bold">Applications closed</h2>
                    <p className="mb-0 text-secondary">
                      {job.status === "full" ? "All positions for this job have been filled."
                        : job.recruitment_closed ? "The employer has stopped taking applications."
                        : ["in_progress", "completed", "cancelled"].includes(job.status) ? `This job is ${job.status_display.toLowerCase()}.`
                        : "The application deadline has passed."}
                    </p>
                    <Link to="/jobs" className="btn btn-primary w-100 mt-3">Find other jobs</Link>
                  </>
                )
              ) : isOwner ? (
                <>
                  <h2 className="h5 fw-bold">Manage this job</h2>
                  <Link className="btn btn-primary w-100 mb-2" to={`/employer/jobs/${job.id}/applicants`}><i className="bi bi-people me-1" /> View applicants</Link>
                  {job.is_editable && <Link className="btn btn-outline-primary w-100" to={`/employer/jobs/${job.id}/edit`}><i className="bi bi-pencil me-1" /> Edit job</Link>}
                </>
              ) : (
                <>
                  <h2 className="h5 fw-bold">Viewing as {user.role_display.toLowerCase()}</h2>
                  <p className="text-secondary mb-0">Only workers can apply for jobs.</p>
                </>
              )}
            </div>

            <p className="small text-secondary"><i className="bi bi-flag" />{" "}
              {user ? <>Something wrong with this job? <Link to="/support/complaint">Report a problem</Link>.</> : "Posted by a KaziFlex employer."}</p>
          </div>
        </div>

        {job.similar_jobs.length > 0 && (
          <>
            <h2 className="h5 fw-bold text-navy mt-5 mb-3">More {job.category.name.toLowerCase()} jobs</h2>
            <div className="row g-4">{job.similar_jobs.map((j) => <div className="col-12 col-xl-6" key={j.id}><JobCard job={j} /></div>)}</div>
          </>
        )}
      </>
    );
  }
  return user ? body : <div className="container py-4">{body}</div>;
}
