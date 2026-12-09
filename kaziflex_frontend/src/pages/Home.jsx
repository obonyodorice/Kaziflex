import { useEffect } from "react";
import { Link, useLocation } from "react-router-dom";
import { useApi, useTitle } from "../hooks.js";
import { floatformat, intcomma, pluralize } from "../format.js";
import JobCard from "../components/JobCard.jsx";
import ShareFab from "../components/ShareFab.jsx";
import ShowMore from "../components/ShowMore.jsx";
import { ErrorNote, Loading } from "../components/common.jsx";

// One Bootstrap accordion (same markup as before). items = [{ title, body, icon | step }]
function Accordion({ id, prefix, items, accent }) {
  return (
    <div className="accordion kf-accordion" id={id}>
      {items.map((it, i) => (
        <div className="accordion-item" key={i}>
          <h4 className="accordion-header">
            <button className="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target={`#${prefix}${i + 1}`} aria-expanded="false" aria-controls={`${prefix}${i + 1}`}>
              {it.icon ? <i className={`bi ${it.icon} me-3`} /> : <span className={`step-num step-num-sm ${accent ? "accent " : ""}me-3`}>{i + 1}</span>}{it.title}
            </button>
          </h4>
          <div id={`${prefix}${i + 1}`} className="accordion-collapse collapse" data-bs-parent={`#${id}`}><div className="accordion-body text-secondary">{it.body}</div></div>
        </div>
      ))}
    </div>
  );
}

const WORKER_STEPS = [
  { title: "Create a free account", body: "Sign up with your phone number and tell us the work you can do." },
  { title: "Browse jobs with photos", body: "See the kind of work, the pay, the place and how many positions are left." },
  { title: "Apply in one tap", body: "The employer receives your application and your profile." },
  { title: "Get notified", body: "You are told as soon as you are shortlisted, selected or not selected." },
];
const WORKER_WHY = [
  { icon: "bi-wallet2", title: "Free to join and apply", body: "Workers never pay to register, browse or apply." },
  { icon: "bi-image", title: "See the work first", body: "Every job shows a photo of the kind of work involved." },
  { icon: "bi-people", title: "Know your chances", body: "See how many places are filled and how many are left." },
  { icon: "bi-bell", title: "Never miss a reply", body: "Notifications tell you when an employer responds." },
];
const EMPLOYER_STEPS = [
  { title: "Post a job", body: "Say how many workers you need and what you will pay. You see the posting fee before you confirm." },
  { title: "Review applicants", body: "Check profiles, experience and ratings. Shortlist, accept or reject." },
  { title: "Fill exactly the places you need", body: "When every position is taken, the job closes to new applications automatically." },
  { title: "Manage your workforce", body: "Mark attendance, record payments and rate your workers." },
];
const EMPLOYER_WHY = [
  { icon: "bi-bullseye", title: "Hire the right number", body: "You can never accept more workers than the job needs." },
  { icon: "bi-star", title: "Know who you hire", body: "Profiles with experience, verification and past ratings." },
  { icon: "bi-clipboard-check", title: "Track your workforce", body: "Attendance and payment records for every worker." },
  { icon: "bi-cash-coin", title: "Clear costs", body: "The posting fee is shown before you publish." },
];

