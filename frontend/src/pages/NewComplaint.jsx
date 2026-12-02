import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api.js";

export default function NewComplaint() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ advocate_name: "", firm_name: "", subject: "", description: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const input = (name) => ({
    id: name, name, className: "form-control mb-3", value: form[name],
    onChange: (e) => setForm({ ...form, [name]: e.target.value }),
  });

  async function submit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const complaint = await api("/complaints/", { method: "POST", body: form });
      navigate(`/complaints/${complaint.id}`);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <div className="card shadow-sm my-4">
      <div className="card-body">
        <h1 className="h4 mb-1">File a complaint</h1>
        <p className="text-muted">Filing is free. You can attach evidence after submitting.</p>
        {error && <div className="alert alert-danger" role="alert">{error}</div>}
        <form onSubmit={submit}>
          <label className="form-label" htmlFor="advocate_name">Advocate's name</label>
          <input {...input("advocate_name")} maxLength="150" required />
          <label className="form-label" htmlFor="firm_name">Law firm (optional)</label>
          <input {...input("firm_name")} maxLength="150" />
          <label className="form-label" htmlFor="subject">Subject</label>
          <input {...input("subject")} maxLength="200" required />
          <label className="form-label" htmlFor="description">What happened?</label>
          <textarea {...input("description")} rows="6" maxLength="5000" required />
          <button className="btn btn-dark" disabled={busy}>{busy ? "Submitting..." : "Submit complaint"}</button>
        </form>
      </div>
    </div>
  );
}
