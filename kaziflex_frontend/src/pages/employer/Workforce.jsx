import { Link, useSearchParams } from "react-router-dom";
import { useApi, useTitle } from "../../hooks.js";
import { dateFmt, floatformat, intcomma, pluralize } from "../../format.js";
import { ApplicationStatus, ErrorNote, JobStatusBadge, Loading, StatCard, StatusFilter, StatusPill } from "../../components/common.jsx";
import { PaymentOutcome } from "../../components/MpesaCheckout.jsx";

const kes = (n) => `KES ${intcomma(floatformat(n, 0))}`;

export default function Workforce({ mode }) {
  const payments = mode === "payments";
  useTitle(`${payments ? "Payments" : "My Workforce"} - KaziFlex`);
  const [params] = useSearchParams();
  const status = params.get("status") || "";
  const { data, error, loading } = useApi("/employer/workforce/", { status });
  if (loading && !data) return <Loading />;
  if (error) return <ErrorNote error={error} />;
  const { results: rows, totals, statuses } = data;

  const groups = [];
  rows.forEach((row) => {
    const last = groups[groups.length - 1];
    if (last && last.job.id === row.job.id) last.rows.push(row); else groups.push({ job: row.job, rows: [row] });
  });

  return (
    <>
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
        <div className="page-head">
          <h1>{payments ? "Payments" : "My Workforce"}</h1>
          <p className="text-secondary mb-0">
            {payments ? "What each worker has earned, what you have paid, and what is still owed." : "Everyone you have hired, the job they are on, and how often they turned up."}
          </p>
        </div>
        <Link to="/employer/attendance" className="btn btn-primary"><i className="bi bi-calendar-check me-1" /> Mark attendance</Link>
      </div>

      <ul className="nav nav-pills mb-4 gap-1">
        <li className="nav-item"><Link className={`nav-link ${!payments ? "active" : ""}`} to="/employer/workforce">My Workforce</Link></li>
        <li className="nav-item"><Link className={`nav-link ${payments ? "active" : ""}`} to="/employer/payments">Payments</Link></li>
        <li className="nav-item"><Link className="nav-link" to="/employer/attendance">Attendance</Link></li>
      </ul>

      {payments && (
        <div className="row g-3 mb-4">
          <div className="col-md-4"><StatCard icon="bi-calculator" label="Labour cost so far (KES)" value={intcomma(floatformat(totals.earned, 0))} tone="primary" /></div>
          <div className="col-md-4"><StatCard icon="bi-check2-circle" label="Paid to workers (KES)" value={intcomma(floatformat(totals.paid, 0))} tone="success" /></div>
          <div className="col-md-4"><StatCard icon="bi-hourglass-split" label="Still owed (KES)" value={intcomma(floatformat(totals.balance, 0))} tone="danger" /></div>
        </div>
      )}

      <StatusFilter statuses={statuses} status={status} />

      {groups.length === 0 ? (
        <div className="portal-card text-center py-5">
          <i className="bi bi-people fs-1 text-secondary" />
          <h2 className="h5 fw-bold mt-2">You have not hired anyone yet</h2>
          <p className="text-secondary">Accept applicants on one of your jobs and they will appear here.</p>
          <Link to="/employer/jobs" className="btn btn-primary">Go to my jobs</Link>
        </div>
      ) : groups.map(({ job, rows: group }) => (
        <div className="portal-card p-0 mb-4" key={job.id}>
          <div className="d-flex flex-wrap align-items-center gap-3 p-3 border-bottom">
            <img className="thumb" src={job.image_url} alt="" />
            <div className="flex-grow-1">
              <Link className="fw-bold text-navy" to={`/employer/jobs/${job.id}/applicants`}>{job.title}</Link>
              <div className="small text-secondary">
                <i className="bi bi-calendar-event" /> {dateFmt(job.job_date, "D, j M Y")} &middot; {kes(job.pay_amount)} {job.pay_basis_display} &middot; {job.workers_recruited} worker{pluralize(job.workers_recruited)} hired
              </div>
            </div>
            <JobStatusBadge job={job} />
          </div>

          <div className="table-responsive">
            <table className="table mb-0">
              <thead className="table-light">
                <tr>
                  <th>Worker</th>
                  {payments ? <><th className="text-end">Earned</th><th className="text-end">Paid</th><th className="text-end">Balance</th></> : <><th>Days present</th><th>Rating</th></>}
                  <th className="text-end">Actions</th>
                </tr>
              </thead>
              <tbody>
                {group.map((a) => {
                  const m = a.money;
                  return (
                    <tr key={a.id}>
                      <td>
                        <div className="d-flex align-items-center gap-2">
                          {a.worker.photo ? <img className="avatar avatar-sm" src={a.worker.photo} alt="" /> : <span className="avatar avatar-sm">{a.worker.name.slice(0, 1).toUpperCase()}</span>}
                          <div>
                            <Link className="fw-semibold" to={`/accounts/worker/${a.worker.id}`}>{a.worker.name}</Link>{" "}
                            {a.worker.is_verified && <i className="bi bi-patch-check-fill text-primary" title="Verified" />}
                            <div className="small text-secondary"><i className="bi bi-telephone" /> {a.worker.phone}</div>
                            <div className="mt-1"><ApplicationStatus a={a} /></div>
                            {payments && m.balance > 0 && a.last_payment && <PaymentOutcome payment={a.last_payment} />}
                            {payments && a.payments && a.payments.length > 0 && (
                              <details className="small mt-1">
                                <summary className="text-primary" style={{ cursor: "pointer" }}>Payment history ({a.payments.length})</summary>
                                {a.payments.map((p) => (
                                  <div className="text-secondary" key={p.id}>{dateFmt(p.paid_at, "j M")}: <strong>{kes(p.amount)}</strong> {p.method_display}{p.reference && ` (${p.reference})`}</div>
                                ))}
                              </details>
                            )}
                          </div>
                        </div>
                      </td>

                      {payments ? (
                        <>
                          <td className="text-end">{kes(m.earned)}</td>
                          <td className="text-end">{kes(m.paid)}</td>
                          <td className={`text-end fw-bold ${m.balance > 0 ? "text-danger" : ""}`}>{kes(m.balance)}</td>
                          <td className="text-end">
                            {m.balance > 0 ? <Link className="btn btn-primary btn-sm" to={`/employer/payments/${a.id}/new`}><i className="bi bi-phone me-1" /> {a.pay_status === "pending" ? "Pay worker" : "View payment"}</Link>
                              : m.earned > 0 ? <StatusPill kind="paid" label="Settled" />
                              : <span className="small text-secondary">No attendance yet</span>}
                          </td>
                        </>
                      ) : (
                        <>
                          <td>{m.days_present} day{pluralize(m.days_present)}</td>
                          <td>{a.rated_by_me ? <span className="badge text-bg-success">Rated</span> : job.status === "completed" ? <span className="small text-secondary">Not rated yet</span> : <span className="small text-secondary">After the job</span>}</td>
                          <td className="text-end text-nowrap">
                            <Link className="btn btn-outline-primary btn-sm" to={`/employer/attendance?job=${job.id}`}>Attendance</Link>{" "}
                            {job.status === "completed" && !a.rated_by_me && <Link className="btn btn-accent btn-sm" to={`/employer/applications/${a.id}/rate`}><i className="bi bi-star me-1" /> Rate</Link>}
                          </td>
                        </>
                      )}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      ))}
    </>
  );
}
