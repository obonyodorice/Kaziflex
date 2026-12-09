import { useEffect } from "react";
import { Link, Navigate, Outlet, useLocation, useNavigate } from "react-router-dom";
import { Offcanvas } from "bootstrap";
import { api } from "../api.js";
import { homeFor, useAuth } from "../auth.jsx";
import { Loading, Logo, Messages } from "./common.jsx";

const year = () => new Date().getFullYear();

// ------------------------------------------------------------------ includes/navbar.html
function Navbar() {
  const { user } = useAuth();
  const { pathname } = useLocation();
  const onHome = pathname === "/";
  const onJobs = pathname === "/jobs" || pathname.startsWith("/jobs/");
  return (
    <nav className="navbar navbar-expand-lg kf-navbar sticky-top" aria-label="Main navigation">
      <div className="container">
        <Link className="kf-brand" to="/"><Logo /><span>KaziFlex</span></Link>
        <button className="navbar-toggler border-0" type="button" data-bs-toggle="collapse" data-bs-target="#publicNav" aria-controls="publicNav" aria-expanded="false" aria-label="Open menu">
          <span className="navbar-toggler-icon" />
        </button>
        <div className="collapse navbar-collapse" id="publicNav">
          <ul className="navbar-nav mx-lg-auto mb-2 mb-lg-0">
            <li className="nav-item"><Link className={`nav-link ${onHome ? "active" : ""}`} aria-current={onHome ? "page" : undefined} to="/">Home</Link></li>
            <li className="nav-item"><Link className={`nav-link ${onJobs ? "active" : ""}`} aria-current={onJobs ? "page" : undefined} to="/jobs">Find Jobs</Link></li>
            <li className="nav-item"><Link className="nav-link" to="/#how-it-works">How It Works</Link></li>
            <li className="nav-item"><Link className="nav-link" to="/#pricing">For Employers</Link></li>
          </ul>
          <div className="d-flex gap-2 align-items-center">
            {user ? (
              <Link className="btn btn-primary" to={homeFor(user)}><i className="bi bi-speedometer2 me-1" /> My Dashboard</Link>
            ) : (
              <>
                <Link className="btn btn-outline-primary" to="/accounts/login">Log in</Link>
                <div className="dropdown">
                  <button className="btn btn-primary dropdown-toggle" type="button" data-bs-toggle="dropdown" aria-expanded="false">Sign up</button>
                  <ul className="dropdown-menu dropdown-menu-end shadow border-0">
                    <li><Link className="dropdown-item py-2" to="/accounts/join/worker"><i className="bi bi-person-workspace me-2" />I want to find work</Link></li>
                    <li><Link className="dropdown-item py-2" to="/accounts/join/employer"><i className="bi bi-building me-2" />I want to hire workers</Link></li>
                  </ul>
                </div>
              </>
            )}
          </div>
        </div>
      </div>
    </nav>
  );
}

// ------------------------------------------------------------------ includes/footer.html
function Footer() {
  return (
    <footer className="kf-footer">
      <div className="container">
        <div className="row gy-4">
          <div className="col-lg-5">
            <Link className="kf-brand mb-3" to="/"><Logo /><span>KaziFlex</span></Link>
            <p className="mb-0" style={{ maxWidth: "24rem" }}>A Kenyan marketplace that connects people looking for casual, hands-on jobs with employers who need reliable workers.</p>
          </div>
          <div className="col-6 col-lg-2 offset-lg-1">
            <h6>For workers</h6>
            <ul>
              <li><Link to="/jobs">Find jobs</Link></li>
              <li><Link to="/accounts/join/worker">Create free account</Link></li>
            </ul>
          </div>
          <div className="col-6 col-lg-2">
            <h6>For employers</h6>
            <ul>
              <li><Link to="/accounts/join/employer">Hire workers</Link></li>
              <li><Link to="/#pricing">Pricing</Link></li>
            </ul>
          </div>
          <div className="col-lg-2">
            <h6>Account</h6>
            <ul>
              <li><Link to="/accounts/login">Log in</Link></li>
              <li><Link to="/#how-it-works">How it works</Link></li>
            </ul>
          </div>
        </div>
        <hr className="border-secondary-subtle my-4" />
        <div className="d-flex flex-column flex-md-row justify-content-between small">
          <span>&copy; {year()} KaziFlex. All rights reserved.</span>
          <span><i className="bi bi-heart-fill text-warning" /> Building a more productive Kenya together</span>
        </div>
      </div>
    </footer>
  );
}

