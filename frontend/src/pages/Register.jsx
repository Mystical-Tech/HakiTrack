import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api.js";

// One list instead of six copies of the same input markup.
const FIELDS = [
  ["first_name", "First name", "text"],
  ["last_name", "Last name", "text"],
  ["username", "Username", "text"],
  ["email", "Email", "email"],
  ["phone", "M-Pesa phone (2547XXXXXXXX)", "tel"],
  ["password", "Password (8 or more characters)", "password"],
];

export default function Register() {
  const navigate = useNavigate();
  const [form, setForm] = useState(Object.fromEntries(FIELDS.map(([name]) => [name, ""])));
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      await api("/auth/register/", { method: "POST", auth: false, body: form });
      navigate("/login", { state: { registered: true } });
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <div className="card shadow-sm auth-card">
      <div className="card-body">
        <h1 className="h4 mb-3">Create account</h1>
        {error && <div className="alert alert-danger" role="alert">{error}</div>}
        <form onSubmit={submit}>
          {FIELDS.map(([name, label, type]) => (
            <div className="mb-3" key={name}>
              <label className="form-label" htmlFor={name}>{label}</label>
              <input id={name} name={name} type={type} className="form-control" value={form[name]}
                onChange={(e) => setForm({ ...form, [name]: e.target.value })} required />
            </div>
          ))}
          <button className="btn btn-dark w-100" disabled={busy}>{busy ? "Please wait..." : "Register"}</button>
        </form>
      </div>
    </div>
  );
}
