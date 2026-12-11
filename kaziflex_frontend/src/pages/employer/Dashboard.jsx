import { useEffect, useRef } from "react";
import { Link } from "react-router-dom";
import Chart from "chart.js/auto";
import { useApi, useTitle } from "../../hooks.js";
import { floatformat, intcomma, naturaltime } from "../../format.js";
import { ErrorNote, Loading } from "../../components/common.jsx";
import ShowMore from "../../components/ShowMore.jsx";

function PerformanceChart({ chart }) {
  const canvas = useRef(null);
  useEffect(() => {
    const instance = new Chart(canvas.current, {
      type: "line",
      data: {
        labels: chart.labels,
        datasets: [
          { label: "Jobs Posted", data: chart.posted, borderColor: "#2563EB", backgroundColor: "rgba(37,99,235,.10)", fill: true, tension: 0.35, pointRadius: 4 },
          { label: "Workers Hired", data: chart.hired, borderColor: "#F97316", backgroundColor: "rgba(249,115,22,.10)", fill: true, tension: 0.35, pointRadius: 4 },
        ],
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { position: "top", labels: { usePointStyle: true, boxWidth: 8 } } },
        scales: { y: { beginAtZero: true, ticks: { precision: 0 } }, x: { grid: { display: false } } },
      },
    });
    return () => instance.destroy();
  }, [chart]);
  return <canvas ref={canvas} id="performanceChart" aria-label="Jobs posted and workers hired each week" role="img" />;
}

const pillFor = (status) => (status === "applied" ? "pill-new" : status === "accepted" ? "pill-info" : status === "rejected" ? "pill-danger" : "pill-warn");

