import { useEffect, useRef } from "react";
import { Link, useNavigate } from "react-router-dom";
import Chart from "chart.js/auto";
import { api, errorText } from "../../api.js";
import { useAuth } from "../../auth.jsx";
import { useFlash } from "../../flash.jsx";
import { useApi, useTitle } from "../../hooks.js";
import { dateFmt, floatformat, intcomma, naturaltime, pluralize, truncatechars } from "../../format.js";
import { ErrorNote, Loading, StatCard } from "../../components/common.jsx";
import ShowMore from "../../components/ShowMore.jsx";

const COLOURS = ["#2563EB", "#F97316", "#7C3AED", "#16A34A", "#94A3B8"];
const kes = (n) => `KES ${intcomma(floatformat(n, 0))}`;

// the line chart ("Platform Overview")
function OverviewChart({ chart }) {
  const ref = useRef(null);
  useEffect(() => {
    const line = (label, values, colour) => ({ label, data: values, borderColor: colour, backgroundColor: colour + "1A", fill: true, tension: 0.35, pointRadius: 4 });
    const instance = new Chart(ref.current, {
      type: "line",
      data: { labels: chart.labels, datasets: [line("Users", chart.users, "#2563EB"), line("Jobs", chart.jobs, "#F97316"), line("Applications", chart.applications, "#7C3AED")] },
      options: { responsive: true, maintainAspectRatio: false,
        plugins: { legend: { position: "top", labels: { usePointStyle: true, boxWidth: 8 } } },
        scales: { y: { beginAtZero: true, ticks: { precision: 0 } }, x: { grid: { display: false } } } },
    });
    return () => instance.destroy();
  }, [chart]);
  return <canvas ref={ref} id="overviewChart" role="img" aria-label="New users, jobs and applications each week" />;
}

// the two doughnut charts
function Donut({ id, label, data, palette }) {
  const ref = useRef(null);
  useEffect(() => {
    const instance = new Chart(ref.current, {
      type: "doughnut",
      data: { labels: data.labels, datasets: [{ data: data.values, backgroundColor: palette, borderWidth: 0 }] },
      options: { responsive: true, maintainAspectRatio: false, cutout: "68%", plugins: { legend: { display: false } } },
    });
    return () => instance.destroy();
  }, [data, palette]);
  return <canvas ref={ref} id={id} role="img" aria-label={label} />;
}

