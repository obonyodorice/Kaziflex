import { Link } from "react-router-dom";
import { useAuth } from "../auth.jsx";

export function FormPage({ title, subtitle, button = "Save", onSubmit, nonFieldError, busy, children, footer }) {
  const { user } = useAuth();
  const body = (
    <>
      <h1 className="h4 fw-bold text-navy mb-1">{title}</h1>
      {subtitle && <p className="text-secondary mb-4">{subtitle}</p>}
      <form onSubmit={onSubmit} className="kf-form" noValidate>
        {nonFieldError && <div className="alert alert-danger">{nonFieldError}</div>}
        {children}
        <button type="submit" className="btn btn-primary w-100 mt-2" disabled={busy}>{button}</button>
      </form>
      {footer}
    </>
  );
  return user ? <div className="form-panel">{body}</div> : <div className="auth-wrap"><div className="auth-card">{body}</div></div>;
}

const Errors = ({ errors }) => (errors || []).map((e, i) => <div key={i} className="text-danger small mt-1"><i className="bi bi-exclamation-circle" /> {e}</div>);

export function Row({ id, label, help, errors, children }) {
  return (
    <div className="mb-3">
      <label htmlFor={id} className="form-label">{label}</label>
      {children}
      {help && <div className="form-text">{help}</div>}
      <Errors errors={errors} />
    </div>
  );
}

export function CheckRow({ id, label, help, errors, ...input }) {
  return (
    <div className="mb-3">
      <label htmlFor={id}><input type="checkbox" id={id} {...input} /> {label}</label>
      {help && <div className="form-text">{help}</div>}
      <Errors errors={errors} />
    </div>
  );
}

export const FooterLink = ({ to, children }) => <Link to={to} className="fw-semibold">{children}</Link>;

export const asList = (e) => (e ? [].concat(e) : undefined);
