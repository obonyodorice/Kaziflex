import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { api, errorText } from "../../api.js";
import { useFlash } from "../../flash.jsx";
import { useApi, useTitle } from "../../hooks.js";
import { dateFmt, floatformat, intcomma, pluralize } from "../../format.js";
import { ErrorNote, Loading } from "../../components/common.jsx";
import MpesaCheckout from "../../components/MpesaCheckout.jsx";

const kes = (n) => intcomma(floatformat(n, 0));

export default function Subscription() {
  useTitle("Subscription Plans - KaziFlex");
  const { flash } = useFlash();
  const { data, error, loading, reload } = useApi("/employer/subscription/");
  const [choosing, setChoosing] = useState(false);
  const checkout = useRef(null);
  const pendingId = data?.pending?.id;
  useEffect(() => {
    if (pendingId) checkout.current?.scrollIntoView({ block: "start" });
  }, [pendingId]);
  useEffect(() => {
    const refreshWhenVisible = () => {
      if (document.visibilityState === "visible") reload();
    };
    document.addEventListener("visibilitychange", refreshWhenVisible);
    return () => document.removeEventListener("visibilitychange", refreshWhenVisible);
  }, [reload]);
  if (loading && !data) return <Loading />;
  if (error) return <ErrorNote error={error} />;
  const { plans, current, current_payment: currentPayment, pending, pending_payment: pendingPayment, posting_fees: fees } = data;

  const choose = async (e, plan) => {
    e.preventDefault();
    setChoosing(true);
    try { await api(`/employer/subscription/${plan.id}/subscribe/`, { method: "POST" }); }
    catch (err) { flash("danger", errorText(err)); }
    finally { await reload(); setChoosing(false); }
  };
  const paymentConfirmed = (payment) => {
    const receipt = payment.receipt ? ` M-Pesa receipt ${payment.receipt}.` : "";
    flash("success", `${pending.plan.name} is now active.${receipt}`);
    reload();
  };
  const jobsText = (p) => (p.included_jobs ? `Up to ${p.included_jobs} job posting${pluralize(p.included_jobs)} a month` : "Unlimited job postings");

  return (
    <>
      <div className="page-head d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
        <div>
          <h1>Subscription Plans</h1>
          <p className="text-secondary mb-0">Post more jobs for one monthly price. Workers' wages are separate and never part of our fee.</p>
        </div>
        <Link to="/employer/jobs/new" className="btn btn-accent">Post a Job <i className="bi bi-arrow-right ms-1" /></Link>
      </div>

      {current && (
        <div className="dash-card dash-card-auto mb-4">
          <div className="current-plan">
            <div>
              <h2><i className="bi bi-patch-check-fill text-success" /> Your current plan</h2>
              <p className="mb-0 mt-2"><span className="plan-name">{current.plan.name}</span><span className="pill pill-new ms-2">Active</span></p>
              <small className="text-secondary">
                {current.started_on && <>Started {dateFmt(current.started_on, "j M Y")} &middot; </>}
                Expires on {dateFmt(current.expires_on, "j M Y")}
              </small>
              {currentPayment?.receipt && <p className="small mb-0 mt-2">M-Pesa receipt <strong>{currentPayment.receipt}</strong></p>}
            </div>
            <div className="plan-side">
              <div className="plan-price">KES {kes(current.plan.monthly_price)}<small> / month</small></div>
              <small className="text-secondary">{jobsText(current.plan)}</small>
            </div>
          </div>
        </div>
      )}

      {pending && (
        <div className="dash-card dash-card-auto mb-4" ref={checkout}>
          <h2>{pending.plan.name} checkout</h2>
          <p>Pay <strong>KES {kes(pending.amount)}</strong> to activate your subscription.</p>
          <div className="col-md-6 col-lg-5">
            <MpesaCheckout key={pending.id} path={`/employer/subscriptions/${pending.id}/payment/`}
              initialPayment={pendingPayment} onPaid={paymentConfirmed} />
          </div>
        </div>
      )}

      <div className="row g-4 mb-4">
        {plans.length === 0 ? (
          <div className="col-12"><div className="panel text-center">
            <i className="bi bi-credit-card fs-1 text-primary" />
            <h3 className="h5 fw-bold mt-2">No plans available yet</h3>
            <p className="text-secondary mb-0">Subscription plans will appear here once they are added.</p>
          </div></div>
        ) : plans.map((plan, i) => {
          const isCurrent = current && current.plan.id === plan.id;
          const isPending = pending && pending.plan.id === plan.id;
          return (
            <div className="col-md-6 col-xl-4" key={plan.id}>
              <div className={`price-card plan-card${i === plans.length - 1 && plans.length > 1 ? " dark" : ""}${isCurrent ? " is-current" : ""}`}>
                <div className="plan-head">
                  <h3 className="h5 fw-bold mb-0">{plan.name}</h3>
                  {isCurrent && <span className="badge text-bg-success">Your plan</span>}
                </div>
                <div className="price mt-2">KES {kes(plan.monthly_price)}<small> / month</small></div>
                <p className="plan-sub">{jobsText(plan)}</p>
                <ul>{plan.feature_list.map((f) => <li key={f}><i className="bi bi-check-circle-fill" />{f}</li>)}</ul>
                <div className="plan-actions">
                  {isCurrent ? <button type="button" className="btn btn-success" disabled><i className="bi bi-check2 me-1" /> Current plan</button>
                    : isPending ? <button type="button" className="btn btn-outline-primary" onClick={() => checkout.current?.scrollIntoView({ block: "start" })}>Continue checkout</button>
                    : <form onSubmit={(e) => choose(e, plan)}><button type="submit" className="btn btn-primary" disabled={choosing}>Choose {plan.name}</button></form>}
                </div>
              </div>
            </div>
          );
        })}
      </div>

      <div className="dash-card dash-card-auto">
        <div className="d-flex justify-content-between align-items-center mb-2"><h2><i className="bi bi-receipt" /> Recent posting fees</h2></div>
        {fees.length > 0 ? (
          <div className="table-responsive">
            <table className="table align-middle fee-table">
              <thead><tr><th>Job</th><th>Workers</th><th>Reason</th><th className="text-end">Amount</th><th>Status</th><th>Date</th></tr></thead>
              <tbody>
                {fees.map((fee) => (
                  <tr key={fee.id}>
                    <td><Link className="fw-semibold" to={`/employer/jobs/${fee.job}/applicants`}>{fee.job_title}</Link></td>
                    <td>{fee.workers_required}</td>
                    <td className="small text-secondary">{fee.reason_display}</td>
                    <td className="text-end fw-semibold">KES {kes(fee.amount)}</td>
                    <td><span className={`pill ${fee.status === "paid" ? "pill-new" : fee.status === "due" ? "pill-warn" : "pill-grey"}`}>{fee.status_display}</span>
                      {fee.status === "due" && <Link className="small d-block mt-1" to={`/employer/jobs/${fee.job}/confirm`}>Pay with M-Pesa</Link>}
                      {fee.status === "paid" && <Link className="small d-block mt-1" to={`/employer/jobs/${fee.job}/confirm`}>View payment</Link>}
                    </td>
                    <td className="small text-secondary">{dateFmt(fee.created_at, "j M Y")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : <p className="text-secondary mt-3 mb-0">No posting fees yet. Your first job posting is free.</p>}
      </div>
    </>
  );
}
