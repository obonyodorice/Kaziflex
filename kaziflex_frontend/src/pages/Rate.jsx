import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api, errorText, fieldErrors } from "../api.js";
import { useAuth } from "../auth.jsx";
import { useFlash } from "../flash.jsx";
import { useApi, useTitle } from "../hooks.js";
import { Loading } from "../components/common.jsx";
import { FormPage, Row, asList } from "../components/forms.jsx";

// After a job is completed: the employer rates the worker, and the worker rates the employer.
export default function Rate() {
  const { id } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const { flash } = useFlash();
  const side = user.is_employer ? "employer" : "worker";
  const back = user.is_employer ? "/employer/workforce" : "/worker/jobs/completed";
  const { data, error: loadError } = useApi(`/${side}/applications/${id}/rate/`);
  const [score, setScore] = useState("");
  const [comment, setComment] = useState("");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  useTitle(data ? `Rate ${data.rated_name} - KaziFlex` : "KaziFlex");

  // "You can rate once the job is completed." / "You have already rated this job."  -> message, then back to the list
  useEffect(() => {
    if (loadError) { flash("danger", errorText(loadError)); navigate(back, { replace: true }); }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [loadError]);
  if (!data) return <Loading />;
  const errors = fieldErrors(error);

  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setError(null);
    try {
      await api(`/${side}/applications/${id}/rate/`, { method: "POST", body: { score: score ? Number(score) : null, comment } });
      flash("success", "Thank you for your rating."); navigate(back);
    } catch (err) { setError(err); setBusy(false); }
  };

  return (
    <FormPage title={`Rate ${data.rated_name}`} subtitle={`For the job: ${data.job_title}. Your honest rating helps other people decide.`}
      button="Submit rating" onSubmit={submit} busy={busy} nonFieldError={error && !Object.keys(errors).length ? errorText(error) : null}>
      <div className="mb-3">
        <label htmlFor="id_score_0" className="form-label">Score</label>
        <div id="id_score">
          {[5, 4, 3, 2, 1].map((n, i) => (
            <div key={n}><label htmlFor={`id_score_${i}`}><input type="radio" name="score" value={n} id={`id_score_${i}`} checked={score === String(n)} onChange={() => setScore(String(n))} /> {n} star{n > 1 ? "s" : ""}</label></div>
          ))}
        </div>
        {(asList(errors.score) || []).map((m, i) => <div key={i} className="text-danger small mt-1"><i className="bi bi-exclamation-circle" /> {m}</div>)}
      </div>
      <Row id="id_comment" label="Comment" errors={asList(errors.comment)}><input type="text" name="comment" maxLength="300" id="id_comment" value={comment} onChange={(e) => setComment(e.target.value)} /></Row>
    </FormPage>
  );
}
