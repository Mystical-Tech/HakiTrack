import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, download } from "../api.js";
import { useAuth } from "../AuthContext.jsx";
import StatusBadge from "../StatusBadge.jsx";

const NEXT = {
  assigned: ["investigating", "Start investigation"],
  investigating: ["resolved", "Mark as resolved"],
};
const CATEGORIES = [
  "Withholding client funds", "Negligence or delay", "Overcharging or fee dispute",
  "Misrepresentation or fraud", "Conflict of interest", "Professional conduct", "Other",
];
const when = (iso) => new Date(iso).toLocaleString("en-KE", { timeZone: "Africa/Nairobi" });

export default function ComplaintDetail() {
  const { id } = useParams(); // the number in /complaints/7
  const { user } = useAuth();
  const [complaint, setComplaint] = useState(null);
  const [people, setPeople] = useState([]);
  const [chosen, setChosen] = useState("");
  const [members, setMembers] = useState([]);
  const [hearing, setHearing] = useState({ tribunal_member: "", scheduled_for: "", venue: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const [billing, setBilling] = useState(null); // { fee, payments }
  const isOwner = user.role === "complainant";

  const loadBilling = useCallback(
    () => api(`/complaints/${id}/pay/`).then(setBilling).catch((e) => setError(e.message)),
    [id]
  );

  useEffect(() => {
    if (isOwner) loadBilling();
  }, [isOwner, loadBilling]);

  // While a payment waits for the PIN, ask Django every 3 seconds whether the callback arrived.
  const waiting = billing?.payments.find((p) => p.status === "pending");
  useEffect(() => {
    if (!waiting) return;
    const timer = setInterval(() => {
      api(`/payments/${waiting.id}/`).then((p) => {
        if (p.status !== "pending") {
          loadBilling();
          api(`/complaints/${id}/`).then(setComplaint); // the activity log gained a line
        }
      }).catch(() => {});
    }, 3000);
    return () => clearInterval(timer);
  }, [waiting?.id, id, loadBilling]);

  async function pay() {
    setError("");
    setBusy(true);
    try {
      await api(`/complaints/${id}/pay/`, { method: "POST", body: {} });
      await loadBilling();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    api(`/complaints/${id}/`).then(setComplaint).catch((e) => setError(e.message));
    if (user.role === "officer") {
      api("/investigators/").then(setPeople).catch((e) => setError(e.message));
      api("/tribunal-members/").then(setMembers).catch((e) => setError(e.message));
    }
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

      {user.role !== "complainant" && (
        <div className="card mb-3">
          <div className="card-body">
            <h2 className="h6">Case analysis <small className="text-muted">(a suggestion: staff decide)</small></h2>
            {complaint.ai_summary ? (
              <>
                <p className="mb-2">{complaint.ai_summary}</p>
                <p className="mb-2">
                  Category: <strong>{complaint.ai_category}</strong>{" "}
                  <small className="text-muted">({complaint.ai_source === "ai" ? "AI service" : "keyword rules"})</small>
                </p>
              </>
            ) : (
              <p className="text-muted">Not analysed yet.</p>
            )}
            {user.role === "officer" && (
              <div className="d-flex flex-wrap gap-2">
                <button className="btn btn-outline-dark" disabled={busy} onClick={() => act("analyse", {})}>
                  {complaint.ai_summary ? "Analyse again" : "Analyse complaint"}
                </button>
                {complaint.ai_summary && (
                  <select className="form-select w-auto" aria-label="Correct the category" value={complaint.ai_category}
                    onChange={(e) => act("category", { category: e.target.value })}>
                    {CATEGORIES.map((c) => <option key={c}>{c}</option>)}
                  </select>
                )}
              </div>
            )}
          </div>
        </div>
      )}

      {(complaint.hearings.length > 0 || (user.role === "officer" && complaint.status !== "submitted")) && (
        <div className="card mb-3">
          <div className="card-body">
            <h2 className="h6">Hearings</h2>
            {complaint.hearings.length === 0 && <p className="text-muted">None scheduled.</p>}
            <ul>
              {complaint.hearings.map((h) => (
                <li key={h.id}>{when(h.scheduled_for)} | {h.venue} | before {h.tribunal_member_name}</li>
              ))}
            </ul>
            {user.role === "officer" && complaint.status !== "submitted" && (
              <form className="row g-2" onSubmit={async (e) => {
                e.preventDefault();
                if (await act("hearing", hearing)) setHearing({ tribunal_member: "", scheduled_for: "", venue: "" });
              }}>
                <div className="col-12 col-md-4">
                  <select className="form-select" aria-label="Tribunal member" required value={hearing.tribunal_member}
                    onChange={(e) => setHearing({ ...hearing, tribunal_member: e.target.value })}>
                    <option value="">Tribunal member...</option>
                    {members.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
                  </select>
                </div>
                <div className="col-12 col-md-4">
                  <input type="datetime-local" className="form-control" aria-label="Hearing date and time" required
                    value={hearing.scheduled_for} onChange={(e) => setHearing({ ...hearing, scheduled_for: e.target.value })} />
                </div>
                <div className="col-12 col-md-4">
                  <input className="form-control" placeholder="Venue" aria-label="Venue" maxLength="150" required
                    value={hearing.venue} onChange={(e) => setHearing({ ...hearing, venue: e.target.value })} />
                </div>
                <div className="col-12"><button className="btn btn-outline-dark" disabled={busy}>Schedule hearing</button></div>
              </form>
            )}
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

      {isOwner && billing && (
        <div className="card mb-3">
          <div className="card-body">
            <h2 className="h6">Certified copies</h2>
            <p className="text-muted mb-2">Fee: KES {billing.fee}. Pay with M-Pesa; a prompt appears on your phone.</p>
            {billing.payments.map((p) => (
              <p key={p.id} className="mb-1">
                KES {p.amount}: <strong>{p.status_label}</strong>
                {p.mpesa_receipt && ` (receipt ${p.mpesa_receipt})`}
                {p.status === "failed" && p.result_desc && <small className="text-muted"> | {p.result_desc}</small>}
              </p>
            ))}
            {waiting ? (
              <p className="mb-0">Check your phone and enter your M-Pesa PIN...</p>
            ) : (
              <button className="btn btn-success mt-2" disabled={busy} onClick={pay}>
                {busy ? "Sending prompt..." : `Pay KES ${billing.fee} with M-Pesa`}
              </button>
            )}
          </div>
        </div>
      )}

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
