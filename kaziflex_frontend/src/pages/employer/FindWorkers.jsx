import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useApi, useTitle } from "../../hooks.js";
import { floatformat, pluralize } from "../../format.js";
import { ErrorNote, Loading, Pagination } from "../../components/common.jsx";

// jobs/employer/find_workers.html: employers search the worker directory.
export default function FindWorkers() {
  useTitle("Find Workers - KaziFlex");
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const get = (k) => params.get(k) || "";
  const query = { q: get("q"), location: get("location"), category: get("category"), available: get("available"), verified: get("verified"), page: get("page") };
  const { data, error, loading } = useApi("/employer/workers/", query);
  const { data: categories } = useApi("/categories/");
  const hasFilters = ["q", "location", "category", "available", "verified"].some((k) => query[k]);

  const submit = (e) => {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const next = new URLSearchParams();
    ["q", "location", "category", "available", "verified"].forEach((k) => { const v = form.get(k); if (v) next.set(k, v); });
    navigate({ pathname: "/employer/find-workers", search: next.toString() ? "?" + next.toString() : "" });
  };

  return (
    <>
      <div className="page-head mb-3">
        <h1>Find Workers</h1>
        <p className="text-secondary mb-0">Search workers by skill and place. Open a profile to see experience and ratings.</p>
      </div>

      <form method="get" className="portal-card kf-form mb-4" onSubmit={submit} key={params.toString()}>
        <div className="row g-2 align-items-end">
          <div className="col-md-3"><label className="form-label" htmlFor="q">Name or keyword</label><input type="text" id="q" name="q" defaultValue={query.q} placeholder="e.g. plumber" /></div>
          <div className="col-md-3"><label className="form-label" htmlFor="location">Location</label><input type="text" id="location" name="location" defaultValue={query.location} placeholder="e.g. Mombasa" /></div>
          <div className="col-md-3"><label className="form-label" htmlFor="category">Skill</label>
            <select id="category" name="category" defaultValue={query.category}>
              <option value="">Any skill</option>
              {(categories || []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select></div>
          <div className="col-md-3 d-grid"><button className="btn btn-primary" type="submit"><i className="bi bi-search me-1" /> Search</button></div>
        </div>
        <div className="d-flex flex-wrap gap-4 mt-3">
          <label className="fw-normal"><input type="checkbox" name="available" value="1" defaultChecked={Boolean(query.available)} /> Available now</label>
          <label className="fw-normal"><input type="checkbox" name="verified" value="1" defaultChecked={Boolean(query.verified)} /> Verified only</label>
          {hasFilters && <Link className="small ms-auto align-self-center" to="/employer/find-workers">Clear filters</Link>}
        </div>
      </form>

      {loading && !data ? <Loading /> : error ? <ErrorNote error={error} /> : (
        <>
          <p className="text-secondary"><strong>{data.count}</strong> worker{pluralize(data.count)} found</p>
          <div className="row g-4">
            {data.results.length === 0 ? (
              <div className="col-12"><div className="portal-card text-center py-5">
                <i className="bi bi-people fs-1 text-secondary" />
                <h2 className="h5 fw-bold mt-2">No workers match your search</h2>
                <p className="text-secondary mb-0">Try fewer filters or a different place.</p></div></div>
            ) : data.results.map((w) => (
              <div className="col-md-6 col-xl-4" key={w.id}>
                <div className="portal-card h-100 d-flex flex-column">
                  <div className="d-flex gap-3 mb-2">
                    {w.photo ? <img className="avatar" src={w.photo} alt="" /> : <span className="avatar">{w.name.slice(0, 1).toUpperCase()}</span>}
                    <div>
                      <Link className="fw-bold text-navy" to={`/accounts/worker/${w.id}`}>{w.name}</Link>{" "}
                      {w.is_verified && <i className="bi bi-patch-check-fill text-primary" title="Verified by KaziFlex" />}
                      <div className="small text-secondary"><i className="bi bi-geo-alt" /> {w.location}</div>
                      <div className="small">
                        {w.average_rating ? <><i className="bi bi-star-fill text-warning" /> {floatformat(w.average_rating, 1)} <span className="text-secondary">({w.rating_count})</span></>
                          : <span className="text-secondary">No ratings yet</span>}
                      </div>
                    </div>
                  </div>
                  <div className="mb-2">
                    {w.skills.length === 0 ? <span className="small text-secondary">No skills chosen yet</span>
                      : w.skills.slice(0, 4).map((s) => <span key={s.id} className="badge text-bg-light border me-1">{s.name}</span>)}
                  </div>
                  <p className="small text-secondary mb-3">{w.experience_years} year{pluralize(w.experience_years)} experience
                    &middot; {w.is_available ? <span className="text-success fw-semibold">Available</span> : "Not available now"}</p>
                  <Link className="btn btn-outline-primary mt-auto" to={`/accounts/worker/${w.id}`}>View profile</Link>
                </div>
              </div>
            ))}
          </div>
          <Pagination data={data} pageSize={12} />
        </>
      )}
    </>
  );
}
