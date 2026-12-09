import { Link, useParams } from "react-router-dom";
import { useApi, useTitle } from "../hooks.js";
import { floatformat, naturaltime } from "../format.js";
import { Br, ErrorNote, Loading } from "../components/common.jsx";

const Stars = ({ score }) => [1, 2, 3, 4, 5].map((i) => <i key={i} className={`bi ${i <= score ? "bi-star-fill" : "bi-star"}`} />);

// accounts/worker_detail.html: an employer looking at a worker's profile and reviews.
export default function WorkerDetail() {
  const { id } = useParams();
  const { data, error, loading } = useApi(`/workers/${id}/`);
  useTitle(data ? `${data.worker.name} - KaziFlex` : "KaziFlex");
  if (loading) return <Loading />;
  if (error) return <ErrorNote error={error} />;
  const { worker, reviews, can_see_phone: canSeePhone } = data;
  const rating = worker.average_rating;

  return (
    <>
      <Link to="/employer/find-workers" className="small"><i className="bi bi-arrow-left" /> Back to Find Workers</Link>

      <div className="row g-4 mt-1">
        <div className="col-lg-4">
          <div className="portal-card text-center">
            {worker.photo
              ? <img className="avatar mb-3" style={{ width: "6rem", height: "6rem" }} src={worker.photo} alt={worker.name} />
              : <span className="avatar mb-3" style={{ width: "6rem", height: "6rem", fontSize: "2.2rem" }}>{worker.name.slice(0, 1).toUpperCase()}</span>}
            <h1 className="h5 fw-bold mb-1">{worker.name}{" "}
              {worker.is_verified && <i className="bi bi-patch-check-fill text-primary" title="Verified by KaziFlex" />}
            </h1>
            <p className="text-secondary mb-2"><i className="bi bi-geo-alt" /> {worker.location}</p>

            {rating ? (
              <>
                <div className="stars"><Stars score={Math.round(rating)} /></div>
                <small className="text-secondary">{floatformat(rating, 1)} out of 5</small>
              </>
            ) : <small className="text-secondary">No ratings yet</small>}

            <hr />
            <div className="row text-center">
              <div className="col-6"><div className="fs-4 fw-bold text-navy">{worker.jobs_completed}</div><small className="text-secondary">Jobs completed</small></div>
              <div className="col-6"><div className="fs-4 fw-bold text-navy">{worker.experience_years}</div><small className="text-secondary">Years' experience</small></div>
            </div>
            <hr />
            {worker.is_available ? <span className="badge text-bg-success">Available for work</span> : <span className="badge text-bg-secondary">Not available now</span>}
            {canSeePhone
              ? <p className="mt-3 mb-0"><i className="bi bi-telephone" /> <strong>{worker.phone}</strong></p>
              : <p className="small text-secondary mt-3 mb-0">The phone number is shown once this worker applies for one of your jobs.</p>}
          </div>
        </div>

        <div className="col-lg-8">
          <div className="portal-card mb-4">
            <h2 className="h6 fw-bold">Skills</h2>
            {worker.skills.length === 0 && <p className="text-secondary mb-0">This worker has not chosen any skills yet.</p>}
            {worker.skills.map((skill) => <span key={skill.id} className="badge text-bg-light border me-1 mb-1"><i className={`bi ${skill.icon}`} /> {skill.name}</span>)}
            {worker.bio && <><h2 className="h6 fw-bold mt-4">About</h2><p className="mb-0"><Br text={worker.bio} /></p></>}
          </div>

          <div className="portal-card">
            <h2 className="h6 fw-bold">Reviews from employers</h2>
            {reviews.length === 0 && <p className="text-secondary mb-0">No reviews yet.</p>}
            {reviews.map((review, i) => (
              <div key={review.id} className={`py-3 ${i < reviews.length - 1 ? "border-bottom" : ""}`}>
                <div className="d-flex justify-content-between">
                  <strong>{review.business_name}</strong>
                  <span className="stars"><Stars score={review.score} /></span>
                </div>
                <small className="text-secondary">{review.job_title} &middot; {naturaltime(review.created_at)}</small>
                {review.comment && <p className="mb-0 mt-1">{review.comment}</p>}
              </div>
            ))}
          </div>
        </div>
      </div>
    </>
  );
}
