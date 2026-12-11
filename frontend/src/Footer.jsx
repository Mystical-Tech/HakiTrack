import { Link } from "react-router-dom";
import { useAuth } from "./AuthContext.jsx";
import Logo from "./Logo.jsx";

export default function Footer() {
  const { user } = useAuth();
  return (
    <footer className="site-footer">
      <div className="container">
        <div className="row g-4 py-4">
          <div className="col-12 col-md-5">
            <div className="d-flex align-items-center gap-2 mb-2">
              <Logo size={26} /> <strong>HakiTrack</strong>
            </div>
            <p className="mb-0 small">
              A case management system for complaints against advocates: file online, track progress,
              and keep every step on record.
            </p>
          </div>
          <div className="col-6 col-md-3">
            <h2 className="footer-heading">Quick links</h2>
            <ul className="list-unstyled small mb-0">
              {user ? (
                <>
                  <li><Link to="/">My cases</Link></li>
                  <li><Link to="/notifications">Notifications</Link></li>
                  {user.role === "officer" && <li><Link to="/reports">Reports</Link></li>}
                </>
              ) : (
                <>
                  <li><Link to="/login">Log in</Link></li>
                  <li><Link to="/register">Create account</Link></li>
                </>
              )}
            </ul>
          </div>
          <div className="col-6 col-md-4">
            <h2 className="footer-heading">Good to know</h2>
            <ul className="list-unstyled small mb-0">
              <li>Filing a complaint is free</li>
              <li>Certified copies: KES 100 via M-Pesa</li>
              <li>Evidence is stored privately</li>
            </ul>
          </div>
        </div>
        <div className="footer-bottom small">
          &copy; {new Date().getFullYear()} HakiTrack &middot; Built with Django, React and M-Pesa Daraja &middot; Student project, eMobilis Full-Stack Course
        </div>
      </div>
    </footer>
  );
}
