import { useCallback, useEffect, useId, useRef, useState } from "react";
import { api, errorText } from "../api.js";
import { useAuth } from "../auth.jsx";
import { floatformat, intcomma } from "../format.js";

export function isMpesaPending(payment) {
  return payment?.status === "starting" || payment?.status === "pending";
}

const OUTCOMES = { pending: ["pill-warn", "Pending"], successful: ["pill-new", "Successful"], failed: ["pill-danger", "Failed"] };

// One line for any M-Pesa transaction: Pending, Successful or Failed, with its receipt or reason.
export function PaymentOutcome({ payment }) {
  const [style, label] = OUTCOMES[payment.outcome] || OUTCOMES.pending;
  const code = payment.payout_receipt || payment.receipt;
  const reason = payment.payout_message || payment.message;
  return (
    <div className="small mt-1">
      <span className={`pill ${style}`}>{label}</span> <span className="text-secondary">M-Pesa KES {intcomma(floatformat(payment.amount, 0))}</span>
      {code && <> &middot; <strong>{code}</strong></>}
      {payment.outcome === "failed" && reason && <div className="text-danger">{reason}</div>}
    </div>
  );
}

export default function MpesaCheckout({ path, initialPayment, onPaid, body = {}, wages = null, children }) {
  const { user } = useAuth();
  const phoneId = useId();
  const [phone, setPhone] = useState(user?.phone || "");
  const [updatedPayment, setPayment] = useState(null);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const requesting = useRef(false);
  const reported = useRef(null);
  const payment = updatedPayment || initialPayment;
  const paymentId = payment?.id;
  const pending = isMpesaPending(payment);
  const sending = payment?.status === "succeeded" && payment.payout_status === "sending";
  const payoutFailed = payment?.status === "succeeded" && payment.payout_status === "failed";
  const payoutPaid = payment?.payout_status === "paid";
  const finished = wages ? payoutPaid : payment?.status === "succeeded";
  const canRetry = pending && payment.retry_available;

  const requestPayment = useCallback(async (requestPath, options, action) => {
    if (requesting.current) return;
    requesting.current = true;
    setBusy(action);
    setError("");
    try {
      setPayment(await api(requestPath, options));
    } catch (err) {
      setError(errorText(err));
    } finally {
      requesting.current = false;
      setBusy("");
    }
  }, []);

  const check = useCallback((id) => requestPayment(`/employer/mpesa/payments/${id}/`, undefined, "check"), [requestPayment]);

  useEffect(() => {
    if (!paymentId || !(pending || sending)) return undefined;
    const timer = window.setInterval(() => check(paymentId), 5000);
    return () => window.clearInterval(timer);
  }, [pending, sending, paymentId, check]);

  useEffect(() => {
    if (!finished || reported.current === payment.id) return;
    reported.current = payment.id;
    onPaid(payment);
  }, [finished, payment, onPaid]);

  const pay = (event) => {
    event.preventDefault();
    requestPayment(path, { method: "POST", body: { phone, ...body } }, "pay");
  };

  const showForm = !pending && !sending && !payoutFailed && !finished && payment?.status !== "succeeded";

  return (
    <>
      {error && <div className="alert alert-danger small" role="alert">{error}</div>}
      {(payment?.status === "failed" || payment?.status === "superseded") && (
        <div className="alert alert-warning small" role="status">{payment.message || "The payment did not go through. You can try again."}</div>
      )}
      {pending && (
        <div className="alert alert-info mb-0" role="status">
          <p className="fw-semibold mb-1"><i className="bi bi-phone-vibrate me-1" />Check your phone</p>
          <p className="small mb-2">{canRetry ? "No answer has come back from M-Pesa yet. You can start again." : payment.message || "An M-Pesa prompt for KES " + intcomma(floatformat(payment.amount, 0)) + " is on its way. Enter your M-Pesa PIN on the phone to pay. This page updates by itself."}</p>
          <div className="d-flex flex-wrap gap-2">
            <button type="button" className="btn btn-sm btn-outline-dark" disabled={Boolean(busy)} onClick={() => check(paymentId)}>
              {busy === "check" ? "Checking..." : "Check payment status"}
            </button>
            {canRetry && <button type="button" className="btn btn-sm btn-primary" disabled={Boolean(busy)}
              onClick={() => requestPayment(`/employer/mpesa/payments/${paymentId}/retry/`, { method: "POST" }, "retry")}>
              {busy === "retry" ? "Please wait..." : "Start again"}
            </button>}
          </div>
        </div>
      )}
      {sending && (
        <div className="alert alert-info mb-0" role="status">
          <p className="fw-semibold mb-1"><i className="bi bi-send me-1" />Payment received</p>
          <p className="small mb-0">Sending the wages to {wages?.workerName || "the worker"} now. This can take a minute, and this page updates by itself.</p>
        </div>
      )}
      {payoutFailed && (
        <div className="alert alert-warning mb-0" role="status">
          <p className="fw-semibold mb-1">Your payment was received but the wages were not sent yet</p>
          <p className="small mb-2">{payment.payout_message || "M-Pesa could not send the wages."}</p>
          <button type="button" className="btn btn-sm btn-primary" disabled={Boolean(busy)}
            onClick={() => requestPayment(`/employer/mpesa/payments/${paymentId}/payout/`, { method: "POST" }, "payout")}>
            {busy === "payout" ? "Sending..." : "Send the wages again"}
          </button>
        </div>
      )}
      {payoutPaid && (
        <p className="alert alert-success mb-0" role="status">
          KES {intcomma(floatformat(payment.amount, 0))} was sent to {wages?.workerName || "the worker"}.
          {payment.payout_receipt && <> M-Pesa code <strong>{payment.payout_receipt}</strong>.</>}
        </p>
      )}
      {!wages && payment?.status === "succeeded" && (
        <p className="alert alert-success mb-0" role="status">Payment confirmed.{payment.receipt && <> M-Pesa receipt <strong>{payment.receipt}</strong>.</>}</p>
      )}
      {showForm && (
        <form onSubmit={pay}>
          {children}
          <label htmlFor={phoneId} className="form-label fw-semibold">Your M-Pesa phone number</label>
          <input id={phoneId} className="form-control" type="tel" inputMode="tel" autoComplete="tel"
            required maxLength={24} value={phone} onChange={(event) => setPhone(event.target.value)} />
          <p className="form-text mb-3">A payment prompt will be sent to this number.</p>
          <button type="submit" className="btn btn-primary w-100" disabled={Boolean(busy)}>
            <i className="bi bi-phone me-1" />{busy === "pay" ? "Sending the prompt..." : wages ? "Pay wages with M-Pesa" : "Pay with M-Pesa"}
          </button>
        </form>
      )}
    </>
  );
}