// ------------------------------------------------------------------ base.html (public pages)
export function PublicLayout() {
  useEffect(() => { document.body.className = ""; }, []);
  return (
    <>
      <a className="visually-hidden-focusable skip-link" href="#main">Skip to main content</a>
      <Navbar />
      <Messages />
      <main id="main" tabIndex={-1}><Outlet /></main>
      <Footer />
    </>
  );
}

// ------------------------------------------------------------------ includes/sidebar.html
// `starts` = the page addresses that make a link "active" (the template compared Django view names).
function SideLink({ to, icon, children, starts, badge }) {
  const { pathname } = useLocation();
  const path = pathname.length > 1 ? pathname.replace(/\/$/, "") : pathname;
  const active = (starts || [to]).some((p) => (p instanceof RegExp ? p.test(path) : path === p));
  return (
    <Link className={`side-link ${active ? "active" : ""}`} to={to}>
      <i className={`bi ${icon}`} /> {children}
      {badge ? <span className="badge rounded-pill bg-danger ms-auto">{badge}</span> : null}
    </Link>
  );
}

function Sidebar() {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const unread = user.unread_notifications;
  const initial = (user.shown_name || "").slice(0, 1).toUpperCase();
  const logout = async () => { await signOut(); navigate("/"); };

  return (
    <aside className="portal-sidebar">
      <div className="offcanvas-lg offcanvas-start portal-offcanvas" tabIndex={-1} id="portalSidebar" aria-label="Main menu">
        <div className="offcanvas-header d-lg-none justify-content-end">
          <button type="button" className="btn-close btn-close-white" data-bs-dismiss="offcanvas" data-bs-target="#portalSidebar" aria-label="Close" />
        </div>

        <nav className="offcanvas-body">
          <Link className="side-brand" to={homeFor(user)}>
            <Logo />
            <span><strong>Kazi<span>Flex</span></strong><small>Work &bull; Hire &bull; Grow</small></span>
          </Link>

          <div className="side-user">
            {user.picture ? <img className="avatar" src={user.picture} alt="" /> : <span className="avatar">{initial}</span>}
            <div>
              <strong>{user.shown_name}</strong>
              {user.is_platform_admin ? <small className="muted">Administrator</small>
                : user.is_verified ? <small><i className="bi bi-patch-check-fill" /> Verified {user.role_display}</small>
                : <small className="muted">{user.role_display} &middot; not verified yet</small>}
            </div>
          </div>

          {user.is_employer ? (
            <>
              <SideLink to="/employer/dashboard" icon="bi-house-door-fill">Dashboard</SideLink>
              <SideLink to="/employer/jobs/new" icon="bi-plus-circle" starts={["/employer/jobs/new", /^\/employer\/jobs\/\d+\/confirm$/]}>Post a Job</SideLink>
              <SideLink to="/employer/jobs" icon="bi-briefcase" starts={["/employer/jobs", /^\/employer\/jobs\/\d+\/(applicants|edit)$/]}>My Jobs &amp; Applicants</SideLink>
              <SideLink to="/employer/find-workers" icon="bi-search" starts={["/employer/find-workers", /^\/accounts\/worker\/\d+$/]}>Find Workers</SideLink>
              <SideLink to="/employer/workforce" icon="bi-people">My Workforce</SideLink>
              <SideLink to="/employer/attendance" icon="bi-calendar-check" starts={["/employer/attendance", "/employer/payments", /^\/employer\/payments\/\d+\/new$/]}>Attendance &amp; Payments</SideLink>
              <SideLink to="/accounts/notifications" icon="bi-bell" badge={unread}>Notifications</SideLink>
              <SideLink to="/accounts/employer/profile" icon="bi-building">Business Profile</SideLink>
            </>
          ) : user.is_worker ? (
            <>
              <SideLink to="/worker/dashboard" icon="bi-house-door-fill">Home</SideLink>
              <SideLink to="/jobs" icon="bi-search" starts={["/jobs", /^\/jobs\/\d+$/]}>Find Jobs</SideLink>
              <SideLink to="/worker/jobs" icon="bi-briefcase" starts={["/worker/jobs", "/worker/jobs/active", "/worker/jobs/completed"]}>My Jobs</SideLink>
              <SideLink to="/accounts/notifications" icon="bi-bell" badge={unread}>Notifications</SideLink>
              <SideLink to="/accounts/worker/profile" icon="bi-person">My Profile</SideLink>
            </>
          ) : (
            <>
              <SideLink to="/portal" icon="bi-house-door-fill">Dashboard</SideLink>
              <SideLink to="/portal/users" icon="bi-people">Users</SideLink>
              <SideLink to="/portal/jobs" icon="bi-briefcase">Jobs</SideLink>
              <SideLink to="/portal/subscriptions" icon="bi-credit-card">Subscriptions</SideLink>
              <SideLink to="/portal/complaints" icon="bi-flag">Complaints</SideLink>
              <SideLink to="/accounts/notifications" icon="bi-bell" badge={unread}>Notifications</SideLink>
              <a className="side-link" href="/django-admin/"><i className="bi bi-gear" /> Django admin</a>
            </>
          )}

          <div className="side-bottom">
            {user.is_employer ? (
              <div className="side-promo">
                <strong><i className="bi bi-gem text-warning" /> Upgrade to a plan</strong>
                <p>Post more jobs for one monthly price.</p>
                <Link className="btn btn-accent btn-sm" to="/employer/subscription">View plans <i className="bi bi-arrow-right" /></Link>
              </div>
            ) : user.is_worker ? (
              <div className="side-promo">
                <strong><i className="bi bi-life-preserver text-warning" /> Need help?</strong>
                <p>Tell us if something went wrong.</p>
                <Link className="btn btn-accent btn-sm" to="/support/complaint">Report a problem <i className="bi bi-arrow-right" /></Link>
              </div>
            ) : null}
            <button type="button" className="side-link side-logout" onClick={logout}><i className="bi bi-box-arrow-right" /> Log out</button>
          </div>
        </nav>
      </div>
    </aside>
  );
}

