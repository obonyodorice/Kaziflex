import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api, errorText } from "../../api.js";
import { useFlash } from "../../flash.jsx";
import { useApi, useTitle } from "../../hooks.js";
import { dateFmt, floatformat, intcomma } from "../../format.js";
import { today } from "../../format.js";
import { ApplicationStatus, ErrorNote, JobStatusBadge, Loading } from "../../components/common.jsx";

function MarkRow({ a, job, onSaved }) {
  const { flash } = useFlash();
  const [date, setDate] = useState(today());
  const [hours, setHours] = useState("");
  const hourly = job.pay_basis === "hourly";
  const marked = a.attendance?.find((r) => r.date === date);

  const save = async (present) => {
    try {
      await api(`/employer/applications/${a.id}/attendance/`, { method: "POST", body: { date, present, hours: hours === "" ? null : hours } });
      flash("success", `Attendance saved for ${a.worker.name}.`);
      onSaved();
    } catch (err) {
      const d = err.data;
      flash("danger", d && !d.detail ? Object.values(d).flat().join(" ") : errorText(err));
    }
  };

  return (
    <div className="row-card">
      <div className="row g-3 align-items-center">
        <div className="col-lg-4 d-flex align-items-center gap-2">
          {a.worker.photo ? <img className="avatar avatar-sm" src={a.worker.photo} alt="" /> : <span className="avatar avatar-sm">{a.worker.name.slice(0, 1).toUpperCase()}</span>}
          <div>
            <Link className="fw-semibold" to={`/accounts/worker/${a.worker.id}`}>{a.worker.name}</Link>
            <div className="small text-secondary"><i className="bi bi-telephone" /> {a.worker.phone}</div>
            <div className="mt-1"><ApplicationStatus a={a} /></div>
          </div>
        </div>

        <div className="col-lg-8">
          <form className="kf-form" onSubmit={(e) => e.preventDefault()}>
            <div className="row g-2 align-items-end">
              <div className="col-sm-4">
                <label htmlFor={`id_date_${a.id}`} className="form-label small mb-1">Date</label>
                <input type="date" name="date" id={`id_date_${a.id}`} value={date} onChange={(e) => setDate(e.target.value)} />
              </div>
              {hourly && (
                <div className="col-sm-3">
                  <label htmlFor={`id_hours_${a.id}`} className="form-label small mb-1">Hours</label>
                  <input type="number" name="hours" step="0.1" id={`id_hours_${a.id}`} value={hours} onChange={(e) => setHours(e.target.value)} />
                </div>
              )}
              <div className="col d-flex gap-2">
                <button type="button" className={`btn flex-fill ${marked?.present === true ? "btn-success" : "btn-outline-success"}`} onClick={() => save(true)}><i className="bi bi-check-lg me-1" /> {marked?.present === true ? "Marked present" : "Present"}</button>
                <button type="button" className={`btn flex-fill ${marked?.present === false ? "btn-danger" : "btn-outline-danger"}`} onClick={() => save(false)}><i className="bi bi-x-lg me-1" /> {marked?.present === false ? "Marked absent" : "Absent"}</button>
              </div>
            </div>
          </form>
        </div>
      </div>

      {a.attendance && a.attendance.length > 0 && (
        <div className="mt-3 d-flex flex-wrap gap-1 align-items-center">
          <small className="text-secondary me-1">Recent:</small>
          {a.attendance.map((r) => (
            <span key={r.id} className={`pill ${r.present ? "pill-new" : "pill-danger"}`}>
              {dateFmt(r.date, "j M")} &middot; {r.present ? <><i className="bi bi-check-circle-fill" /> Present{r.hours ? ` ${r.hours}h` : ""}</> : <><i className="bi bi-x-circle-fill" /> Absent</>}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

export default function Attendance() {
  useTitle("Attendance - KaziFlex");
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { data, error, loading, reload } = useApi("/employer/attendance/", { job: params.get("job") || "" });
  if (loading && !data) return <Loading />;
  if (error) return <ErrorNote error={error} />;
  const { jobs, job, results: rows } = data;

  return (
    <>
      <div className="page-head mb-3">
        <h1>Attendance</h1>
        <p className="text-secondary mb-0">Mark who turned up. This is used to work out what each worker has earned.</p>
      </div>

      <ul className="nav nav-pills mb-4 gap-1">
        <li className="nav-item"><Link className="nav-link" to="/employer/workforce">My Workforce</Link></li>
        <li className="nav-item"><Link className="nav-link" to="/employer/payments">Payments</Link></li>
        <li className="nav-item"><Link className="nav-link active" to="/employer/attendance">Attendance</Link></li>
      </ul>

      {jobs.length === 0 ? (
        <div className="portal-card text-center py-5">
          <i className="bi bi-calendar-x fs-1 text-secondary" />
          <h2 className="h5 fw-bold mt-2">No jobs to mark yet</h2>
          <p className="text-secondary">Attendance can be marked once you have accepted at least one worker on a published job.</p>
          <Link to="/employer/jobs" className="btn btn-primary">Go to my jobs</Link>
        </div>
      ) : (
        <>
          <form method="get" className="portal-card kf-form mb-4" onSubmit={(e) => e.preventDefault()}>
            <label htmlFor="job-select" className="form-label">Choose a job</label>
            <select id="job-select" name="job" value={job ? job.id : ""} onChange={(e) => navigate(`/employer/attendance?job=${e.target.value}`)}>
              {jobs.map((j) => <option key={j.id} value={j.id}>{j.title} &middot; {dateFmt(j.job_date, "j M Y")} ({j.status_display})</option>)}
            </select>
          </form>

          {job && (
            <>
              <div className="d-flex flex-wrap align-items-center gap-3 mb-3">
                <img className="thumb" src={job.image_url} alt="" />
                <div>
                  <h2 className="h5 fw-bold mb-1">{job.title}</h2>
                  <div className="mb-1"><JobStatusBadge job={job} /></div>
                  <span className="small text-secondary"><i className="bi bi-calendar-event" /> From {dateFmt(job.job_date, "j M Y")} &middot; KES {intcomma(floatformat(job.pay_amount, 0))} {job.pay_basis_display}</span>
                </div>
              </div>
              {job.pay_basis === "hourly" && (
                <div className="alert alert-info py-2 small"><i className="bi bi-clock" /> This job is paid <strong>per hour</strong>, so enter the hours each worker worked.</div>
              )}
              {rows.length === 0
                ? <div className="portal-card text-center text-secondary">No accepted workers on this job yet.</div>
                : rows.map((a) => <MarkRow key={a.id} a={a} job={job} onSaved={reload} />)}
            </>
          )}
        </>
      )}
    </>
  );
}
