import { useSearchParams } from "react-router-dom";
import { api, errorText } from "../../api.js";
import { useFlash } from "../../flash.jsx";
import { useApi, useTitle } from "../../hooks.js";
import { dateFmt, floatformat, intcomma } from "../../format.js";
import { ErrorNote, Loading, StatusFilter } from "../../components/common.jsx";

// core/admin/subscriptions.html: an administrator activates a plan by hand once the employer's payment is confirmed.
export default function AdminSubscriptions() {
  useTitle("Subscriptions - KaziFlex Admin");
  const [params] = useSearchParams();
  const status = params.get("status") || "";
  const { flash } = useFlash();
  const { data, error, loading, reload } = useApi("/admin/subscriptions/", { status });
  if (loading && !data) return <Loading />;
  if (error) return <ErrorNote error={error} />;

  const act = async (s, action) => {
    const ask = action === "activate" ? "Have you confirmed this payment? The plan will start today." : "Cancel this subscription?";
    if (!window.confirm(ask)) return;
    try { await api(`/admin/subscriptions/${s.id}/action/`, { method: "POST", body: { action } }); flash("success", "Subscription updated."); }
    catch (err) { flash("danger", errorText(err)); }
    reload();
  };
  const tone = (st) => (st === "active" ? "success" : st === "pending" ? "warning" : st === "cancelled" ? "secondary" : "dark");

  return (
    <>
      <div className="page-head mb-3">
        <h1>Subscriptions</h1>
        <p className="text-secondary mb-0">Activate a plan after you have confirmed the employer's payment. An active plan lasts 30 days.</p>
      </div>

      <StatusFilter statuses={data.statuses} status={status} />

      <div className="portal-card p-0">
        <div className="table-responsive">
          <table className="table table-hover mb-0">
            <thead className="table-light"><tr><th>Employer</th><th>Plan</th><th>Status</th><th className="text-end">Amount</th><th>Period</th><th className="text-end">Actions</th></tr></thead>
            <tbody>
              {data.results.length === 0 && <tr><td colSpan="6" className="text-center text-secondary py-5">No subscriptions {status ? "in this group" : "yet"}.</td></tr>}
              {data.results.map((s) => (
                <tr key={s.id}>
                  <td><strong>{s.employer.business_name}</strong><div className="small text-secondary"><i className="bi bi-telephone" /> {s.employer_phone}</div></td>
                  <td>{s.plan.name}</td>
                  <td><span className={`badge text-bg-${tone(s.status)}`}>{s.status_display}</span></td>
                  <td className="text-end">KES {intcomma(floatformat(s.amount, 0))}</td>
                  <td className="small">{s.started_on ? `${dateFmt(s.started_on, "j M Y")} to ${dateFmt(s.expires_on, "j M Y")}` : <span className="text-secondary">Requested {dateFmt(s.created_at, "j M Y")}</span>}</td>
                  <td className="text-end text-nowrap">
                    {s.status === "pending" && <button className="btn btn-success btn-sm" onClick={() => act(s, "activate")}><i className="bi bi-check-lg me-1" /> Activate</button>}{" "}
                    {(s.status === "pending" || s.status === "active") && <button className="btn btn-outline-danger btn-sm" onClick={() => act(s, "cancel")}>Cancel</button>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
