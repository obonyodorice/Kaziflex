import { Link } from "react-router-dom";
import { useAuth } from "../../auth.jsx";
import { useApi, useTitle } from "../../hooks.js";
import { dateFmt } from "../../format.js";
import { ErrorNote, JobStatusBadge, Loading } from "../../components/common.jsx";

export default function SimpleHome() {
  useTitle("My Dashboard - KaziFlex");
  const { user } = useAuth();
  const { data, error, loading } = useApi("/employer/jobs/");
  if (loading && !data) return <Loading />;
  if (error) return <ErrorNote error={error} />;

  return (
    <>
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
        <div className="page-head">
          <h1>Hello, {user.shown_name}</h1>
          <p className="text-secondary mb-0">Post a job, choose your workers, then confirm attendance and pay.</p>
        </div>
        <Link to="/employer/jobs/new" className="btn btn-accent">Post a Job</Link>
      </div>

      {data.results.length === 0 && <div className="portal-card text-center text-secondary">You have not posted a job yet.</div>}
      {data.results.map((job) => (
        <div className="row-card d-flex flex-wrap align-items-center gap-3" key={job.id}>
          <div className="flex-grow-1">
            <Link className="fw-bold text-navy" to={`/jobs/${job.id}`}>{job.title}</Link>
            <div className="small text-secondary">{dateFmt(job.job_date, "j M Y")}{job.end_date > job.job_date && <> to {dateFmt(job.end_date, "j M Y")}</>} &middot; {job.workers_recruited} of {job.workers_required} hired</div>
          </div>
          <JobStatusBadge job={job} />
          {job.status === "draft" ? <Link className="btn btn-primary btn-sm" to={`/employer/jobs/${job.id}/confirm`}>Publish</Link>
            : <Link className="btn btn-outline-primary btn-sm" to={`/employer/jobs/${job.id}/applicants`}>Applicants ({job.applicant_count})</Link>}
          {job.workers_recruited > 0 && job.status !== "cancelled" && <Link className="btn btn-primary btn-sm" to={`/employer/jobs/${job.id}/manage`}>Attendance &amp; pay</Link>}
        </div>
      ))}
      {data.results.length > 0 && <Link to="/employer/jobs" className="small">Edit, start, complete or cancel a job</Link>}
    </>
  );
}
