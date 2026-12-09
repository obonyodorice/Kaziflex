import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, errorText } from "../../api.js";
import { useFlash } from "../../flash.jsx";
import { useApi, useTitle } from "../../hooks.js";
import { dateFmt, floatformat, intcomma, truncatechars } from "../../format.js";
import { ErrorNote, Loading } from "../../components/common.jsx";

// jobs/employer/confirm_job.html: step 2 of posting a job. The fee is shown BEFORE the job goes live.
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
        <h1>Confirm and publish</h1>
        <p className="text-secondary mb-0">Check your job and the posting fee. The job only goes live when you confirm.</p>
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
            <Link to={`/employer/jobs/${job.id}/edit`} className="btn btn-outline-primary btn-sm mt-3"><i className="bi bi-pencil me-1" /> Edit this job</Link>
          </div>
        </div>

        <div className="col-lg-5">
          <div className="apply-box">
            <h2 className="h5 fw-bold">KaziFlex posting fee</h2>
            <div className="display-5 fw-bold text-navy my-2">{quote.amount === 0 ? "Free" : `KES ${intcomma(floatformat(quote.amount, 0))}`}</div>
            <p className="text-secondary">{quote.explanation}</p>

            {quote.reason === "standard" && quote.tier && <p className="small text-secondary">Fee band: {quote.tier}.</p>}
            {quote.reason === "standard" && quote.amount > 0 && (
              <div className="alert alert-light border small">This fee will be recorded on your account as <strong>due</strong>. Online payment (M-Pesa) is coming soon.</div>
            )}
            <p className="small text-secondary"><i className="bi bi-info-circle" /> The fee is separate from the workers' wages. You pay your workers directly.</p>

            <form onSubmit={publish}>
              <button type="submit" className="btn btn-primary btn-lg w-100" disabled={busy}><i className="bi bi-rocket-takeoff me-1" /> Confirm and publish job</button>
            </form>
            <Link to="/employer/jobs" className="btn btn-link w-100 mt-1">Save as draft for now</Link>
          </div>
        </div>
      </div>
    </>
  );
}
