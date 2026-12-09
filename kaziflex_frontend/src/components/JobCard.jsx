import { Link } from "react-router-dom";
import { dateFmt, intcomma, floatformat, pluralize, truncatechars } from "../format.js";

// includes/job_card.html: photo on the left, details on the right (the CSS does the layout).
// `job` is one item from the API (/api/jobs/, /api/home/, /api/worker/dashboard/).
export default function JobCard({ job }) {
  const url = `/jobs/${job.id}`;
  const full = job.positions_remaining === 0;
  return (
    <div className="job-card-wrap">
      <article className="job-card">
        <Link to={url} className="job-card-img">
          <img src={job.image_url} alt={job.title} loading="lazy" />
          <span className={`badge text-bg-${job.status_style} job-status`}>{job.status_display}</span>
          <span className="job-cat"><i className={`bi ${job.category.icon}`} /> {job.category.name}</span>
        </Link>

        <div className="job-card-body">
          <h3 className="job-title"><Link to={url}>{job.title}</Link></h3>
          <div className="job-employer">
            {job.employer.business_name}
            {job.employer.is_verified && <> <i className="bi bi-patch-check-fill text-primary" title="Verified employer" /></>}
          </div>
          <p className="job-desc">{truncatechars(job.description, 90)}</p>

          <ul className="job-meta">
            <li><i className="bi bi-geo-alt" />{job.location}</li>
            <li><i className="bi bi-calendar-event" />{dateFmt(job.job_date, "D, j M Y")}</li>
            <li><i className="bi bi-clock" />{job.working_hours}</li>
          </ul>

          <div className="job-pay">KES {intcomma(floatformat(job.pay_amount, 0))} <span>{job.pay_basis_display}</span></div>

          <div className="job-capacity">
            <div className="d-flex justify-content-between">
              <span>{job.workers_recruited} of {job.workers_required} workers hired</span>
              <strong className={full ? "text-danger" : ""}>
                {full ? "Full" : <>{job.positions_remaining} place{pluralize(job.positions_remaining)} left</>}
              </strong>
            </div>
            <div className="progress" role="progressbar" aria-label="Positions filled" aria-valuenow={job.fill_percent} aria-valuemin="0" aria-valuemax="100">
              <div className={`progress-bar ${job.status === "full" ? "bg-danger" : job.status === "almost_full" ? "bg-warning" : "bg-success"}`} style={{ width: `${job.fill_percent}%` }} />
            </div>

            {job.my_status ? (
              <Link to={url} className="btn btn-outline-primary w-100">
                {job.my_status === "accepted" ? <><i className="bi bi-check-circle-fill text-success me-1" /> You got this job</>
                  : job.my_status === "shortlisted" ? <><i className="bi bi-star-fill text-warning me-1" /> Shortlisted</>
                  : job.my_status === "rejected" ? "Not selected"
                  : job.my_status === "withdrawn" ? "Withdrawn"
                  : <><i className="bi bi-hourglass-split me-1" /> Applied</>}
              </Link>
            ) : job.status === "full" ? (
              <Link to={url} className="btn btn-secondary w-100 disabled" aria-disabled="true">Positions filled</Link>
            ) : (
              <Link to={url} className="btn btn-primary w-100">View Details</Link>
            )}
          </div>
        </div>
      </article>
    </div>
  );
}
