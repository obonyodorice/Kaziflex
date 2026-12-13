import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api, errorText, fieldErrors } from "../../api.js";
import { useFlash } from "../../flash.jsx";
import { useApi, useTitle } from "../../hooks.js";
import { useAuth } from "../../auth.jsx";
import { today } from "../../format.js";
import { Loading } from "../../components/common.jsx";
import { FormPage, Row, asList } from "../../components/forms.jsx";

const EMPTY = { title: "", category: "", description: "", location: "", workers_required: "", pay_amount: "", pay_basis: "daily",
  working_hours: "", job_date: "", application_deadline: "", requirements: "", end_date: "", pay_schedule: "", work_days: "7" };
const FIELDS = Object.keys(EMPTY);

// Occasional employers: applications close the day before the job, but never before today.
const dayBefore = (date) => {
  const d = new Date(`${date}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() - 1);
  const day = d.toISOString().slice(0, 10);
  return day < today() ? today() : day;
};

export default function JobForm() {
  const { user } = useAuth();
  const [ownDeadline, setOwnDeadline] = useState(false);
  const { id } = useParams();
  const navigate = useNavigate();
  const { flash } = useFlash();
  const { data: categories } = useApi("/categories/");
  const { data: existing, loading } = useApi(id ? `/employer/jobs/${id}/` : null);
  const [v, setV] = useState(EMPTY);
  const [image, setImage] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  useTitle(`${id ? `Edit: ${existing ? existing.title : ""}` : "Post a Job"} - KaziFlex`);

  useEffect(() => {
    if (existing) setV(Object.fromEntries(FIELDS.map((f) => [f, f === "category" ? existing.category.id : existing[f] ?? ""])));
  }, [existing]);

  if (id && loading) return <Loading />;
  const errors = fieldErrors(error);
  const set = (name) => ({ value: v[name], onChange: (e) => setV({ ...v, [name]: e.target.value }) });

  const setJobDate = (e) => {
    const job_date = e.target.value;
    const auto = user.one_time && !id && !ownDeadline && job_date;
    setV({ ...v, job_date, ...(auto && { application_deadline: dayBefore(job_date) }) });
  };

  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setError(null);
    const form = new FormData();
    FIELDS.forEach((f) => form.append(f, v[f] ?? ""));
    if (image) form.append("image", image);
    try {
      const job = await api(id ? `/employer/jobs/${id}/` : "/employer/jobs/", { method: id ? "PATCH" : "POST", body: form });
      if (job.status === "draft") navigate(`/employer/jobs/${job.id}/confirm`);
      else { flash("success", "Job updated."); navigate("/employer/jobs"); }
    } catch (err) {
      if (err.status === 400 && err.data && err.data.detail) { flash("danger", errorText(err)); navigate("/employer/jobs"); }
      else { setError(err); setBusy(false); }
    }
  };

  return (
    <FormPage title={id ? `Edit: ${existing ? existing.title : ""}` : "Post a Job"} button={id ? "Save changes" : "Continue: see the posting fee"}
      subtitle={id ? "Changes are shown to workers straight away." : "Describe the work and say how many workers you need. You will see the posting fee before the job goes live."}
      onSubmit={submit} busy={busy} nonFieldError={errors.non_field_errors ? errors.non_field_errors.join(" ") : error && !Object.keys(errors).length ? errorText(error) : null}>
      <Row id="id_title" label="Title" help="e.g. Warehouse Assistants" errors={asList(errors.title)}><input type="text" name="title" maxLength="120" id="id_title" {...set("title")} /></Row>
      <Row id="id_category" label="Category" errors={asList(errors.category)}>
        <select name="category" id="id_category" {...set("category")}><option value="">---------</option>{(categories || []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></Row>
      <Row id="id_description" label="Description" errors={asList(errors.description)}><textarea name="description" rows="4" id="id_description" {...set("description")} /></Row>
      {!user.one_time && <Row id="id_image" label="Image" help="A photo of the work. Leave empty to use the category photo." errors={asList(errors.image)}>
        {existing && existing.image && <div className="mb-1 small">Currently: <a href={existing.image} target="_blank" rel="noopener noreferrer">{decodeURIComponent(existing.image.split("/").pop())}</a></div>}
        <input type="file" name="image" accept="image/*" id="id_image" onChange={(e) => setImage(e.target.files[0] || null)} /></Row>}
      <Row id="id_location" label="Location" help="e.g. Nyali, Mombasa" errors={asList(errors.location)}><input type="text" name="location" maxLength="120" id="id_location" {...set("location")} /></Row>
      <Row id="id_workers_required" label="Workers required" errors={asList(errors.workers_required)}><input type="number" name="workers_required" min="1" max="200" id="id_workers_required" {...set("workers_required")} /></Row>
      <Row id="id_pay_amount" label="Pay (KES)" errors={asList(errors.pay_amount)}><input type="number" name="pay_amount" min="1" step="0.01" id="id_pay_amount" {...set("pay_amount")} /></Row>
      <Row id="id_pay_basis" label="Pay basis" errors={asList(errors.pay_basis)}>
        <select name="pay_basis" id="id_pay_basis" {...set("pay_basis")}><option value="hourly">per hour</option><option value="daily">per day</option>{(!user.one_time || v.pay_basis === "weekly") && <option value="weekly">per week</option>}</select></Row>
      <Row id="id_working_hours" label="Working hours" help="e.g. 8:00 AM - 5:00 PM" errors={asList(errors.working_hours)}><input type="text" name="working_hours" maxLength="80" id="id_working_hours" {...set("working_hours")} /></Row>
      <Row id="id_job_date" label="Job date" errors={asList(errors.job_date)}><input type="date" name="job_date" id="id_job_date" {...set("job_date")} onChange={setJobDate} /></Row>
      <Row id="id_end_date" label="Last work day (optional)" help="Leave empty for a one-day job" errors={asList(errors.end_date)}><input type="date" name="end_date" id="id_end_date" min={v.job_date} {...set("end_date")} /></Row>
      <Row id="id_application_deadline" label="Application deadline" errors={asList(errors.application_deadline)}><input type="date" name="application_deadline" id="id_application_deadline" {...set("application_deadline")} onChange={(e) => { setOwnDeadline(true); set("application_deadline").onChange(e); }} /></Row>
      {(v.end_date || v.pay_basis === "weekly") && (
        <Row id="id_work_days" label="Working days" help="A weekly rate is split across these days" errors={asList(errors.work_days)}>
          <select name="work_days" id="id_work_days" {...set("work_days")}><option value="5">Monday to Friday</option><option value="6">Monday to Saturday</option><option value="7">Every day</option></select></Row>
      )}
      <Row id="id_pay_schedule" label="When workers are paid" errors={asList(errors.pay_schedule)}>
        <select name="pay_schedule" id="id_pay_schedule" {...set("pay_schedule")}><option value="">Not stated</option><option value="daily">Every day</option><option value="weekly">Every week</option><option value="end">At the end of the job</option></select></Row>
      {!user.one_time && <Row id="id_requirements" label="Skills or requirements" errors={asList(errors.requirements)}><textarea name="requirements" rows="3" id="id_requirements" {...set("requirements")} /></Row>}
    </FormPage>
  );
}
