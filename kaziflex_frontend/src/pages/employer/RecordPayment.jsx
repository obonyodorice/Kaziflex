import { useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";
import { api, errorText, fieldErrors } from "../../api.js";
import { useFlash } from "../../flash.jsx";
import { useApi, useTitle } from "../../hooks.js";
import { floatformat, intcomma } from "../../format.js";
import { ErrorNote, Loading } from "../../components/common.jsx";
import { Row, asList } from "../../components/forms.jsx";
import MpesaCheckout from "../../components/MpesaCheckout.jsx";

const kes = (n) => `KES ${intcomma(floatformat(n, 0))}`;

export default function RecordPayment() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const jobId = params.get("job");
  const back = jobId ? `/employer/jobs/${jobId}/manage` : "/employer/payments";
  const { flash } = useFlash();
  const { data, error: loadError, loading, reload } = useApi(`/employer/applications/${id}/payments/`);
  const { data: lastPayment, loading: loadingPayment } = useApi(`/employer/applications/${id}/wage-payment/`);
  const [amount, setAmount] = useState(null);
  const [cash, setCash] = useState({ amount: "", method: "cash", note: "" });
  const [cashError, setCashError] = useState(null);
  const [busy, setBusy] = useState(false);
  useTitle(data ? `Pay ${data.worker_name} - KaziFlex` : "KaziFlex");
  if (loading || loadingPayment) return <Loading />;
  if (loadError) return <ErrorNote error={loadError} />;
  const { money } = data;
  const resume = money.balance > 0 && lastPayment && (lastPayment.outcome === "pending" || lastPayment.payout_status === "failed") ? lastPayment : null;
  const payAmount = amount ?? String(Math.round(money.balance));
  const errors = fieldErrors(cashError);

  const done = () => {
    flash("success", `Wages sent to ${data.worker_name}.`);
    navigate(back);
  };

  const saveCash = async (e) => {
    e.preventDefault(); setBusy(true); setCashError(null);
    try {
      await api(`/employer/applications/${id}/payments/`, { method: "POST", body: cash });
      flash("success", "Cash payment recorded.");
      navigate(back);
    } catch (err) { setCashError(err); setBusy(false); reload(); }
  };

  return (
    <div className="form-panel">
      <h1 className="h4 fw-bold text-navy mb-1">Pay {data.worker_name}</h1>
      <p className="text-secondary mb-3">{data.job_title}</p>
      <div className="money-strip mb-4">
        <div><small>Earned</small><strong>{kes(money.earned)}</strong></div>
        <div><small>Paid</small><strong>{kes(money.paid)}</strong></div>
        <div><small>Balance owed</small><strong>{kes(money.balance)}</strong></div>
      </div>

      {money.balance <= 0 && !resume ? (
        <div className="alert alert-success">{data.worker_name} has been paid in full.</div>
      ) : (
        <div className="pay-panel mb-4">
          <h2 className="h6 fw-bold mb-3"><i className="bi bi-phone me-1" /> Pay with M-Pesa</h2>
          <p className="small text-secondary">You get a payment prompt on your phone. Once you approve it, KaziFlex sends the money to {data.worker_name}'s M-Pesa and records it for you.</p>
          <MpesaCheckout key={resume?.id || "new"} path={`/employer/applications/${id}/wage-payment/`} initialPayment={resume}
            body={{ amount: payAmount }} wages={{ workerName: data.worker_name }} onPaid={done}>
            <div className="mb-3">
              <label htmlFor="wage_amount" className="form-label fw-semibold">Amount to pay (KES)</label>
              <input id="wage_amount" className="form-control" type="number" min="1" max={Math.floor(money.balance)} step="1" required
                value={payAmount} onChange={(e) => setAmount(e.target.value)} />
              <div className="form-text">Whole shillings, up to the balance owed.</div>
            </div>
          </MpesaCheckout>
        </div>
      )}

      {money.balance > 0 && (
        <details className="mb-3">
          <summary className="fw-semibold text-primary" style={{ cursor: "pointer" }}>Paid in cash instead? Record it here</summary>
          <form className="kf-form mt-3" onSubmit={saveCash} noValidate>
            {cashError && !Object.keys(errors).length && <div className="alert alert-danger">{errorText(cashError)}</div>}
            <Row id="cash_amount" label="Amount" errors={asList(errors.amount)}>
              <input type="number" id="cash_amount" min="1" step="1" value={cash.amount} onChange={(e) => setCash({ ...cash, amount: e.target.value })} />
            </Row>
            <Row id="cash_note" label="Note" errors={asList(errors.note)}>
              <input type="text" id="cash_note" maxLength="200" value={cash.note} onChange={(e) => setCash({ ...cash, note: e.target.value })} />
            </Row>
            <button type="submit" className="btn btn-outline-primary" disabled={busy}>Save cash payment</button>
          </form>
        </details>
      )}
    </div>
  );
}
