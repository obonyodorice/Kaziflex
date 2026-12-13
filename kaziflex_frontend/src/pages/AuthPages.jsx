import { useState } from "react";
import { Navigate, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { api, errorText, fieldErrors } from "../api.js";
import { homeFor, useAuth } from "../auth.jsx";
import { useFlash } from "../flash.jsx";
import { useTitle } from "../hooks.js";
import { FooterLink, FormPage, Row, asList } from "../components/forms.jsx";

export function Login() {
  useTitle("Welcome back - KaziFlex");
  const { user, signIn } = useAuth();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const [values, setValues] = useState({ phone: "", password: "" });
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  if (user) return <Navigate to={homeFor(user)} replace />;

  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setError(null);
    try {
      const data = await api("/auth/login/", { method: "POST", body: values });
      signIn(data);
      const next = params.get("next");
      navigate(next && next.startsWith("/") ? next : homeFor(data.user), { replace: true });
    } catch (err) { setError(errorText(err)); setBusy(false); }
  };

  return (
    <FormPage title="Welcome back" subtitle="Log in with your phone number." button="Log in" onSubmit={submit} nonFieldError={error} busy={busy}
      footer={<p className="text-center text-secondary mt-4 mb-0">New to KaziFlex?{" "}
        <FooterLink to="/accounts/join/worker">Find work</FooterLink> or{" "}
        <FooterLink to="/accounts/join/employer">hire workers</FooterLink></p>}>
      <Row id="id_username" label="Phone number">
        <input type="text" name="username" autoFocus inputMode="tel" id="id_username" value={values.phone} onChange={(e) => setValues({ ...values, phone: e.target.value })} />
      </Row>
      <Row id="id_password" label="Password">
        <input type="password" name="password" autoComplete="current-password" id="id_password" value={values.password} onChange={(e) => setValues({ ...values, password: e.target.value })} />
      </Row>
    </FormPage>
  );
}

export function Register() {
  const { role } = useParams();
  const { user, signIn } = useAuth();
  const navigate = useNavigate();
  const { flash } = useFlash();
  const [v, setV] = useState({ full_name: "", employer_type: "business", business_name: "", phone: "", location: "", password: "", password2: "" });
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const isEmployer = role === "employer";
  useTitle(`${isEmployer ? "Create your employer account" : "Create your worker account"} - KaziFlex`);
  if (user) return <Navigate to={homeFor(user)} replace />;
  if (role !== "worker" && role !== "employer") return <Navigate to="/" replace />;
  const errors = fieldErrors(error);
  const oneTime = isEmployer && v.employer_type === "one_time";
  const set = (name) => ({ value: v[name], onChange: (e) => setV({ ...v, [name]: e.target.value }) });

  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setError(null);
    try {
      const data = await api(`/auth/register/${role}/`, { method: "POST", body: oneTime ? { ...v, business_name: "" } : v });
      signIn(data);
      flash("success", `Welcome to KaziFlex, ${data.user.name}!`);
      navigate(homeFor(data.user), { replace: true });
    } catch (err) { setError(err); setBusy(false); }
  };

  return (
    <FormPage title={isEmployer ? "Create your employer account" : "Create your worker account"}
      subtitle={isEmployer ? "Your first job posting is free." : "It is free. Find jobs and apply in minutes."}
      button="Create account" onSubmit={submit} busy={busy}
      nonFieldError={error && !Object.keys(errors).length ? errorText(error) : errors.non_field_errors && errors.non_field_errors.join(" ")}
      footer={
        <p className="text-center text-secondary mt-4 mb-0">Already have an account? <FooterLink to="/accounts/login">Log in</FooterLink>
          {isEmployer ? <><br />Looking for work instead? <FooterLink to="/accounts/join/worker">Register as a worker</FooterLink></>
            : <><br />Looking to hire instead? <FooterLink to="/accounts/join/employer">Register as an employer</FooterLink></>}</p>}>
      <Row id="id_full_name" label="Full name" errors={asList(errors.full_name)}><input type="text" name="full_name" maxLength="100" id="id_full_name" {...set("full_name")} /></Row>
      {isEmployer && (
        <div className="mb-3">
          <div className="form-label">I am hiring as</div>
          {[["one_time", "One-time / occasional employer"], ["business", "Regular employer / business"]].map(([value, label]) => (
            <div key={value}><label><input type="radio" name="employer_type" value={value} checked={v.employer_type === value} onChange={set("employer_type").onChange} /> {label}</label></div>
          ))}
        </div>
      )}
      {isEmployer && !oneTime && <Row id="id_business_name" label="Business name" errors={asList(errors.business_name)}><input type="text" name="business_name" maxLength="120" id="id_business_name" {...set("business_name")} /></Row>}
      <Row id="id_phone" label="Phone number" errors={asList(errors.phone)}><input type="text" name="phone" inputMode="tel" maxLength="20" id="id_phone" {...set("phone")} /></Row>
      <Row id="id_location" label={oneTime ? "Location" : isEmployer ? "Business location" : "Where do you live?"} help={isEmployer ? "e.g. Industrial Area, Nairobi" : "Town or area, e.g. Likoni, Mombasa"} errors={asList(errors.location)}>
        <input type="text" name="location" maxLength="100" id="id_location" {...set("location")} /></Row>
      <Row id="id_password1" label="Password" errors={asList(errors.password1 || errors.password)}><input type="password" name="password1" id="id_password1" {...set("password")} /></Row>
      <Row id="id_password2" label="Confirm password" errors={asList(errors.password2)}><input type="password" name="password2" id="id_password2" {...set("password2")} /></Row>
    </FormPage>
  );
}
