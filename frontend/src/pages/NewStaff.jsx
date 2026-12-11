import { useState } from "react";
import { api } from "../api.js";

const FIELDS = [
  ["first_name", "First name", "text"],
  ["last_name", "Last name", "text"],
  ["username", "Username", "text"],
  ["email", "Email", "email"],
  ["phone", "Phone (2547XXXXXXXX)", "tel"],
  ["password", "Temporary password (8 or more characters)", "password"],
];
const EMPTY = { ...Object.fromEntries(FIELDS.map(([n]) => [n, ""])), role: "investigator" };

export default function NewStaff() {
  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState("");
  const [done, setDone] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setError("");
    setDone("");
    setBusy(true);
    try {
      await api("/auth/staff/", { method: "POST", body: form });
      setDone(`Account created for ${form.username}. Share the temporary password privately.`);
      setForm(EMPTY);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="card shadow-sm auth-card">
      <div className="card-body">
        <h1 className="h4 mb-3">Add staff account</h1>
        {done && <div className="alert alert-success" role="status">{done}</div>}
        {error && <div className="alert alert-danger" role="alert">{error}</div>}
        <form onSubmit={submit}>
          <label className="form-label" htmlFor="role">Role</label>
          <select id="role" className="form-select mb-3" value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
            <option value="investigator">Investigator</option>
            <option value="tribunal">Tribunal Member</option>
          </select>
          {FIELDS.map(([name, label, type]) => (
            <div className="mb-3" key={name}>
              <label className="form-label" htmlFor={name}>{label}</label>
              <input id={name} name={name} type={type} className="form-control" value={form[name]}
                onChange={(e) => setForm({ ...form, [name]: e.target.value })} required />
            </div>
          ))}
          <button className="btn btn-dark w-100" disabled={busy}>{busy ? "Please wait..." : "Create account"}</button>
        </form>
      </div>
    </div>
  );
}
