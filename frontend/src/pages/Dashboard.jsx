import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../AuthContext.jsx";
import StatusBadge from "../StatusBadge.jsx";

const ROLE_NAMES = {
  complainant: "Complainant",
  officer: "Commission Officer",
  investigator: "Investigator",
  tribunal: "Tribunal Member",
};

export default function Dashboard() {
  const { user } = useAuth();
  const [complaints, setComplaints] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/complaints/").then(setComplaints).catch((e) => setError(e.message));
  }, []);

  const resolved = complaints?.filter((c) => c.status === "resolved").length ?? 0;
  const counts = [
    ["Total", complaints?.length ?? 0],
    ["Pending", (complaints?.length ?? 0) - resolved],
    ["Resolved", resolved],
  ];

  return (
    <div className="my-4">
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
        <div>
          <h1 className="h4 mb-1">Welcome, {user.first_name || user.username}</h1>
          <span className="badge text-bg-secondary">{ROLE_NAMES[user.role]}</span>
        </div>
        {user.role === "complainant" && <Link className="btn btn-dark" to="/complaints/new">File a complaint</Link>}
      </div>

      {error && <div className="alert alert-danger" role="alert">{error}</div>}
      {!complaints && !error && <p>Loading cases...</p>}

      {complaints && (
        <>
          <div className="row g-2 mb-3">
            {counts.map(([label, value]) => (
              <div className="col-4" key={label}>
                <div className="card text-center py-2">
                  <div className="h4 mb-0">{value}</div>
                  <small className="text-muted">{label}</small>
                </div>
              </div>
            ))}
          </div>

          {complaints.length === 0 ? (
            <p className="text-muted">No cases to show.</p>
          ) : (
            <div className="list-group">
              {complaints.map((c) => (
                <Link key={c.id} to={`/complaints/${c.id}`}
                  className="list-group-item list-group-item-action d-flex justify-content-between align-items-center gap-2">
                  <div>
                    <div className="fw-semibold">{c.subject}</div>
                    <small className="text-muted">{c.reference} | against {c.advocate_name}</small>
                  </div>
                  <StatusBadge complaint={c} />
                </Link>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
