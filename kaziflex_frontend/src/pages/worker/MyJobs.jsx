import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api, errorText } from "../../api.js";
import { useFlash } from "../../flash.jsx";
import { useApi, useTitle } from "../../hooks.js";
import { dateFmt, floatformat, intcomma } from "../../format.js";
import { ErrorNote, Loading } from "../../components/common.jsx";

// jobs/worker/my_jobs.html: every application on one page, in tabs (All, Pending, Active, Completed).
// Also used for /worker/jobs/active and /worker/jobs/completed, which just open the matching tab.
export default function WorkerJobs({ tab: tabFromPath }) {
  useTitle("My Jobs - KaziFlex");
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { flash } = useFlash();
  const wanted = params.get("tab") || tabFromPath || "all";
  const { data, error, loading, reload } = useApi("/worker/applications/", { tab: wanted });
  if (loading && !data) return <Loading />;
  if (error) return <ErrorNote error={error} />;
  const { tab, tabs, results: rows } = data;

  const withdraw = async (e, id) => {
    e.preventDefault();
    if (!window.confirm("Withdraw your application?")) return;
    try { await api(`/worker/applications/${id}/withdraw/`, { method: "POST" }); flash("success", "Your application has been withdrawn."); }
    catch (err) { flash("danger", errorText(err)); }
    reload();
  };

  return (
    <>
      <div className="page-head mb-3">
        <h1>My Jobs</h1>
        <p className="text-secondary mb-0">Jobs you applied for, and jobs you are working on.</p>
      </div>

      <ul className="nav nav-pills mb-4 gap-1">
        {tabs.map((t) => (
          <li className="nav-item" key={t.key}>
            <Link className={`nav-link ${tab === t.key ? "active" : ""}`} to={{ search: `?tab=${t.key}` }}>{t.label} <span className="badge text-bg-light ms-1">{t.count}</span></Link>
          </li>
        ))}
      </ul>

      {rows.length === 0 ? (
        <div className="portal-card text-center py-5">
          <i className="bi bi-briefcase fs-1 text-secondary" />
          <h2 className="h5 fw-bold mt-2">Nothing here yet</h2>
          <p className="text-secondary">{tab === "all" ? "You have not applied for any job yet." : "No jobs in this tab."}</p>
          <Link to="/jobs" className="btn btn-primary">Find jobs</Link>
        </div>
      ) : rows.map((a) => (
        <div className="row-card" key={a.id}>
          <div className="d-flex flex-wrap align-items-center gap-3">
            <img className="thumb" src={a.job.image_url} alt="" />
            <div className="flex-grow-1">
              <Link to={`/jobs/${a.job.id}`} className="fw-bold text-navy">{a.job.title}</Link>
              <div className="small text-secondary">{a.job.employer.business_name} &middot; <i className="bi bi-geo-alt" /> {a.job.location} &middot; <i className="bi bi-calendar-event" /> {dateFmt(a.job.job_date, "j M Y")}</div>
              <div className="small text-secondary">KES {intcomma(floatformat(a.job.pay_amount, 0))} {a.job.pay_basis_display}</div>
            </div>
            <div className="text-end">
              <span className={`badge text-bg-${a.status_style}`}>{a.status_display}</span>
              {a.status === "accepted" && <div className="mt-1"><span className={`badge text-bg-${a.job.status_style}`}>Job: {a.job.status_display}</span></div>}
            </div>
          </div>

          {a.money && (
            <div className="fact-grid mt-3">
              <div className="fact"><small>Days worked</small><strong>{a.money.days_present}</strong></div>
              <div className="fact"><small>Earned</small><strong>KES {intcomma(floatformat(a.money.earned, 0))}</strong></div>
              <div className="fact"><small>Paid to you</small><strong>KES {intcomma(floatformat(a.money.paid, 0))}</strong></div>
              <div className="fact"><small>Still owed</small><strong className={a.money.balance > 0 ? "text-danger" : ""}>KES {intcomma(floatformat(a.money.balance, 0))}</strong></div>
            </div>
          )}

          <div className="d-flex flex-wrap gap-2 mt-3">
            <Link className="btn btn-outline-primary btn-sm" to={`/jobs/${a.job.id}`}>View job</Link>
            {a.job.status === "completed" && a.status === "accepted" && !a.rated_by_me && (
              <Link className="btn btn-accent btn-sm" to={`/worker/applications/${a.id}/rate`}><i className="bi bi-star me-1" /> Rate this employer</Link>
            )}
            {a.can_withdraw && <form onSubmit={(e) => withdraw(e, a.id)}><button className="btn btn-outline-danger btn-sm">Withdraw</button></form>}
          </div>
        </div>
      ))}
    </>
  );
}
