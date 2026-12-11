import { useEffect, useState } from "react";
import { Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { useAuth } from "./AuthContext.jsx";
import Footer from "./Footer.jsx";
import Logo from "./Logo.jsx";
import ComplaintDetail from "./pages/ComplaintDetail.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import NewComplaint from "./pages/NewComplaint.jsx";
import NewStaff from "./pages/NewStaff.jsx";
import Notifications from "./pages/Notifications.jsx";
import Reports from "./pages/Reports.jsx";
import { api } from "./api.js";
import Login from "./pages/Login.jsx";
import Register from "./pages/Register.jsx";

// Redirects visitors. This is convenience only: real security is Django's permissions.
function Private({ children }) {
  const { user } = useAuth();
  return user ? children : <Navigate to="/login" replace />;
}

function GuestOnly({ children }) {
  const { user } = useAuth();
  return user ? <Navigate to="/" replace /> : children;
}

export default function App() {
  const { user, loading, logout } = useAuth();
  const [unread, setUnread] = useState(0);
  const here = useLocation().pathname;

  // Ask for the unread count on every page change and every 30 seconds.
  useEffect(() => {
    if (!user) return;
    const check = () => api("/notifications/").then((d) => setUnread(d.unread)).catch(() => {});
    check();
    const timer = setInterval(check, 30000);
    return () => clearInterval(timer);
  }, [user, here]);

  if (loading) return <p className="text-center mt-5">Loading...</p>;

  return (
    <>
      <nav className="navbar navbar-dark bg-dark">
        <div className="container">
          <Link className="navbar-brand" to="/"><Logo /><span>HakiTrack<small>Advocates complaints case system</small></span></Link>
          <div className="d-flex gap-2">
            {user ? (
              <>
                {user.role === "officer" && <Link className="btn btn-outline-light btn-sm" to="/staff">Add staff</Link>}
                {user.role === "officer" && <Link className="btn btn-outline-light btn-sm" to="/reports">Reports</Link>}
                <Link className="btn btn-outline-light btn-sm" to="/notifications">
                  Notifications{unread > 0 && <span className="badge text-bg-danger ms-1">{here === "/notifications" ? 0 : unread}</span>}
                </Link>
                <button className="btn btn-outline-light btn-sm" onClick={logout}>Log out</button>
              </>
            ) : (
              <>
                <Link className="btn btn-outline-light btn-sm" to="/login">Log in</Link>
                <Link className="btn btn-light btn-sm" to="/register">Register</Link>
              </>
            )}
          </div>
        </div>
      </nav>
      <main className="container">
        <Routes>
          <Route path="/" element={<Private><Dashboard /></Private>} />
          <Route path="/complaints/new" element={<Private><NewComplaint /></Private>} />
          <Route path="/complaints/:id" element={<Private><ComplaintDetail /></Private>} />
          <Route path="/notifications" element={<Private><Notifications /></Private>} />
          <Route path="/reports" element={<Private><Reports /></Private>} />
          <Route path="/staff" element={<Private><NewStaff /></Private>} />
          <Route path="/login" element={<GuestOnly><Login /></GuestOnly>} />
          <Route path="/register" element={<GuestOnly><Register /></GuestOnly>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
      <Footer />
    </>
  );
}
