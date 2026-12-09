import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api, errorText, fieldErrors } from "../../api.js";
import { useFlash } from "../../flash.jsx";
import { useApi, useTitle } from "../../hooks.js";
import { floatformat, intcomma } from "../../format.js";
import { Loading, ErrorNote } from "../../components/common.jsx";
import { FormPage, Row, asList } from "../../components/forms.jsx";

const kes = (n) => `KES ${intcomma(floatformat(n, 0))}`;

// workforce: "Record a payment for <worker>". You pay the worker yourself, then record it here.
export default function RecordPayment() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { flash } = useFlash();
  const { data, error: loadError, loading } = useApi(`/employer/applications/${id}/payments/`);
  const [v, setV] = useState({ amount: "", method: "cash", reference: "", note: "" });
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  useTitle(data ? `Record a payment for ${data.worker_name} - KaziFlex` : "KaziFlex");
  if (loading) return <Loading />;
  if (loadError) return <ErrorNote error={loadError} />;
  const { money } = data;
  const errors = fieldErrors(error);
  const set = (name) => ({ value: v[name], onChange: (e) => setV({ ...v, [name]: e.target.value }) });

  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setError(null);
    try { await api(`/employer/applications/${id}/payments/`, { method: "POST", body: v }); flash("success", "Payment recorded."); navigate("/employer/payments"); }
    catch (err) { setError(err); setBusy(false); }
  };

  return (
    <FormPage title={`Record a payment for ${data.worker_name}`} button="Save payment" onSubmit={submit} busy={busy}
      subtitle={`${data.job_title}. Earned ${kes(money.earned)}, paid ${kes(money.paid)}, balance owed ${kes(money.balance)}. You record the payment here after you have paid the worker.`}
      nonFieldError={error && !Object.keys(errors).length ? errorText(error) : null}>
      <Row id="id_amount" label="Amount" errors={asList(errors.amount)}><input type="number" name="amount" min="1" step="0.01" id="id_amount" {...set("amount")} /></Row>
      <Row id="id_method" label="Method" errors={asList(errors.method)}>
        <select name="method" id="id_method" {...set("method")}><option value="cash">Cash</option><option value="mpesa">M-Pesa</option><option value="other">Other</option></select></Row>
      <Row id="id_reference" label="M-Pesa code or reference" errors={asList(errors.reference)}><input type="text" name="reference" maxLength="40" id="id_reference" {...set("reference")} /></Row>
      <Row id="id_note" label="Note" errors={asList(errors.note)}><input type="text" name="note" maxLength="200" id="id_note" {...set("note")} /></Row>
    </FormPage>
  );
}
