import { useAuth } from "../AuthContext.jsx";

const ROLE_NAMES = {
  complainant: "Complainant",
  officer: "Commission Officer",
  investigator: "Investigator",
  tribunal: "Tribunal Member",
};

export default function Dashboard() {
  const { user } = useAuth();
  return (
    <div className="card shadow-sm mt-4">
      <div className="card-body">
        <h1 className="h4">Welcome, {user.first_name || user.username}</h1>
        <p className="mb-1"><span className="badge text-bg-secondary">{ROLE_NAMES[user.role]}</span></p>
        <p className="mb-0 text-muted">{user.email} | {user.phone}</p>
      </div>
    </div>
  );
}
