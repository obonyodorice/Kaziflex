import { useEffect, useState } from "react";
import { api, errorText, fieldErrors } from "../api.js";
import { useAuth } from "../auth.jsx";
import { useFlash } from "../flash.jsx";
import { useApi, useTitle } from "../hooks.js";
import { Loading } from "../components/common.jsx";
import { CheckRow, FormPage, Row, asList } from "../components/forms.jsx";

// A "Currently: file" line + a file chooser, like Django's file field.
function FileField({ id, label, current, onPick, errors }) {
  return (
    <Row id={id} label={label} errors={errors}>
      {current && <div className="mb-1 small">Currently: <a href={current} target="_blank" rel="noopener noreferrer">{decodeURIComponent(current.split("/").pop())}</a></div>}
      <input type="file" name={id} accept="image/*" id={id} onChange={(e) => onPick(e.target.files[0] || null)} />
    </Row>
  );
}

// ------------------------------------------------------------------ "My Profile" (worker) and "Business Profile" (employer)
// Both are the same page shape; the API (/api/profile/) knows which one the logged-in person has.
function ProfileForm({ employer }) {
  const { refresh } = useAuth();
  const { flash } = useFlash();
  const { data: profile, loading, reload } = useApi("/profile/");
  const { data: categories } = useApi("/categories/");
  const [v, setV] = useState(null);
  const [file, setFile] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  useTitle(`${employer ? "Business Profile" : "My Profile"} - KaziFlex`);
  useEffect(() => { if (profile) setV(profile); }, [profile]);
  if (loading || !v) return <Loading />;
  const errors = fieldErrors(error);
  const set = (name) => ({ value: v[name] ?? "", onChange: (e) => setV({ ...v, [name]: e.target.value }) });
  const toggleSkill = (id) => setV({ ...v, skills: v.skills.includes(id) ? v.skills.filter((s) => s !== id) : [...v.skills, id] });

  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setError(null);
    const form = new FormData();
    const fields = employer ? ["business_name", "location", "description"] : ["full_name", "location", "experience_years", "bio", "id_number"];
    fields.forEach((f) => form.append(f, v[f] ?? ""));
    if (!employer) { form.append("is_available", v.is_available ? "true" : "false"); v.skills.forEach((s) => form.append("skills", s)); }
    if (file) form.append(employer ? "logo" : "photo", file);
    try {
      await api("/profile/", { method: "PATCH", body: form });
      flash("success", employer ? "Your business profile has been saved." : "Your profile has been saved.");
      setFile(null); await refresh(); await reload();
    } catch (err) { setError(err); }
    setBusy(false);
  };

  return (
    <FormPage title={employer ? "Business Profile" : "My Profile"}
      subtitle={employer ? "Workers see this on your job posts. A complete profile builds trust." : "Employers see this when you apply. Choose your skills so we can show you the right jobs."}
      button={employer ? "Save business profile" : "Save profile"} onSubmit={submit} busy={busy}
      nonFieldError={error && !Object.keys(errors).length ? errorText(error) : null}>
      {employer ? (
        <>
          <Row id="id_business_name" label="Business name" errors={asList(errors.business_name)}><input type="text" name="business_name" maxLength="120" id="id_business_name" {...set("business_name")} /></Row>
          <FileField id="id_logo" label="Logo" current={v.logo} onPick={setFile} errors={asList(errors.logo)} />
          <Row id="id_location" label="Location" help="Town or area, e.g. Industrial Area, Nairobi" errors={asList(errors.location)}><input type="text" name="location" maxLength="100" id="id_location" {...set("location")} /></Row>
          <Row id="id_description" label="Description" help="What does your business do?" errors={asList(errors.description)}><textarea name="description" rows="3" id="id_description" {...set("description")} /></Row>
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
          <Row id="id_id_number" label="National ID number" errors={asList(errors.id_number)}><input type="text" name="id_number" maxLength="20" id="id_id_number" {...set("id_number")} /></Row>
          <CheckRow id="id_is_available" name="is_available" label="Is available" help="Show me as available for work" checked={Boolean(v.is_available)} onChange={(e) => setV({ ...v, is_available: e.target.checked })} />
        </>
      )}
    </FormPage>
  );
}

export const WorkerProfile = () => <ProfileForm employer={false} />;
export const EmployerProfile = () => <ProfileForm employer />;
