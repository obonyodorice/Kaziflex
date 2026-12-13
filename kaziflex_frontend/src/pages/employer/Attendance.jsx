import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api, errorText } from "../../api.js";
import { useFlash } from "../../flash.jsx";
import { useApi, useTitle } from "../../hooks.js";
import { dateFmt, floatformat, intcomma } from "../../format.js";
import { today } from "../../format.js";
import { ApplicationStatus, ErrorNote, JobStatusBadge, Loading } from "../../components/common.jsx";

function useMark(a, onSaved) {
  const { flash } = useFlash();
  return async (date, present, hours) => {
    try {
      await api(`/employer/applications/${a.id}/attendance/`, { method: "POST", body: { date, present, hours: hours === "" ? null : hours } });
      flash("success", `Attendance saved for ${a.worker.name}.`);
      onSaved();
    } catch (err) {
      const d = err.data;
      flash("danger", d && !d.detail ? Object.values(d).flat().join(" ") : errorText(err));
    }
  };
}

function WorkerHead({ a }) {
  return (
    <div className="d-flex align-items-center gap-2">
          {a.worker.photo ? <img className="avatar avatar-sm" src={a.worker.photo} alt="" /> : <span className="avatar avatar-sm">{a.worker.name.slice(0, 1).toUpperCase()}</span>}
          <div>
            <Link className="fw-semibold" to={`/accounts/worker/${a.worker.id}`}>{a.worker.name}</Link>
            <div className="small text-secondary"><i className="bi bi-telephone" /> {a.worker.phone}</div>
            <div className="mt-1"><ApplicationStatus a={a} /></div>
          </div>
    </div>
  );
}

// The job date, then each scheduled day up to the last work day.
function scheduledDates(job) {
  const dates = [job.job_date];
  for (const d = new Date(`${job.job_date}T00:00:00Z`); ;) {
    d.setUTCDate(d.getUTCDate() + 1);
    const iso = d.toISOString().slice(0, 10);
    if (iso > job.end_date) return dates;
    const weekday = d.getUTCDay() || 7; // Monday is 1, Sunday is 7
    if (weekday <= job.work_days) dates.push(iso);
  }
}

function MultiDayRow({ a, job, onSaved }) {
  const save = useMark(a, onSaved);
  const [hours, setHours] = useState({});
  const [extra, setExtra] = useState([]);
  const records = Object.fromEntries((a.attendance || []).map((r) => [r.date, r]));
  const dates = [...new Set([...scheduledDates(job), ...Object.keys(records), ...extra])].sort();
  const unmarked = dates.filter((d) => d <= today() && !records[d]).length;

  return (
    <div className="row-card">
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
        <WorkerHead a={a} />
        {unmarked > 0 && <span className="badge text-bg-warning">{unmarked} day{unmarked > 1 ? "s" : ""} not marked (not counted in pay)</span>}
      </div>
      <div className="kf-form" style={{ maxHeight: 340, overflowY: "auto" }}>
        {dates.map((date) => {
          const r = records[date];
          const future = date > today();
          const value = hours[date] ?? r?.hours ?? "";
          return (
            <div key={date} className={`d-flex flex-wrap align-items-center gap-2 p-2 border-bottom ${!r && !future ? "bg-warning-subtle" : ""}`}>
              <strong className="small" style={{ minWidth: 110 }}>{dateFmt(date, "D, j M")}</strong>
              <span className="small text-secondary flex-grow-1">{r ? (r.present ? "Present" : "Absent") : future ? "Unmarked (upcoming)" : "Unmarked"}</span>
              {job.pay_basis === "hourly" && <input type="number" step="0.1" placeholder="Hours" aria-label={`Hours on ${date}`} style={{ width: 90 }} disabled={future} value={value} onChange={(e) => setHours({ ...hours, [date]: e.target.value })} />}
              <button type="button" disabled={future} className={`btn btn-sm ${r?.present === true ? "btn-success" : "btn-outline-success"}`} onClick={() => save(date, true, value)}>Present</button>
              <button type="button" disabled={future} className={`btn btn-sm ${r?.present === false ? "btn-danger" : "btn-outline-danger"}`} onClick={() => save(date, false, value)}>Absent</button>
            </div>
          );
        })}
      </div>
      <label className="small text-secondary mt-2">Worked on another day? <input type="date" min={job.job_date} max={today()} onChange={(e) => e.target.value >= job.job_date && e.target.value <= today() && setExtra([...extra, e.target.value])} /></label>
    </div>
  );
}

export function MarkRow(props) {
  return props.job.end_date > props.job.job_date ? <MultiDayRow {...props} /> : <SingleDayRow {...props} />;
}

function SingleDayRow({ a, job, onSaved }) {
  const mark = useMark(a, onSaved);
  const [date, setDate] = useState(today());
  const [hours, setHours] = useState("");
  const hourly = job.pay_basis === "hourly";
  const marked = a.attendance?.find((r) => r.date === date);
  const save = (present) => mark(date, present, hours);

  return (
    <div className="row-card">
      <div className="row g-3 align-items-center">
        <div className="col-lg-4"><WorkerHead a={a} /></div>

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
          {a.attendance.slice(0, 7).map((r) => (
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