export default function Home() {
  useTitle("KaziFlex - Casual Jobs and Workers in Kenya");
  const { data, error, loading } = useApi("/home/");
  const { hash } = useLocation();

  // the navbar links to /#how-it-works and /#pricing: scroll there once the sections exist
  useEffect(() => {
    if (!data || !hash) return;
    const el = document.getElementById(hash.slice(1));
    if (el) el.scrollIntoView();
  }, [data, hash]);

  if (loading) return <Loading />;
  if (error) return <div className="container py-5"><ErrorNote error={error} /></div>;
  const { categories, featured_jobs: featuredJobs, fee_tiers: feeTiers, plans, testimonials } = data;

  return (
    <>
      {/* ============ HERO ============ */}
      <section className="hero hero-cover">
        <div className="hero-top">
          <img className="hero-bg" src="/img/hero.jpg" alt="" aria-hidden="true" fetchPriority="high" decoding="async" />
          <div className="container position-relative">
            <div className="row align-items-center gy-4">
              <div className="col-lg-7 hero-copy">
                <span className="section-eyebrow">Casual jobs across Kenya</span>
                <h1 className="mt-2">Find &amp; Hire Skilled Casual Workers <span>in Minutes</span></h1>
                <p className="fs-5 hero-lead mt-3 mb-4">Cleaners, plumbers, loaders, builders, gardeners and event staff. Workers find real jobs near them. Employers post a job and choose the people they need.</p>
                <div className="d-flex flex-wrap gap-2">
                  <Link to="/jobs" className="btn btn-accent btn-lg"><i className="bi bi-search me-1" /> Find Jobs</Link>
                  <Link to="/accounts/join/employer" className="btn btn-outline-light btn-lg"><i className="bi bi-person-plus me-1" /> Hire Workers</Link>
                </div>
                <p className="small hero-note mt-3 mb-0"><i className="bi bi-check-circle-fill text-success" /> Free for workers &nbsp; <i className="bi bi-check-circle-fill text-success" /> First job posting free for employers</p>
              </div>
            </div>
          </div>
        </div>

        <div className="container">
          <div className="trust-bar">
            <div className="row g-0">
              <div className="col-6 col-lg-3 trust-item"><i className="bi bi-lightning-charge-fill" /> Quick &amp; easy job posting</div>
              <div className="col-6 col-lg-3 trust-item"><i className="bi bi-patch-check-fill" /> Verified workers and employers</div>
              <div className="col-6 col-lg-3 trust-item"><i className="bi bi-geo-alt-fill" /> Search jobs by location</div>
              <div className="col-6 col-lg-3 trust-item"><i className="bi bi-receipt" /> Clear pay and payment records</div>
            </div>
          </div>
        </div>
      </section>

      {/* everything below the hero shares one soft gradient (see overrides.css), so the sections blend together */}
      <div className="home-flow">

      {/* ============ CATEGORIES ============ */}
      <section className="section">
        <div className="container">
          <div className="d-flex flex-wrap justify-content-between align-items-end mb-4 gap-2">
            <div>
              <span className="section-eyebrow">Browse by work type</span>
              <h2 className="section-title mt-1 mb-0">What kind of work are you looking for?</h2>
            </div>
            <Link to="/jobs" className="fw-semibold">See all jobs <i className="bi bi-arrow-right" /></Link>
          </div>
          <div className="row g-3 row-cols-2 row-cols-md-3 row-cols-lg-5">
            {categories.length === 0 && <p className="text-secondary">Job categories will appear here once they are added.</p>}
            <ShowMore limit={10} row noun="categories">{categories.map((c) => (
              <div className="col" key={c.id}>
                <Link className="category-tile" to={`/jobs?category=${c.id}`}>
                  <img src={c.image_url} alt={c.name} loading="lazy" />
                  <span className="label">
                    <strong><i className={`bi ${c.icon} me-1`} />{c.name}</strong>
                    <small>{c.open_jobs} open job{pluralize(c.open_jobs)}</small>
                  </span>
                </Link>
              </div>
            ))}</ShowMore>
          </div>
        </div>
      </section>

      {/* ============ HOW IT WORKS + WHY KAZIFLEX ============ */}
      <section className="section band-blue" id="how-it-works">
        <div className="container">
          <div className="text-center mb-4">
            <span className="section-eyebrow">How KaziFlex works</span>
            <h2 className="section-title mt-1">Simple for workers. Simple for employers.</h2>
          </div>
          <ul className="nav nav-pills kf-pills justify-content-center mb-4" id="howTabs" role="tablist">
            <li className="nav-item" role="presentation"><button className="nav-link active" id="how-workers-tab" data-bs-toggle="pill" data-bs-target="#how-workers" type="button" role="tab" aria-controls="how-workers" aria-selected="true"><i className="bi bi-person-workspace me-1" /> I'm a worker</button></li>
            <li className="nav-item" role="presentation"><button className="nav-link" id="how-employers-tab" data-bs-toggle="pill" data-bs-target="#how-employers" type="button" role="tab" aria-controls="how-employers" aria-selected="false"><i className="bi bi-building me-1" /> I'm an employer</button></li>
          </ul>
          <div className="tab-content">
            <div className="tab-pane fade show active" id="how-workers" role="tabpanel" aria-labelledby="how-workers-tab" tabIndex={0}>
              <div className="row g-4">
                <div className="col-lg-6">
                  <h3 className="h5 fw-bold text-navy mb-3">How it works for workers</h3>
                  <Accordion id="hwAcc" prefix="hw" items={WORKER_STEPS} />
                </div>
                <div className="col-lg-6">
                  <h3 className="h5 fw-bold text-navy mb-3">Why workers use KaziFlex</h3>
                  <Accordion id="wbAcc" prefix="wb" items={WORKER_WHY} />
                </div>
              </div>
            </div>
            <div className="tab-pane fade" id="how-employers" role="tabpanel" aria-labelledby="how-employers-tab" tabIndex={0}>
              <div className="row g-4">
                <div className="col-lg-6">
                  <h3 className="h5 fw-bold text-navy mb-3">How it works for employers</h3>
                  <Accordion id="heAcc" prefix="he" items={EMPLOYER_STEPS} accent />
                </div>
                <div className="col-lg-6">
                  <h3 className="h5 fw-bold text-navy mb-3">Why employers use KaziFlex</h3>
                  <Accordion id="ebAcc" prefix="eb" items={EMPLOYER_WHY} />
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ============ FEATURED JOBS ============ */}
      <section className="section">
        <div className="container">
          <div className="d-flex flex-wrap justify-content-between align-items-end mb-4 gap-2">
            <div>
              <span className="section-eyebrow">Open right now</span>
              <h2 className="section-title mt-1 mb-0">Featured job opportunities</h2>
            </div>
            <Link to="/jobs" className="fw-semibold">View all jobs <i className="bi bi-arrow-right" /></Link>
          </div>
          <div className="row g-4">
            {featuredJobs.length === 0 ? (
              <div className="col-12">
                <div className="panel text-center">
                  <i className="bi bi-briefcase fs-1 text-primary" />
                  <h3 className="h5 fw-bold mt-2">No open jobs yet</h3>
                  <p className="text-secondary">Be the first to post a job. Your first posting is free.</p>
                  <Link to="/accounts/join/employer" className="btn btn-accent">Post a Job</Link>
                </div>
              </div>
            ) : <ShowMore limit={3} row noun="jobs">{featuredJobs.map((job) => <div className="col-12 col-md-6 col-lg-4" key={job.id}><JobCard job={job} /></div>)}</ShowMore>}
          </div>
        </div>
      </section>

      {/* ============ PRICING ============ */}
      <section className="section band-blue" id="pricing">
        <div className="container">
          <div className="text-center mb-5">
            <span className="section-eyebrow">Employer pricing</span>
            <h2 className="section-title mt-1">Fair pricing that grows with your job</h2>
            <p className="section-lead mx-auto">The posting fee depends on how many workers you need. Workers' wages are separate and are never part of our fee. Workers use KaziFlex free of charge.</p>
          </div>

          <div className="row g-4">
            <div className="col-lg-4">
              <div className="price-card dark">
                <span className="badge text-bg-success mb-2">Try it free</span>
                <h3 className="h5 fw-bold">Introductory posting</h3>
                <div className="price">KES 0</div>
                <p className="text-light mb-3">Your first job posting is free, so you can see how KaziFlex works.</p>
                <Link to="/accounts/join/employer" className="btn btn-success w-100">Get started</Link>
              </div>
            </div>

            <div className="col-lg-4">
              <div className="price-card free">
                <h3 className="h5 fw-bold">Pay per job posting</h3>
                <p className="text-secondary small">Based on the number of workers you need:</p>
                {feeTiers.length === 0 && <p className="text-secondary small mb-0">Posting fees will be shown here.</p>}
                {feeTiers.map((tier) => <div className="tier-row" key={tier.id}><span>{tier.label}</span><strong>KES {intcomma(floatformat(tier.fee, 0))}</strong></div>)}
              </div>
            </div>

            <div className="col-lg-4">
              <div className="price-card dark">
                <h3 className="h5 fw-bold">Monthly subscriptions</h3>
                {plans.length === 0 && <p className="mb-0">Subscription plans will be shown here.</p>}
                {plans.map((plan, i) => (
                  <div key={plan.id} className={i < plans.length - 1 ? "pb-3 mb-3 border-bottom border-secondary" : ""}>
                    <div className="d-flex justify-content-between align-items-baseline">
                      <strong>{plan.name}</strong>
                      <span className="price fs-4">KES {intcomma(floatformat(plan.monthly_price, 0))}<small className="fs-6 fw-normal"> / month</small></span>
                    </div>
                    <ul>{plan.feature_list.map((f) => <li key={f}><i className="bi bi-check-circle-fill" />{f}</li>)}</ul>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ============ TESTIMONIALS (only shown when real ones have been added in the admin) ============ */}
      {testimonials.length > 0 && (
        <section className="section">
          <div className="container">
            <div className="text-center mb-5">
              <span className="section-eyebrow">What people say</span>
              <h2 className="section-title mt-1">Words from our community</h2>
            </div>
            <div className="row g-4">
              {testimonials.map((t) => (
                <div className="col-md-4" key={t.id}>
                  <div className="panel">
                    <div className="stars mb-2">{[0, 1, 2, 3, 4].map((n) => <i key={n} className="bi bi-star-fill" />)}</div>
                    <p className="quote">&ldquo;{t.quote}&rdquo;</p>
                    <div className="d-flex align-items-center gap-2 mt-3">
                      {t.photo ? <img className="avatar avatar-sm" src={t.photo} alt={t.name} /> : <span className="avatar avatar-sm">{t.name.slice(0, 1)}</span>}
                      <div><strong>{t.name}</strong><br /><small className="text-secondary">{t.description}</small></div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>
      )}

      {/* ============ FINAL CALL TO ACTION ============ */}
      <section className="section band-blue mt-5">
        <div className="container">
          <div className="cta-band text-center">
            <h2 className="fw-bold mb-2">Ready to get started?</h2>
            <p className="mb-4 opacity-75">Join KaziFlex today. It takes about two minutes.</p>
            <div className="d-flex flex-wrap justify-content-center gap-2">
              <Link to="/accounts/join/worker" className="btn btn-accent btn-lg">I want to find work</Link>
              <Link to="/accounts/join/employer" className="btn btn-outline-light btn-lg">I want to hire workers</Link>
            </div>
          </div>
        </div>
      </section>

      </div>{/* /home-flow */}

      {/* the small "Share KaziFlex" button (bottom right) */}
      <ShareFab />
    </>
  );
}
