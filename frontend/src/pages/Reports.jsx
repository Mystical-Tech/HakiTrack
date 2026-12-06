import { useEffect, useState } from "react";
import { api } from "../api.js";

const STATUS_LABELS = {
  submitted: "Submitted", assigned: "Assigned", investigating: "Under investigation", resolved: "Resolved",
};

// A horizontal bar made from plain Bootstrap: no chart library needed.
function Bars({ rows }) {
  const biggest = Math.max(1, ...rows.map((r) => r[1]));
  return rows.map(([label, value]) => (
    <div className="mb-2" key={label}>
      <div className="d-flex justify-content-between"><span>{label}</span><strong>{value}</strong></div>
      <div className="progress" style={{ height: 8 }}>
        <div className="progress-bar bg-dark" style={{ width: `${(value / biggest) * 100}%` }} />
      </div>
    </div>
  ));
}

export default function Reports() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/reports/").then(setData).catch((e) => setError(e.message));
  }, []);

  if (error) return <div className="alert alert-danger mt-4" role="alert">{error}</div>;
  if (!data) return <p className="mt-4">Loading...</p>;

  const tiles = [
    ["Total cases", data.total], ["Pending", data.pending], ["Not yet assigned", data.unassigned],
    ["Copies paid", `KES ${data.payments.total}`],
  ];

  return (
    <div className="my-4">
      <h1 className="h4 mb-3">Reports</h1>
      <div className="row g-2 mb-3">
        {tiles.map(([label, value]) => (
          <div className="col-6 col-md-3" key={label}>
            <div className="card text-center py-2"><div className="h5 mb-0">{value}</div><small className="text-muted">{label}</small></div>
          </div>
        ))}
      </div>
      <div className="row g-3">
        <div className="col-12 col-md-6">
          <div className="card h-100"><div className="card-body">
            <h2 className="h6">Cases by status</h2>
            <Bars rows={Object.entries(data.by_status).map(([k, v]) => [STATUS_LABELS[k], v])} />
          </div></div>
        </div>
        <div className="col-12 col-md-6">
          <div className="card h-100"><div className="card-body">
            <h2 className="h6">Cases by category</h2>
            {data.total === 0 ? <p className="text-muted mb-0">No cases yet.</p> : <Bars rows={Object.entries(data.by_category)} />}
          </div></div>
        </div>
        <div className="col-12">
          <div className="card"><div className="card-body">
            <h2 className="h6">Investigator workload</h2>
            {data.workload.length === 0 ? <p className="text-muted mb-0">No investigators.</p> : (
              <div className="table-responsive">
                <table className="table table-sm mb-0">
                  <thead><tr><th>Investigator</th><th>Open</th><th>Resolved</th></tr></thead>
                  <tbody>{data.workload.map((w) => <tr key={w.name}><td>{w.name}</td><td>{w.open}</td><td>{w.resolved}</td></tr>)}</tbody>
                </table>
              </div>
            )}
          </div></div>
        </div>
      </div>
    </div>
  );
}
