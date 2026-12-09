import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import { useApi, useTitle } from "../hooks.js";
import { pluralize } from "../format.js";
import JobCard from "../components/JobCard.jsx";
import { ErrorNote, Loading, Pagination } from "../components/common.jsx";

// jobs/job_list.html: "Find Your Next Gig Today". The filters live in the address (?q=&location=&category=...), like the Django page.
export default function JobList() {
  useTitle("Find Your Next Gig Today - KaziFlex");
  const { user } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const get = (k) => params.get(k) || "";
  const query = { q: get("q"), location: get("location"), category: get("category"), min_pay: get("min_pay"), pay_basis: get("pay_basis"), date: get("date"), page: get("page") };
  const { data, error, loading } = useApi("/jobs/", query);
  const { data: categories } = useApi("/categories/");
  const hasFilters = ["q", "location", "category", "min_pay", "pay_basis", "date"].some((k) => query[k]);

  const submit = (e) => {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const next = new URLSearchParams();
    ["q", "location", "min_pay", "pay_basis", "date", "category"].forEach((k) => { const val = form.get(k); if (val) next.set(k, val); });
    navigate({ pathname: "/jobs", search: next.toString() ? "?" + next.toString() : "" });
  };

  const content = (
    <>
      <section className="gig-hero mb-4">
        <h1>Find Your Next Gig Today</h1>
        <p>Browse available jobs near you and start earning.</p>

        <form method="get" className="kf-form" onSubmit={submit} key={params.toString()}>
          <div className="row g-2">
            <div className="col-md-5"><label className="visually-hidden" htmlFor="id_q">Search</label><div className="input-icon"><i className="bi bi-search" aria-hidden="true" /><input type="text" name="q" placeholder="Search jobs, e.g. cleaner, loader" id="id_q" defaultValue={query.q} /></div></div>
            <div className="col-md-4"><label className="visually-hidden" htmlFor="id_location">Location</label><div className="input-icon"><i className="bi bi-geo-alt" aria-hidden="true" /><input type="text" name="location" placeholder="Location, e.g. Mombasa" id="id_location" defaultValue={query.location} /></div></div>
            <div className="col-md-3 d-grid"><button className="btn btn-accent" type="submit">Search jobs</button></div>
          </div>
          <details className="mt-3" open={Boolean(query.min_pay || query.pay_basis || query.date)}>
            <summary>More filters: pay and date</summary>
            <div className="row g-2 mt-1">
              <div className="col-md-4"><label className="visually-hidden" htmlFor="id_min_pay">Minimum pay (KES)</label><input type="number" name="min_pay" min="0" step="any" id="id_min_pay" defaultValue={query.min_pay} /></div>
              <div className="col-md-4"><label className="visually-hidden" htmlFor="id_pay_basis">Pay basis</label>
                <select name="pay_basis" id="id_pay_basis" defaultValue={query.pay_basis}><option value="">Hourly or daily</option><option value="hourly">per hour</option><option value="daily">per day</option></select></div>
              <div className="col-md-4"><label className="visually-hidden" htmlFor="id_date">Job date</label><input type="date" name="date" id="id_date" defaultValue={query.date} /></div>
            </div>
          </details>
          {query.category && <input type="hidden" name="category" value={query.category} />}
        </form>
      </section>

      <div className="chip-row mb-3">
        <Link className={`chip ${!query.category ? "active" : ""}`} to="/jobs">All jobs</Link>
        {(categories || []).map((c) => (
          <Link key={c.id} className={`chip ${query.category === String(c.id) ? "active" : ""}`} to={{ pathname: "/jobs", search: `?category=${c.id}` }}><i className={`bi ${c.icon}`} /> {c.name}</Link>
        ))}
      </div>

      {loading ? <Loading /> : error ? <ErrorNote error={error} /> : (
        <>
          <p className="text-secondary mb-3">
            <strong>{data.count}</strong> job{pluralize(data.count)} found
            {hasFilters && <Link className="ms-2 small" to="/jobs">Clear filters</Link>}
          </p>

          <div className="row g-4">
            {data.results.length === 0 ? (
              <div className="col-12">
                <div className="portal-card text-center py-5">
                  <i className="bi bi-search fs-1 text-secondary" />
                  <h2 className="h5 fw-bold mt-2">No jobs match your search</h2>
                  <p className="text-secondary">Try a different location or category, or clear the filters.</p>
                  <Link to="/jobs" className="btn btn-primary">Show all jobs</Link>
                </div>
              </div>
            ) : data.results.map((job) => <div className="col-12 col-md-6 col-lg-4" key={job.id}><JobCard job={job} /></div>)}
          </div>

          <Pagination data={data} pageSize={9} />
        </>
      )}
    </>
  );
  return user ? content : <div className="container py-4">{content}</div>;
}
