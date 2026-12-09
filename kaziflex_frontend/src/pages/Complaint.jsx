import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, errorText, fieldErrors } from "../api.js";
import { useAuth } from "../auth.jsx";
import { useFlash } from "../flash.jsx";
import { useApi, useTitle } from "../hooks.js";
import { FormPage, Row, asList } from "../components/forms.jsx";

// "Report a problem": goes to the KaziFlex administrators (jobs/views.py submit_complaint).
export default function Complaint() {
  useTitle("Report a problem - KaziFlex");
  const { user } = useAuth();
  const navigate = useNavigate();
  const { flash } = useFlash();
  // Only offer jobs the person is actually part of.
  const { data } = useApi(user.is_employer ? "/employer/jobs/" : "/worker/applications/");
  const jobs = data ? (user.is_employer ? data.results : data.results.map((a) => a.job)) : [];
  const unique = jobs.filter((j, i) => jobs.findIndex((x) => x.id === j.id) === i);
  const [v, setV] = useState({ job: "", subject: "", description: "" });
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const errors = fieldErrors(error);
  const set = (name) => ({ value: v[name], onChange: (e) => setV({ ...v, [name]: e.target.value }) });

  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setError(null);
    try {
      await api("/complaints/", { method: "POST", body: { ...v, job: v.job || null } });
      flash("success", "Thank you. An administrator will look into this.");
      navigate("/dashboard");
    } catch (err) { setError(err); setBusy(false); }
  };

  return (
    <FormPage title="Report a problem" button="Send to KaziFlex" onSubmit={submit} busy={busy}
      subtitle="Tell us what went wrong. A KaziFlex administrator will look into it and reply in your notifications."
      nonFieldError={error && !Object.keys(errors).length ? errorText(error) : null}>
      <Row id="id_job" label="Job" errors={asList(errors.job)}>
        <select name="job" id="id_job" {...set("job")}><option value="">Not about a specific job</option>{unique.map((j) => <option key={j.id} value={j.id}>{j.title}</option>)}</select></Row>
      <Row id="id_subject" label="Subject" errors={asList(errors.subject)}><input type="text" name="subject" maxLength="120" id="id_subject" {...set("subject")} /></Row>
      <Row id="id_description" label="Description" errors={asList(errors.description)}><textarea name="description" rows="4" id="id_description" {...set("description")} /></Row>
    </FormPage>
  );
}