// ------------------------------------------------------------------ includes/portal_topbar.html
function Topbar() {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const unread = user.unread_notifications;
  const initial = (user.shown_name || "").slice(0, 1).toUpperCase();
  const search = (e, path) => { e.preventDefault(); const q = new FormData(e.currentTarget).get("q"); navigate(q ? `${path}?q=${encodeURIComponent(q)}` : path); };
  const logout = async () => { await signOut(); navigate("/"); };

  const searchBox = (path, placeholder, label) => (
    <form className="topbar-search d-none d-md-block flex-grow-1" onSubmit={(e) => search(e, path)} role="search">
      <i className="bi bi-search" /><input type="search" name="q" placeholder={placeholder} aria-label={label} />
    </form>
  );

  return (
    <header className="portal-topbar">
      <div className="d-flex align-items-center gap-2 gap-md-3 px-3 px-lg-4" style={{ height: "4.25rem" }}>
        <button className="btn btn-light d-lg-none" type="button" data-bs-toggle="offcanvas" data-bs-target="#portalSidebar" aria-controls="portalSidebar" aria-label="Open menu">
          <i className="bi bi-list fs-5" />
        </button>
        <Link className="kf-brand d-lg-none" to={homeFor(user)}><Logo /></Link>

        {user.is_employer ? searchBox("/employer/find-workers", "Search for workers...", "Search for workers")
          : user.is_worker ? searchBox("/jobs", "Search for jobs...", "Search for jobs")
          : user.is_platform_admin ? searchBox("/portal/users", "Search users by name or phone...", "Search users") : null}

        <div className="ms-auto d-flex align-items-center gap-2">
          {user.is_employer ? (
            <Link className="btn btn-accent btn-sm d-none d-sm-inline-flex" to="/employer/jobs/new"><i className="bi bi-plus-lg me-1" /> Post a Job</Link>
          ) : user.is_worker ? (
            <Link className="btn btn-accent btn-sm d-none d-sm-inline-flex" to="/jobs"><i className="bi bi-search me-1" /> Find Jobs</Link>
          ) : null}

          <Link className="btn btn-light position-relative" to="/accounts/notifications" aria-label="Notifications">
            <i className="bi bi-bell fs-5" />
            {unread ? <span className="position-absolute top-0 start-100 translate-middle badge rounded-pill bg-danger">{unread}</span> : null}
          </Link>

          <div className="dropdown">
            <button className="btn btn-light d-flex align-items-center gap-2" type="button" data-bs-toggle="dropdown" aria-expanded="false">
              <span className="avatar avatar-sm">{initial}</span>
              <span className="d-none d-md-inline fw-semibold">{user.shown_name}</span>
            </button>
            <ul className="dropdown-menu dropdown-menu-end shadow border-0">
              <li><span className="dropdown-item-text small text-muted">{user.role_display}{user.is_verified && <> &middot; <i className="bi bi-patch-check-fill text-primary" /> Verified</>}</span></li>
              <li><hr className="dropdown-divider" /></li>
              {user.is_employer ? (
                <>
                  <li><Link className="dropdown-item" to="/accounts/employer/profile"><i className="bi bi-building me-2" />Business profile</Link></li>
                  <li><Link className="dropdown-item" to="/employer/subscription"><i className="bi bi-credit-card me-2" />Subscription and fees</Link></li>
                </>
              ) : user.is_worker ? (
                <li><Link className="dropdown-item" to="/accounts/worker/profile"><i className="bi bi-person me-2" />My profile</Link></li>
              ) : null}
              {!user.is_platform_admin && <li><Link className="dropdown-item" to="/support/complaint"><i className="bi bi-flag me-2" />Report a problem</Link></li>}
              <li><hr className="dropdown-divider" /></li>
              <li><button className="dropdown-item text-danger" type="button" onClick={logout}><i className="bi bi-box-arrow-right me-2" />Log out</button></li>
            </ul>
          </div>
        </div>
      </div>
    </header>
  );
}

