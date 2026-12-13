import { useEffect, useMemo, useState } from "react";
import { api, errorText, fieldErrors } from "../api.js";
import { useAuth } from "../auth.jsx";
import { useFlash } from "../flash.jsx";
import { useApi, useTitle } from "../hooks.js";
import { Loading } from "../components/common.jsx";
import { CheckRow, FormPage, Row, asList } from "../components/forms.jsx";

function FileField({ id, label, current, onPick, errors }) {
  return (
    <Row id={id} label={label} errors={errors}>
      {current && <div className="mb-1 small">Currently: <a href={current} target="_blank" rel="noopener noreferrer">{decodeURIComponent(current.split("/").pop())}</a></div>}
      <input type="file" name={id} accept="image/*" id={id} onChange={(e) => onPick(e.target.files[0] || null)} />
    </Row>
  );
}

function IdVerification({ v, set, errors, file, onPick, employer }) {
  const preview = useMemo(() => (file ? URL.createObjectURL(file) : null), [file]);
  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);
  const verified = Boolean(v.is_verified);
  const status = v.id_status;
  return (
    <div className="id-verify mb-3">
      <div className="d-flex align-items-center gap-2 mb-2">
        <i className={`bi ${verified ? "bi-patch-check-fill text-primary" : "bi-shield-check"} fs-5`} />
        <strong>Verify your account</strong>
      </div>
      {verified && <div className="alert alert-success py-2 small mb-3">Your account is verified. {employer ? "Workers" : "Employers"} can see your verified badge.</div>}
      {!verified && status === "pending" && <div className="alert alert-info py-2 small mb-3">We have your ID and the KaziFlex team is checking it. You will get a notification when it is done.</div>}
      {!verified && status === "rejected" && <div className="alert alert-danger py-2 small mb-3">Your ID was not accepted. {v.id_note} Please upload a clear photo of the front of your ID.</div>}
      {!verified && (status === "none" || !status) && <p className="small text-secondary mb-3">{employer ? "Verified employers are trusted more by workers." : "Verified workers get hired faster."} Enter your National ID number and upload a clear photo of the front of your ID card.</p>}
      <Row id="id_id_number" label="National ID number" errors={asList(errors.id_number)}>
        <input type="text" name="id_number" inputMode="numeric" maxLength="9" id="id_id_number" disabled={verified} {...set("id_number")} />
      </Row>
      {!verified && (
        <Row id="id_id_photo" label="Photo of the front of your National ID" help="Only the front is needed. Only the KaziFlex team can see this photo." errors={asList(errors.id_photo)}>
          <input type="file" name="id_photo" accept="image/*" id="id_id_photo" onChange={(e) => onPick(e.target.files[0] || null)} />
          {preview && <img className="id-preview mt-2" src={preview} alt="Your ID photo preview" />}
          {!preview && v.has_id_photo && <div className="small text-secondary mt-1"><i className="bi bi-check-circle-fill text-success" /> A photo has already been sent. Choose a new one only if you want to replace it.</div>}
        </Row>
      )}
    </div>
  );
}

