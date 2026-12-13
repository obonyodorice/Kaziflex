import { useEffect } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { homeFor, useAuth } from "./auth.jsx";
import { AdaptiveLayout, PortalLayout, PublicLayout, RequireRole } from "./components/Layouts.jsx";
import { Loading } from "./components/common.jsx";

import Home from "./pages/Home.jsx";
import JobList from "./pages/JobList.jsx";
import JobDetail from "./pages/JobDetail.jsx";
import { Login, Register } from "./pages/AuthPages.jsx";
import { EmployerProfile, WorkerProfile } from "./pages/Profile.jsx";
import Notifications from "./pages/Notifications.jsx";
import Complaint from "./pages/Complaint.jsx";
import Rate from "./pages/Rate.jsx";
import WorkerDetail from "./pages/WorkerDetail.jsx";
import NotFound from "./pages/NotFound.jsx";

import WorkerDashboard from "./pages/worker/Dashboard.jsx";
import WorkerJobs from "./pages/worker/MyJobs.jsx";

import EmployerDashboard from "./pages/employer/Dashboard.jsx";
import EmployerJobs from "./pages/employer/MyJobs.jsx";
import JobForm from "./pages/employer/JobForm.jsx";
import ConfirmJob from "./pages/employer/ConfirmJob.jsx";
import Applicants from "./pages/employer/Applicants.jsx";
import FindWorkers from "./pages/employer/FindWorkers.jsx";
import Workforce from "./pages/employer/Workforce.jsx";
import Attendance from "./pages/employer/Attendance.jsx";
import SimpleHome from "./pages/employer/SimpleHome.jsx";
import SimpleJob from "./pages/employer/SimpleJob.jsx";
import RecordPayment from "./pages/employer/RecordPayment.jsx";
import Subscription from "./pages/employer/Subscription.jsx";

import AdminDashboard from "./pages/admin/Dashboard.jsx";
import AdminUsers from "./pages/admin/Users.jsx";
import AdminJobs from "./pages/admin/Jobs.jsx";
import AdminSubscriptions from "./pages/admin/Subscriptions.jsx";
import AdminComplaints from "./pages/admin/Complaints.jsx";

function DashboardRedirect() {
  const { user, loading } = useAuth();
  if (loading) return <Loading />;
  return <Navigate to={homeFor(user)} replace />;
}

function ScrollToTop() {
  const { pathname, hash } = useLocation();
  useEffect(() => { if (!hash) window.scrollTo(0, 0); }, [pathname, hash]);
  return null;
}

function EmployerHome() {
  const { user } = useAuth();
  return user.one_time ? <SimpleHome /> : <EmployerDashboard />;
}

const only = (roles, page) => <RequireRole roles={roles}>{page}</RequireRole>;

export default function App() {
  return (
    <>
      <ScrollToTop />
      <Routes>

        <Route element={<PublicLayout />}>
          <Route path="/" element={<Home />} />
          <Route path="/accounts/login" element={<Login />} />
          <Route path="/accounts/join/:role" element={<Register />} />
          <Route path="/dashboard" element={<DashboardRedirect />} />
          <Route path="/accounts/dashboard" element={<DashboardRedirect />} />
          <Route path="*" element={<NotFound />} />
        </Route>

        <Route element={<AdaptiveLayout />}>
          <Route path="/jobs" element={<JobList />} />
          <Route path="/jobs/:id" element={<JobDetail />} />
        </Route>

        <Route element={<RequireRole><PortalLayout /></RequireRole>}>
          <Route path="/accounts/notifications" element={<Notifications />} />
          <Route path="/support/complaint" element={only(["worker", "employer"], <Complaint />)} />

          <Route path="/worker/dashboard" element={only(["worker"], <WorkerDashboard />)} />
          <Route path="/worker/jobs" element={only(["worker"], <WorkerJobs />)} />
          <Route path="/worker/jobs/active" element={only(["worker"], <WorkerJobs tab="active" />)} />
          <Route path="/worker/jobs/completed" element={only(["worker"], <WorkerJobs tab="completed" />)} />
          <Route path="/worker/applications/:id/rate" element={only(["worker"], <Rate />)} />
          <Route path="/accounts/worker/profile" element={only(["worker"], <WorkerProfile />)} />

          <Route path="/employer/dashboard" element={only(["employer"], <EmployerHome />)} />
          <Route path="/employer/jobs" element={only(["employer"], <EmployerJobs />)} />
          <Route path="/employer/jobs/new" element={only(["employer"], <JobForm />)} />
          <Route path="/employer/jobs/:id/edit" element={only(["employer"], <JobForm />)} />
          <Route path="/employer/jobs/:id/confirm" element={only(["employer"], <ConfirmJob />)} />
          <Route path="/employer/jobs/:id/applicants" element={only(["employer"], <Applicants />)} />
          <Route path="/employer/jobs/:id/manage" element={only(["employer"], <SimpleJob />)} />
          <Route path="/employer/find-workers" element={only(["employer"], <FindWorkers />)} />
          <Route path="/employer/workforce" element={only(["employer"], <Workforce mode="workforce" />)} />
          <Route path="/employer/payments" element={only(["employer"], <Workforce mode="payments" />)} />
          <Route path="/employer/payments/:id/new" element={only(["employer"], <RecordPayment />)} />
          <Route path="/employer/attendance" element={only(["employer"], <Attendance />)} />
          <Route path="/employer/applications/:id/rate" element={only(["employer"], <Rate />)} />
          <Route path="/employer/subscription" element={only(["employer"], <Subscription />)} />
          <Route path="/accounts/employer/profile" element={only(["employer"], <EmployerProfile />)} />
          <Route path="/accounts/worker/:id" element={only(["employer", "admin"], <WorkerDetail />)} />

          <Route path="/portal" element={only(["admin"], <AdminDashboard />)} />
          <Route path="/portal/users" element={only(["admin"], <AdminUsers />)} />
          <Route path="/portal/jobs" element={only(["admin"], <AdminJobs />)} />
          <Route path="/portal/subscriptions" element={only(["admin"], <AdminSubscriptions />)} />
          <Route path="/portal/complaints" element={only(["admin"], <AdminComplaints />)} />
        </Route>
      </Routes>
    </>
  );
}
