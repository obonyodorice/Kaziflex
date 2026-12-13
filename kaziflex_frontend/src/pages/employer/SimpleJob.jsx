import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useApi, useTitle } from "../../hooks.js";
import { dateFmt, floatformat, intcomma } from "../../format.js";
import { ErrorNote, JobStatusBadge, Loading } from "../../components/common.jsx";
import MpesaCheckout, { PaymentOutcome } from "../../components/MpesaCheckout.jsx";
import { MarkRow } from "./Attendance.jsx";

const kes = (n) => `KES ${intcomma(floatformat(n, 0))}`;

// Uses the same wage-payment endpoint and M-Pesa panel as the individual payment page.
function Pay({ a, jobId, onPaid }) {
  const { money, last_payment: last } = a;
  const resume = money.balance > 0 && last && (last.outcome === "pending" || last.payout_status === "failed") ? last : null;
  const [open, setOpen] = useState(false);
  const [amount, setAmount] = useState(null);
  const whole = Math.floor(money.balance);
  const value = amount ?? String(whole);

  return (
    <div className="mb-4 px-2">
      <div className="small mb-2">Earned <strong>{kes(money.earned)}</strong> &middot; Paid <strong>{kes(money.paid)}</strong> &middot; Owed <strong>{kes(money.balance)}</strong></div>
      {money.balance > 0 && last && <PaymentOutcome payment={last} />}
      {whole >= 1 && !open && !resume && <button type="button" className="btn btn-primary btn-sm mt-2" onClick={() => setOpen(true)}>Pay {a.worker.name}</button>}
      {(resume || (open && whole >= 1)) && (
        <div className="pay-panel mt-2">
          <MpesaCheckout key={`${resume?.id || "new"}-${money.paid}`} path={`/employer/applications/${a.id}/wage-payment/`} initialPayment={resume}
            body={{ amount: value }} wages={{ workerName: a.worker.name }} onPaid={() => { setOpen(false); setAmount(null); onPaid(); }}>
            <label htmlFor={`wage_${a.id}`} className="form-label fw-semibold">Amount to pay (KES)</label>
            <input id={`wage_${a.id}`} className="form-control mb-3" type="number" min="1" max={whole} step="1" required value={value} onChange={(e) => setAmount(e.target.value)} />
          </MpesaCheckout>
        </div>
      )}
      {money.balance > 0 && <div className="mt-2"><Link className="small" to={`/employer/payments/${a.id}/new?job=${jobId}`}>Paid in cash? Record it</Link></div>}
    </div>
  );
}

export default function SimpleJob() {
  useTitle("Attendance and pay - KaziFlex");
  const { id } = useParams();
  const { data, error, loading, reload } = useApi("/employer/attendance/", { job: id });
  if (loading && !data) return <Loading />;
  if (error) return <ErrorNote error={error} />;
  // The endpoint falls back to another job when this one has no hired workers.
  const job = data.job && String(data.job.id) === id ? data.job : null;

  return (
    <>
      <Link to="/employer/dashboard" className="small">Back to dashboard</Link>
      {!job ? <div className="portal-card text-center text-secondary mt-3">Accept a worker on this job first.</div> : (
        <>
          <div className="page-head my-3">
            <h1>{job.title}</h1>
            <p className="text-secondary mb-1">Starts {dateFmt(job.job_date, "j M Y")} &middot; {kes(job.pay_amount)} {job.pay_basis_display}</p>
            <JobStatusBadge job={job} />
          </div>
          {data.results.map((a) => (
            <div key={a.id}>
              <MarkRow a={a} job={job} onSaved={reload} />
              <Pay a={a} jobId={job.id} onPaid={reload} />
              {job.status === "completed" && !a.rated_by_me && <Link className="btn btn-accent btn-sm mb-3" to={`/employer/applications/${a.id}/rate`}>Rate {a.worker.name}</Link>}
            </div>
          ))}
          <Link to="/employer/payments" className="small">Payment history</Link>
        </>
      )}
    </>
  );
}