export default function EmployerDashboard() {
  useTitle("Employer Dashboard - KaziFlex");
  const { data, error, loading } = useApi("/employer/dashboard/");
  if (loading) return <Loading />;
  if (error) return <ErrorNote error={error} />;
  const d = data;

  return (
    <div className="dash-page">

      <section className="welcome-banner mb-4">
        <div className="welcome-text">
          <h1>Welcome back, <span>{d.profile.business_name}</span>!</h1>
          <p>Find skilled and reliable workers, anytime, anywhere.</p>
          <Link to="/employer/jobs/new" className="btn btn-accent btn-lg">Post a New Job <i className="bi bi-arrow-right ms-1" /></Link>
        </div>
        <img src="/img/dashboard-banner.jpg" alt="" onError={(e) => { e.target.style.display = "none"; }} />
      </section>

      {d.free_posting_available && (
        <div className="alert alert-success d-flex flex-wrap justify-content-between align-items-center gap-2">
          <span><i className="bi bi-gift-fill me-1" /> <strong>Your first job posting is free.</strong> Post a job and see how KaziFlex works.</span>
          <Link to="/employer/jobs/new" className="btn btn-success btn-sm">Post my free job</Link>
        </div>
      )}

      <div className="row g-3 mb-4">
        <div className="col-6 col-xl">
          <Link to="/employer/jobs" className="stat-tile tile-orange">
            <div className="d-flex align-items-center gap-3">
              <span className="tile-icon"><i className="bi bi-briefcase-fill" /></span>
              <div><div className="tile-value">{d.active_jobs}</div><div className="tile-label">Active Jobs</div></div>
            </div>
            <span className="tile-link">View Jobs &rarr;</span>
          </Link>
        </div>
        <div className="col-6 col-xl">
          <Link to="/employer/jobs?status=completed" className="stat-tile tile-orange">
            <div className="d-flex align-items-center gap-3">
              <span className="tile-icon"><i className="bi bi-check2-circle" /></span>
              <div><div className="tile-value">{d.completed_jobs}</div><div className="tile-label">Completed Jobs{d.completed_jobs ? <> &middot; <strong className="text-success">{d.completed_paid} paid</strong></> : null}</div></div>
            </div>
            <span className="tile-link">View Completed &rarr;</span>
          </Link>
        </div>
        <div className="col-6 col-xl">
          <Link to="/employer/jobs" className="stat-tile tile-orange">
            <div className="d-flex align-items-center gap-3">
              <span className="tile-icon"><i className="bi bi-people-fill" /></span>
              <div><div className="tile-value">{d.applications_received}</div><div className="tile-label">Applications{d.new_applications ? <> &middot; <strong className="text-danger">{d.new_applications} new</strong></> : null}</div></div>
            </div>
            <span className="tile-link">View Applicants &rarr;</span>
          </Link>
        </div>
        <div className="col-6 col-xl">
          <Link to="/employer/workforce" className="stat-tile tile-orange">
            <div className="d-flex align-items-center gap-3">
              <span className="tile-icon"><i className="bi bi-check-lg" /></span>
              <div><div className="tile-value">{d.workers_hired}</div><div className="tile-label">Hired Workers</div></div>
            </div>
            <span className="tile-link">View Workforce &rarr;</span>
          </Link>
        </div>
        <div className="col-6 col-xl">
          <Link to="/employer/payments" className="stat-tile tile-orange">
            <div className="d-flex align-items-center gap-3">
              <span className="tile-icon"><i className="bi bi-wallet2" /></span>
              <div><div className="tile-value fs-4">KES {intcomma(floatformat(d.total_spent, 0))}</div><div className="tile-label">Total Spent</div></div>
            </div>
            <span className="tile-link">View Payments &rarr;</span>
          </Link>
        </div>
      </div>

      <div className="row g-4 mb-4">

        <div className="col-xl-7">
          <div className="dash-card">
            <div className="d-flex justify-content-between align-items-center mb-2">
              <h2><i className="bi bi-graph-up" /> Your Job Performance</h2>
              <span className="pill pill-grey">Last 5 weeks</span>
            </div>
            <div className="row align-items-center g-2">
              <div className="col-md-9"><div className="chart-box"><PerformanceChart chart={d.chart} /></div></div>
              <div className="col-md-3">
                <div className="score-box">
                  <i className="bi bi-trophy-fill" />
                  {d.fill_rate !== null ? (
                    <>
                      <div className="score">{d.fill_rate}%</div>
                      <div className="small text-secondary">of the places you posted are filled</div>
                    </>
                  ) : <div className="small text-secondary mt-2">Post a job to see how many places you fill.</div>}
                </div>
              </div>
            </div>
          </div>
        </div>

        <div className="col-xl-5">
          <div className="dash-card">
            <div className="d-flex justify-content-between align-items-center mb-1">
              <h2><i className="bi bi-people" /> Recent Applicants</h2>
              <Link className="small fw-semibold" to="/employer/jobs">View All &rarr;</Link>
            </div>
            {d.recent_applications.length === 0 && <p className="text-secondary mt-3 mb-0">No applications yet. Once workers apply, they will show here.</p>}
            <ShowMore limit={4} noun="applicants">{d.recent_applications.map((a) => (
              <Link key={a.id} to={`/employer/jobs/${a.job.id}/applicants`} className="person-row">
                {a.worker.photo ? <img className="avatar avatar-sm" src={a.worker.photo} alt="" /> : <span className="avatar avatar-sm">{a.worker.name.slice(0, 1).toUpperCase()}</span>}
                <span className="flex-grow-1">
                  <strong>{a.worker.name}</strong>
                  <br /><small className="text-secondary"><i className="bi bi-geo-alt" /> {a.worker.location} &middot; {a.job.title}</small>
                </span>
                <span className="text-end">
                  <span className={`pill ${pillFor(a.status)}`}>{a.status === "applied" ? "New" : a.status_display}</span>
                  <br /><small className="text-secondary">{naturaltime(a.applied_at)}</small>
                </span>
              </Link>
            ))}</ShowMore>
          </div>
        </div>
      </div>

      <div className="promo-banner">
        <div><strong>Grow your business with KaziFlex</strong><span>Hire skilled and reliable workers, anytime.</span></div>
        <Link className="btn btn-accent btn-sm" to="/employer/subscription">Upgrade Plan <i className="bi bi-arrow-right" /></Link>
      </div>
    </div>
  );
}
