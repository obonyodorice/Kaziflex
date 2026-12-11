import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, errorText } from "../../api.js";
import { useFlash } from "../../flash.jsx";
import { useApi, useTitle } from "../../hooks.js";
import { dateFmt, floatformat, intcomma, truncatechars } from "../../format.js";
import { ErrorNote, Loading } from "../../components/common.jsx";
import MpesaCheckout, { isMpesaPending } from "../../components/MpesaCheckout.jsx";

export default function ConfirmJob() {
  useTitle("Confirm and publish - KaziFlex");
  const { id } = useParams();
  const navigate = useNavigate();
  const { flash } = useFlash();
  const { data: job, error: jobError } = useApi(`/employer/jobs/${id}/`);
  const { data: quote, error: quoteError } = useApi(`/employer/jobs/${id}/fee/`);
  const [busy, setBusy] = useState(false);

  if (jobError || quoteError) return <ErrorNote error={quoteError && quoteError.status === 404 ? new Error("This job is already published.") : jobError || quoteError} />;
  if (!job || !quote) return <Loading />;
  const draft = job.status === "draft";
  const canPay = quote.amount > 0 && quote.fee_status !== "paid" && (draft || quote.fee_status === "due");
  const paymentConfirmed = (payment) => {
    const receipt = payment.receipt ? ` M-Pesa receipt ${payment.receipt}.` : "";
    flash("success", draft ? `Payment confirmed. '${job.title}' is now live.${receipt}` : `Posting fee paid.${receipt}`);
    navigate("/employer/jobs");
  };

  const publish = async (e) => {
    e.preventDefault(); setBusy(true);
    try {
      await api(`/employer/jobs/${id}/publish/`, { method: "POST" });
      flash("success", `'${job.title}' is now live. Workers can see it and apply.`);
      navigate("/employer/jobs");
    } catch (err) { flash("danger", errorText(err)); setBusy(false); }
  };

  return (
    <>
      <div className="page-head mb-4">
        <h1>{draft ? "Confirm and publish" : "Posting fee"}</h1>
        <p className="text-secondary mb-0">{draft && canPay ? "Your job will go live as soon as M-Pesa confirms the posting fee." : "Review the job and its posting fee."}</p>
      </div>

      <div className="row g-4">
        <div className="col-lg-7">
          <div className="portal-card">
            <div className="d-flex gap-3 mb-3">
              <img className="thumb" style={{ width: "5rem", height: "5rem" }} src={job.image_url} alt="" />
              <div>
                <h2 className="h5 fw-bold mb-1">{job.title}</h2>
                <span className="badge text-bg-light border"><i className={`bi ${job.category.icon}`} /> {job.category.name}</span>
              </div>
            </div>
            <div className="fact-grid">
              <div className="fact"><small>Location</small><strong>{job.location}</strong></div>
              <div className="fact"><small>Job date</small><strong>{dateFmt(job.job_date, "D, j M Y")}</strong></div>
              <div className="fact"><small>Apply before</small><strong>{dateFmt(job.application_deadline, "j M Y")}</strong></div>
              <div className="fact"><small>Hours</small><strong>{job.working_hours}</strong></div>
              <div className="fact"><small>Workers needed</small><strong>{job.workers_required}</strong></div>
              <div className="fact"><small>Worker pay</small><strong>KES {intcomma(floatformat(job.pay_amount, 0))}</strong> {job.pay_basis_display}</div>
            </div>
            <p className="mt-3 mb-0 text-secondary">{truncatechars(job.description, 220)}</p>
            {draft && !isMpesaPending(quote.payment) && <Link to={`/employer/jobs/${job.id}/edit`} className="btn btn-outline-primary btn-sm mt-3"><i className="bi bi-pencil me-1" /> Edit this job</Link>}
          </div>
        </div>

        <div className="col-lg-5">
          <div className="apply-box">
            <h2 className="h5 fw-bold">KaziFlex posting fee</h2>
            <div className="display-5 fw-bold text-navy my-2">{quote.amount === 0 ? "Free" : `KES ${intcomma(floatformat(quote.amount, 0))}`}</div>
            <p className="text-secondary">{quote.explanation}</p>

            {quote.reason === "standard" && quote.tier && <p className="small text-secondary">Fee band: {quote.tier}.</p>}
            <p className="small text-secondary"><i className="bi bi-info-circle" /> The fee is separate from the workers' wages. You pay your workers directly.</p>

            {canPay && <MpesaCheckout key={job.id} path={`/employer/jobs/${job.id}/payment/`}
              initialPayment={quote.payment} onPaid={paymentConfirmed} />}
            {draft && quote.amount === 0 && (
              <form onSubmit={publish}>
                <button type="submit" className="btn btn-primary btn-lg w-100" disabled={busy}><i className="bi bi-rocket-takeoff me-1" /> Confirm and publish job</button>
              </form>
            )}
            {quote.fee_status === "paid" && quote.payment?.receipt && <p className="small mb-0">M-Pesa receipt <strong>{quote.payment.receipt}</strong></p>}
            <Link to="/employer/jobs" className="btn btn-link w-100 mt-1">Back to my jobs</Link>
          </div>
        </div>
      </div>
    </>
  );
}
