const COLOURS = { submitted: "secondary", assigned: "info", investigating: "warning", resolved: "success" };

export default function StatusBadge({ complaint }) {
  return <span className={`badge text-bg-${COLOURS[complaint.status]}`}>{complaint.status_label}</span>;
}
