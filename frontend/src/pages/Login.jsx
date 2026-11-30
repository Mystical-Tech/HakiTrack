import { useState } from "react";
import { useLocation } from "react-router-dom";
import { useAuth } from "../AuthContext.jsx";

export default function Login() {
  const { login } = useAuth();
  const registered = useLocation().state?.registered;
  const [form, setForm] = useState({ username: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  async function submit(e) {
    e.preventDefault(); // stop the browser reloading the page
    setError("");
    setBusy(true);
    try {
      await login(form.username, form.password); // GuestOnly then redirects to "/"
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <div className="card shadow-sm auth-card">
      <div className="card-body">
        <h1 className="h4 mb-3">Log in</h1>
        {registered && <div className="alert alert-success">Account created. Log in.</div>}
        {error && <div className="alert alert-danger" role="alert">{error}</div>}
        <form onSubmit={submit}>
          <label className="form-label" htmlFor="username">Username</label>
          <input id="username" name="username" className="form-control mb-3" value={form.username} onChange={change} required />
          <label className="form-label" htmlFor="password">Password</label>
          <input id="password" name="password" type="password" className="form-control mb-3" value={form.password} onChange={change} required />
          <button className="btn btn-dark w-100" disabled={busy}>{busy ? "Please wait..." : "Log in"}</button>
        </form>
      </div>
    </div>
  );
}