// ------------------------------------------------------------------ portal_base.html (dashboard layout)
export function PortalLayout() {
  const { user, setUnread } = useAuth();
  const { pathname } = useLocation();

  useEffect(() => { document.body.className = "portal-body"; return () => { document.body.className = ""; }; }, []);

  // moving to another page closes the phone menu, and refreshes the notification count (the old context processor)
  useEffect(() => {
    const menu = document.getElementById("portalSidebar");
    if (menu && menu.classList.contains("show")) Offcanvas.getOrCreateInstance(menu).hide();
    api("/notifications/").then((d) => setUnread(d.unread)).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pathname]);

  return (
    <>
      <a className="visually-hidden-focusable skip-link" href="#main">Skip to main content</a>
      <div className="portal">
        <Sidebar />
        <div className="portal-main">
          <Topbar />
          <main id="main" tabIndex={-1}>
            <div className="px-3 px-lg-4 py-4">
              <Messages />
              <Outlet />
            </div>
          </main>
        </div>
      </div>
    </>
  );
}

// ------------------------------------------------------------------ accounts/decorators.py
// <RequireRole roles={["worker"]}> keeps everyone else out, exactly like @worker_required.
export function RequireRole({ roles, children }) {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <Loading />;
  if (!user) return <Navigate to={`/accounts/login?next=${encodeURIComponent(location.pathname)}`} replace />;
  if (roles && !roles.includes(user.role)) return <Navigate to={homeFor(user)} replace />;
  return children;
}

// ------------------------------------------------------------------ {% extends request.user.is_authenticated|yesno:"portal_base.html,base.html" %}
// Pages like "Find Jobs", a job page, login and the profile forms look different for visitors and signed-in people.
export function AdaptiveLayout() {
  const { user, loading } = useAuth();
  if (loading) return <Loading />;
  return user ? <PortalLayout /> : <PublicLayout />;
}
