import { Link, Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./AuthContext.jsx";
import ComplaintDetail from "./pages/ComplaintDetail.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import NewComplaint from "./pages/NewComplaint.jsx";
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
  if (loading) return <p className="text-center mt-5">Loading...</p>;

  return (
    <>
      <nav className="navbar navbar-dark bg-dark">
        <div className="container">
          <Link className="navbar-brand" to="/">HakiTrack</Link>
          <div className="d-flex gap-2">
            {user ? (
              <button className="btn btn-outline-light btn-sm" onClick={logout}>Log out</button>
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
          <Route path="/login" element={<GuestOnly><Login /></GuestOnly>} />
          <Route path="/register" element={<GuestOnly><Register /></GuestOnly>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </>
  );
}
