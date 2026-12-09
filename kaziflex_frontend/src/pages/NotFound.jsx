import { Link } from "react-router-dom";
import { useTitle } from "../hooks.js";

export default function NotFound() {
  useTitle("Page not found - KaziFlex");
  return (
    <div className="container py-5 text-center">
      <i className="bi bi-compass fs-1 text-secondary" />
      <h1 className="h3 fw-bold text-navy mt-2">Page not found</h1>
      <p className="text-secondary">The page you are looking for does not exist.</p>
      <Link to="/" className="btn btn-primary">Back to home</Link>
    </div>
  );
}
