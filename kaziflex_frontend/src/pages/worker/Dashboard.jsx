import { Link } from "react-router-dom";
import { useAuth } from "../../auth.jsx";
import { useApi, useTitle } from "../../hooks.js";
import { dateFmt, floatformat, intcomma, naturaltime, truncatechars } from "../../format.js";
import JobCard from "../../components/JobCard.jsx";
import ShareFab from "../../components/ShareFab.jsx";
import ShowMore from "../../components/ShowMore.jsx";
import { ApplicationStatus, ErrorNote, JobStatusBadge, Loading, StatCard } from "../../components/common.jsx";

export default function WorkerDashboard() {
  useTitle("My Dashboard - KaziFlex");
  const { user } = useAuth();
  const { data, error, loading } = useApi("/worker/dashboard/");
  if (loading) return <Loading />;
  if (error) return <ErrorNote error={error} />;
  const unread = user.unread_notifications;

  return (
    <>
      <div className="page-head mb-4">
        <h1>Hello, {user.name} <span className="fs-4">👋</span></h1>
        <p className="text-secondary mb-0">Here is what is happening with your jobs.</p>
      </div>

      {data.needs_skills && (
        <div className="alert alert-info d-flex flex-wrap justify-content-between align-items-center gap-2">
          <span><i className="bi bi-lightbulb-fill me-1" /> Choose the work you can do, and we will show you the jobs that fit you best.</span>
          <Link to="/accounts/worker/profile" className="btn btn-primary btn-sm">Complete my profile</Link>
        </div>
      )}

      {!user.is_verified && (
        <div className="alert alert-warning d-flex flex-wrap justify-content-between align-items-center gap-2">
          <span><i className="bi bi-shield-check me-1" /> Get verified: upload a photo of your National ID so employers can trust you.</span>
          <Link to="/accounts/worker/profile" className="btn btn-primary btn-sm">Verify my account</Link>
        </div>
      )}

      <div className="row g-3 mb-4">
        <div className="col-6 col-md-3"><Link className="big-tile accent" to="/jobs"><i className="bi bi-search" />Find Jobs</Link></div>
        <div className="col-6 col-md-3"><Link className="big-tile" to="/worker/jobs"><i className="bi bi-briefcase" />My Jobs</Link></div>
        <div className="col-6 col-md-3"><Link className="big-tile" to="/accounts/notifications"><i className="bi bi-bell" />Notifications{unread ? ` (${unread})` : ""}</Link></div>
        <div className="col-6 col-md-3"><Link className="big-tile" to="/accounts/worker/profile"><i className="bi bi-person-circle" />My Profile</Link></div>
      </div>

      <div className="row g-3 mb-4">
        <div className="col-6 col-lg"><StatCard icon="bi-send" label="Applications" value={data.application_count} tone="primary" /></div>
        <div className="col-6 col-lg"><StatCard icon="bi-hourglass-split" label="Waiting for reply" value={data.pending_count} tone="warning" /></div>
        <div className="col-6 col-lg"><StatCard icon="bi-hammer" label="Active jobs" value={data.active_count} tone="success" /></div>
        <div className="col-6 col-lg"><StatCard icon="bi-check2-circle" label="Completed jobs" value={data.completed_count} tone="secondary" /></div>
        <div className="col-6 col-lg"><StatCard icon="bi-cash-coin" label="Paid to me (KES)" value={intcomma(floatformat(data.total_paid, 0))} tone="primary" /></div>
      </div>

      <div className="row g-4">
        <div className="col-xl-8">

          <div className="portal-card mb-4">
            <div className="d-flex justify-content-between align-items-center mb-2">
              <h2 className="h6 fw-bold mb-0">My active jobs</h2>
              <Link className="small" to="/worker/jobs/active">See all</Link>
            </div>
            {data.active_assignments.length === 0 && <p className="text-secondary mb-0">You have no active jobs yet. When an employer accepts you, the job will appear here.</p>}
            <ShowMore limit={3} noun="jobs">{data.active_assignments.map((a) => (
              <Link key={a.id} to={`/jobs/${a.job.id}`} className="row-card d-flex align-items-center gap-3 text-reset">
                <img className="thumb" src={a.job.image_url} alt="" />
                <div className="flex-grow-1">
                  <strong>{a.job.title}</strong>
                  <div className="small text-secondary"><i className="bi bi-calendar-event" /> {dateFmt(a.job.job_date, "D, j M")} &middot; <i className="bi bi-geo-alt" /> {a.job.location}</div>
                </div>
                <span className="d-flex flex-column align-items-end gap-1">
                  <JobStatusBadge job={a.job} />
                  <ApplicationStatus a={a} />
                </span>
              </Link>
            ))}</ShowMore>
          </div>

          <div className="d-flex justify-content-between align-items-center mb-3">
            <h2 className="h6 fw-bold mb-0">Jobs for you</h2>
            <Link className="small" to="/jobs">See all jobs</Link>
          </div>
          <div className="row g-4">
            {data.recommended_jobs.length === 0
              ? <div className="col-12"><div className="portal-card text-center text-secondary">No new jobs right now. Please check again soon.</div></div>
              : <ShowMore limit={3} row noun="jobs">{data.recommended_jobs.map((job) => <div className="col-12 col-sm-6 col-lg-4" key={job.id}><JobCard job={job} /></div>)}</ShowMore>}
          </div>
        </div>

        <div className="col-xl-4">

          <div className="portal-card mb-4">
            <div className="d-flex justify-content-between align-items-center mb-2">
              <h2 className="h6 fw-bold mb-0">Latest news</h2>
              <Link className="small" to="/accounts/notifications">Open</Link>
            </div>
            {data.notifications.length === 0 && <p className="text-secondary mb-0">Nothing yet. Replies from employers will show here.</p>}
            <ShowMore limit={3} noun="notifications">{data.notifications.map((n) => (
              <div key={n.id} className="py-2 border-bottom">
                <div className={!n.is_read ? "fw-bold" : ""}>{!n.is_read && <><i className="bi bi-circle-fill text-primary" style={{ fontSize: ".5rem" }} />{" "}</>}{n.title}</div>
                <small className="text-secondary">{truncatechars(n.body, 80)} &middot; {naturaltime(n.created_at)}</small>
              </div>
            ))}</ShowMore>
          </div>

          <div className="portal-card">
            <h2 className="h6 fw-bold">My recent applications</h2>
            {data.recent_applications.length === 0 && <p className="text-secondary mb-0">You have not applied for any job yet.</p>}
            <ShowMore limit={3} noun="applications">{data.recent_applications.map((a) => (
              <Link key={a.id} to={`/jobs/${a.job.id}`} className="d-flex justify-content-between align-items-center py-2 text-reset border-bottom">
                <span><strong>{a.job.title}</strong><br /><small className="text-secondary">{a.job.employer.business_name}</small></span>
                <span className={`badge text-bg-${a.status_style}`}>{a.status_display}</span>
              </Link>
            ))}</ShowMore>
          </div>
        </div>
      </div>

      <ShareFab />
    </>
  );
}