// core/admin/dashboard.html: Administrator dashboard. Every number comes from the database.
export default function AdminDashboard() {
  useTitle("Administrator Dashboard - KaziFlex");
  const { user } = useAuth();
  const { flash } = useFlash();
  const navigate = useNavigate();
  const { data: d, error, loading, reload } = useApi("/admin/dashboard/");
  if (loading && !d) return <Loading />;
  if (error) return <ErrorNote error={error} />;

  const moderate = async (job, action) => {
    if (action === "remove" && !window.confirm("Remove this job? The employer will be told.")) return;
    try {
      const updated = await api(`/admin/jobs/${job.id}/moderate/`, { method: "POST", body: { action } });
      flash("success", `'${updated.title}': ${updated.moderation_display}.`);
    } catch (err) { flash("danger", errorText(err)); }
    reload();
  };

  return (
    <>
      {/* ============ welcome banner ============ */}
      <section className="welcome-banner mb-4">
        <div className="welcome-text">
          <h1>Welcome back, <span>{user.name}</span>!</h1>
          <p>Manage the platform, monitor activity and keep KaziFlex growing.</p>
          <a href="#analytics" className="btn btn-accent"><i className="bi bi-bar-chart-fill me-1" /> View platform analytics <i className="bi bi-arrow-right ms-1" /></a>
        </div>
        <img src="/img/admin-banner.jpg" alt="" onError={(e) => { e.target.style.display = "none"; }} />
      </section>

      {/* ============ four number tiles ============ */}
      <div className="row g-3 mb-4">
        <div className="col-6 col-xl-3">
          <Link to="/portal/users" className="stat-tile tile-orange">
            <div className="d-flex align-items-center gap-3"><span className="tile-icon"><i className="bi bi-people-fill" /></span>
              <div><div className="tile-value">{intcomma(d.total_users)}</div><div className="tile-label">Total Users</div></div></div>
            <span className="tile-note">+{d.users_30d} in the last 30 days</span>
          </Link>
        </div>
        <div className="col-6 col-xl-3">
          <Link to="/portal/jobs" className="stat-tile tile-orange">
            <div className="d-flex align-items-center gap-3"><span className="tile-icon"><i className="bi bi-briefcase-fill" /></span>
              <div><div className="tile-value">{intcomma(d.job_count)}</div><div className="tile-label">Total Jobs</div></div></div>
            <span className="tile-note">+{d.jobs_30d} in the last 30 days</span>
          </Link>
        </div>
        <div className="col-6 col-xl-3">
          <Link to="/portal/jobs" className="stat-tile tile-orange">
            <div className="d-flex align-items-center gap-3"><span className="tile-icon"><i className="bi bi-check-lg" /></span>
              <div><div className="tile-value">{intcomma(d.active_jobs)}</div><div className="tile-label">Active Jobs</div></div></div>
            <span className="tile-note">{d.workers_hired} worker{pluralize(d.workers_hired)} hired</span>
          </Link>
        </div>
        <div className="col-6 col-xl-3">
          <a href="#revenue" className="stat-tile tile-orange">
            <div className="d-flex align-items-center gap-3"><span className="tile-icon"><i className="bi bi-wallet2" /></span>
              <div><div className="tile-value fs-4">{kes(d.total_revenue)}</div><div className="tile-label">Total Revenue</div></div></div>
            <span className="tile-note text-danger">{kes(d.revenue.fees_due)} still due</span>
          </a>
        </div>
      </div>

      {/* ============ needs attention ============ */}
      <div className="row g-3 mb-4">
        <div className="col-6 col-xl-3"><Link to="/portal/users?verified=no" className="text-reset"><StatCard icon="bi-person-check" label="Users to verify" value={d.unverified_count} tone="primary" /></Link></div>
        <div className="col-6 col-xl-3"><Link to="/portal/jobs?moderation=flagged" className="text-reset"><StatCard icon="bi-flag" label="Flagged jobs" value={d.flagged_jobs} tone="primary" /></Link></div>
        <div className="col-6 col-xl-3"><Link to="/portal/complaints?status=open" className="text-reset"><StatCard icon="bi-chat-left-text" label="Open complaints" value={d.open_complaints} tone="primary" /></Link></div>
        <div className="col-6 col-xl-3"><Link to="/portal/subscriptions?status=pending" className="text-reset"><StatCard icon="bi-credit-card" label="Subscriptions to activate" value={d.pending_subscriptions} tone="primary" /></Link></div>
      </div>

      {/* ============ overview chart + recent activity ============ */}
      <div className="row g-4 mb-4" id="analytics">
        <div className="col-xl-8">
          <div className="dash-card">
            <div className="d-flex justify-content-between align-items-center mb-2">
              <h2><i className="bi bi-bar-chart-fill" /> Platform Overview</h2>
              <span className="pill pill-grey">Last 5 weeks</span>
            </div>
            <div className="chart-box" style={{ height: "16rem" }}><OverviewChart chart={d.chart} /></div>
          </div>
        </div>
        <div className="col-xl-4">
          <div className="dash-card">
            <h2 className="mb-2"><i className="bi bi-lightning-charge-fill text-warning" /> Recent Activity</h2>
            {d.activity.length === 0 && <p className="text-secondary mb-0">Nothing has happened yet.</p>}
            <ShowMore limit={4} noun="updates">{d.activity.map((e, i) => (
              <div className="activity-item" key={i}>
                <span className={`activity-icon act-${e.tone}`}><i className={`bi ${e.icon}`} /></span>
                <div><strong>{e.title}</strong><small>{truncatechars(e.detail, 48)} &middot; {naturaltime(e.when)}</small></div>
              </div>
            ))}</ShowMore>
          </div>
        </div>
      </div>

      {/* ============ moderation queue + donuts ============ */}
      <div className="row g-4 mb-4">
        <div className="col-xl-6">
          <div className="dash-card">
            <div className="d-flex justify-content-between align-items-center mb-1">
              <h2><i className="bi bi-shield-check text-primary" /> Moderation Queue</h2>
              <Link className="small fw-semibold" to="/portal/jobs">View All &rarr;</Link>
            </div>
            <p className="small text-secondary mb-1">Flagged jobs come first, then the newest posts.</p>
            {d.queue.length === 0 && <p className="text-secondary mt-3 mb-0">No jobs to review right now.</p>}
            {d.queue.map((job) => (
              <div className="queue-row" key={job.id}>
                <Link className="queue-img" to={`/jobs/${job.id}`}><img src={job.image_url} alt={job.title} /></Link>
                <div className="queue-body">
                  <Link className="fw-bold text-navy" to={`/jobs/${job.id}`}>{job.title}</Link>
                  <div className="small text-secondary"><i className="bi bi-geo-alt" /> {job.location} &middot; {job.employer.business_name}</div>
                  <div className="small text-secondary">Posted {naturaltime(job.created_at)}{job.moderation === "flagged" && <span className="pill pill-warn ms-1">Flagged</span>}</div>
                </div>
                <div className="queue-actions">
                  {job.moderation === "flagged"
                    ? <button className="btn btn-success" onClick={() => moderate(job, "approve")}>Approve</button>
                    : <button className="btn btn-warning" onClick={() => moderate(job, "flag")}>Flag</button>}
                  <button className="btn btn-outline-danger" onClick={() => moderate(job, "remove")}>Remove</button>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="col-md-6 col-xl-3">
          <div className="dash-card">
            <h2 className="mb-3"><i className="bi bi-pie-chart-fill text-primary" /> Top Job Categories</h2>
            {d.category_rows.length > 0 ? (
              <>
                <div className="donut-wrap"><Donut id="categoryChart" label="Jobs by category" data={d.category_chart} palette={COLOURS} />
                  <div className="donut-center"><strong>{d.job_count}</strong><small>Jobs</small></div></div>
                <div className="mt-3">
                  {d.category_rows.map((row, i) => (
                    <div className="legend-row" key={row.name}><span className="dot" style={{ background: COLOURS[i % COLOURS.length] }} />{row.name}<span className="pct">{row.pct}%</span></div>
                  ))}
                </div>
              </>
            ) : <p className="text-secondary mb-0">No jobs posted yet.</p>}
          </div>
        </div>

        <div className="col-md-6 col-xl-3">
          <div className="dash-card">
            <h2 className="mb-3"><i className="bi bi-people-fill text-primary" /> User Breakdown</h2>
            <div className="donut-wrap"><Donut id="userChart" label="Workers, employers and admins" data={d.user_chart} palette={["#2563EB", "#F97316", "#16A34A"]} />
              <div className="donut-center"><strong>{d.total_users}</strong><small>Users</small></div></div>
            <div className="mt-3">
              <div className="legend-row"><span className="dot" style={{ background: "#2563EB" }} />Workers<span className="pct">{d.worker_count}</span></div>
              <div className="legend-row"><span className="dot" style={{ background: "#F97316" }} />Employers<span className="pct">{d.employer_count}</span></div>
              <div className="legend-row"><span className="dot" style={{ background: "#16A34A" }} />Admins<span className="pct">{d.admin_count}</span></div>
            </div>
          </div>
        </div>
      </div>

      {/* ============ revenue ============ */}
      <div id="revenue">
        <div className="perf-card">
          <h2 className="mb-3"><i className="bi bi-cash-coin text-success" /> Platform Revenue</h2>
          <div className="fact-grid mb-3">
            <div className="fact"><small>Posting fees paid</small><strong>{kes(d.revenue.fees_paid)}</strong></div>
            <div className="fact"><small>Posting fees due</small><strong className="text-danger">{kes(d.revenue.fees_due)}</strong></div>
            <div className="fact"><small>Subscriptions</small><strong>{kes(d.revenue.subscriptions)}</strong></div>
            <div className="fact"><small>Free first postings</small><strong>{d.free_postings}</strong></div>
          </div>
          <table className="table table-sm mb-0">
            <thead><tr><th>Month</th><th className="text-end">Charged postings</th><th className="text-end">Posting fees</th></tr></thead>
            <tbody>
              {d.by_month.length === 0 && <tr><td colSpan="3" className="text-secondary text-center py-3">No charged postings yet.</td></tr>}
              {d.by_month.map((m) => <tr key={m.month}><td>{dateFmt(m.month, "F Y")}</td><td className="text-end">{m.jobs}</td><td className="text-end">{kes(m.total)}</td></tr>)}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