function ProfileForm({ employer }) {
  const { refresh } = useAuth();
  const { flash } = useFlash();
  const { data: profile, loading, reload } = useApi("/profile/");
  const { data: categories } = useApi("/categories/");
  const [v, setV] = useState(null);
  const [file, setFile] = useState(null);
  const [idFile, setIdFile] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  useTitle(`${employer ? "Business Profile" : "My Profile"} - KaziFlex`);
  useEffect(() => { if (profile) setV(profile); }, [profile]);
  if (loading || !v) return <Loading />;
  const errors = fieldErrors(error);
  const set = (name) => ({ value: v[name] ?? "", onChange: (e) => setV({ ...v, [name]: e.target.value }) });
  const oneTime = employer && v.employer_type === "one_time";
  const toggleSkill = (id) => setV({ ...v, skills: v.skills.includes(id) ? v.skills.filter((s) => s !== id) : [...v.skills, id] });

  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setError(null);
    const form = new FormData();
    const fields = employer ? ["employer_type", "business_name", "location", "description", "id_number"] : ["full_name", "location", "experience_years", "bio", "id_number"];
    fields.forEach((f) => form.append(f, v[f] ?? ""));
    if (!employer) { form.append("is_available", v.is_available ? "true" : "false"); v.skills.forEach((s) => form.append("skills", s)); }
    if (file) form.append(employer ? "logo" : "photo", file);
    if (idFile) form.append("id_photo", idFile);
    try {
      await api("/profile/", { method: "PATCH", body: form });
      flash("success", employer ? "Your profile has been saved." : "Your profile has been saved.");
      setFile(null); setIdFile(null); await refresh(); await reload();
    } catch (err) { setError(err); }
    setBusy(false);
  };

  return (
    <FormPage title={oneTime ? "My Profile" : employer ? "Business Profile" : "My Profile"}
      subtitle={employer ? "Workers see this on your job posts. A complete profile builds trust." : "Employers see this when you apply. Choose your skills so we can show you the right jobs."}
      button={employer && !oneTime ? "Save business profile" : "Save profile"} onSubmit={submit} busy={busy}
      nonFieldError={error && !Object.keys(errors).length ? errorText(error) : null}>
      {employer ? (
        <>
          <Row id="id_employer_type" label="I am hiring as" errors={asList(errors.employer_type)}>
            <select name="employer_type" id="id_employer_type" {...set("employer_type")}><option value="one_time">One-time / occasional employer</option><option value="business">Regular employer / business</option></select>
          </Row>
          <Row id="id_business_name" label={oneTime ? "Business name (optional)" : "Business name"} errors={asList(errors.business_name)}><input type="text" name="business_name" maxLength="120" id="id_business_name" {...set("business_name")} /></Row>
          <FileField id="id_logo" label="Logo" current={v.logo} onPick={setFile} errors={asList(errors.logo)} />
          <Row id="id_location" label="Location" help="Town or area, e.g. Industrial Area, Nairobi" errors={asList(errors.location)}><input type="text" name="location" maxLength="100" id="id_location" {...set("location")} /></Row>
          <Row id="id_description" label="Description" help="What does your business do?" errors={asList(errors.description)}><textarea name="description" rows="3" id="id_description" {...set("description")} /></Row>
          <IdVerification v={v} set={set} errors={errors} file={idFile} onPick={setIdFile} employer />
        </>
      ) : (
        <>
          <Row id="id_full_name" label="Full name" errors={asList(errors.full_name)}><input type="text" name="full_name" maxLength="100" id="id_full_name" {...set("full_name")} /></Row>
          <FileField id="id_photo" label="Photo" current={v.photo} onPick={setFile} errors={asList(errors.photo)} />
          <Row id="id_location" label="Location" help="Town or area, e.g. Likoni, Mombasa" errors={asList(errors.location)}><input type="text" name="location" maxLength="100" id="id_location" {...set("location")} /></Row>
          <Row id="id_experience_years" label="Experience years" errors={asList(errors.experience_years)}><input type="number" name="experience_years" min="0" id="id_experience_years" {...set("experience_years")} /></Row>
          <div className="mb-3">
            <label htmlFor="id_skills_0" className="form-label">Skills</label>
            <ul id="id_skills">
              {(categories || []).map((c, i) => (
                <li key={c.id}><label htmlFor={`id_skills_${i}`}><input type="checkbox" name="skills" value={c.id} id={`id_skills_${i}`} checked={v.skills.includes(c.id)} onChange={() => toggleSkill(c.id)} /> {c.name}</label></li>
              ))}
            </ul>
          </div>
          <Row id="id_bio" label="Bio" help="A few words about your work experience" errors={asList(errors.bio)}><textarea name="bio" rows="3" id="id_bio" {...set("bio")} /></Row>
          <IdVerification v={v} set={set} errors={errors} file={idFile} onPick={setIdFile} />
          <CheckRow id="id_is_available" name="is_available" label="Is available" help="Show me as available for work" checked={Boolean(v.is_available)} onChange={(e) => setV({ ...v, is_available: e.target.checked })} />
        </>
      )}
    </FormPage>
  );
}

export const WorkerProfile = () => <ProfileForm employer={false} />;
export const EmployerProfile = () => <ProfileForm employer />;
