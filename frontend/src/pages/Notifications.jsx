import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";

export default function Notifications() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/notifications/")
      .then(async (result) => {
        setData(result); // show what was unread first, then mark everything read
        if (result.unread) await api("/notifications/read/", { method: "POST", body: {} });
      })
      .catch((e) => setError(e.message));
  }, []);

  return (
    <div className="my-4">
      <h1 className="h4 mb-3">Notifications</h1>
      {error && <div className="alert alert-danger" role="alert">{error}</div>}
      {data && data.items.length === 0 && <p className="text-muted">Nothing yet.</p>}
      <div className="list-group">
        {data?.items.map((n) => (
          <Link key={n.id} to={n.complaint ? `/complaints/${n.complaint}` : "/"}
            className={`list-group-item list-group-item-action ${n.is_read ? "" : "fw-semibold"}`}>
            {n.message}
            <div><small className="text-muted">{new Date(n.created_at).toLocaleString("en-KE", { timeZone: "Africa/Nairobi" })}</small></div>
          </Link>
        ))}
      </div>
    </div>
  );
}
