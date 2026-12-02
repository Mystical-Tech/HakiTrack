import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, download } from "../api.js";
import { useAuth } from "../AuthContext.jsx";
import StatusBadge from "../StatusBadge.jsx";

const NEXT = {
  assigned: ["investigating", "Start investigation"],
  investigating: ["resolved", "Mark as resolved"],
};
const when = (iso) => new Date(iso).toLocaleString("en-KE", { timeZone: "Africa/Nairobi" });

export default function ComplaintDetail() {
  const { id } = useParams(); // the number in /complaints/7
  const { user } = useAuth();
  const [complaint, setComplaint] = useState(null);
  const [people, setPeople] = useState([]);
  const [chosen, setChosen] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api(`/complaints/${id}/`).then(setComplaint).catch((e) => setError(e.message));
    if (user.role === "officer") api("/investigators/").then(setPeople).catch((e) => setError(e.message));
  }, [id, user.role]);

  // Every action replies with the updated complaint, so one helper handles all three.
  async function act(path, body) {
    setError("");
    setBusy(true);
    try {
      setComplaint(await api(`/complaints/${id}/${path}/`, { method: "POST", body }));
      return true;
    } catch (e) {
      setError(e.message);
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function upload(e) {
    e.preventDefault();
    const form = e.target;
    if (await act("evidence", new FormData(form))) form.reset();
  }

  if (!complaint) {
    return error
      ? <div className="alert alert-danger mt-4" role="alert">{error} <Link to="/">Back to cases</Link></div>
      : <p className="mt-4">Loading...</p>;
  }

  const open = complaint.status !== "resolved";
  const canUpload = open && ["complainant", "investigator"].includes(user.role);
  const next = user.role === "investigator" && NEXT[complaint.status];

  return (
    <div className="my-4">
      <Link to="/">&larr; All cases</Link>
      {error && <div className="alert alert-danger mt-2" role="alert">{error}</div>}

      <div className="card my-3">
        <div className="card-body">
          <div className="d-flex justify-content-between gap-2">
            <h1 className="h4">{complaint.subject}</h1>
            <div><StatusBadge complaint={complaint} /></div>
          </div>
          <p className="text-muted mb-2">
            {complaint.reference} | against {complaint.advocate_name}
            {complaint.firm_name && `, ${complaint.firm_name}`}
          </p>
          <p style={{ whiteSpace: "pre-wrap" }}>{complaint.description}</p>
          <p className="mb-0">
            Filed by <strong>{complaint.complainant_name}</strong> | Investigator:{" "}
            <strong>{complaint.investigator_name || "not yet assigned"}</strong>
          </p>
          {next && (
            <button className="btn btn-dark mt-3" disabled={busy} onClick={() => act("status", { status: next[0] })}>
              {next[1]}
            </button>
          )}
        </div>
      </div>

      {user.role === "officer" && open && (
        <div className="card mb-3">
          <div className="card-body">
            <h2 className="h6">Assign an investigator</h2>
            <div className="d-flex gap-2">
              <select className="form-select" aria-label="Investigator" value={chosen} onChange={(e) => setChosen(e.target.value)}>
                <option value="">Choose...</option>
                {people.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select>
              <button className="btn btn-dark" disabled={!chosen || busy} onClick={() => act("assign", { investigator: chosen })}>
                Assign
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="card mb-3">
        <div className="card-body">
          <h2 className="h6">Evidence</h2>
          {complaint.evidence.length === 0 && <p className="text-muted">No files yet.</p>}
          <ul className="list-unstyled">
            {complaint.evidence.map((item) => (
              <li key={item.id}>
                <button className="btn btn-link p-0 text-break"
                  onClick={() => download(`/evidence/${item.id}/download/`, item.original_name).catch((e) => setError(e.message))}>
                  {item.original_name}
                </button>
              </li>
            ))}
          </ul>
          {canUpload && (
            <form className="d-flex flex-wrap gap-2" onSubmit={upload}>
              <input type="file" name="file" className="form-control" accept=".pdf,.png,.jpg,.jpeg,.docx" aria-label="Evidence file" required />
              <button className="btn btn-outline-dark" disabled={busy}>Upload (max 5 MB)</button>
            </form>
          )}
        </div>
      </div>

      <div className="card">
        <div className="card-body">
          <h2 className="h6">Activity log</h2>
          <ul className="mb-0">
            {complaint.activity.map((a) => (
              <li key={a.id}>{a.action} <small className="text-muted">by {a.actor}, {when(a.created_at)}</small></li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
