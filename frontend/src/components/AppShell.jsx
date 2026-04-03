import { Link, useLocation, useNavigate } from "react-router-dom";

const navItems = [
  { label: "Dashboard", to: "/dashboard" },
  { label: "Analyze", to: "/analyze" }
];

export default function AppShell({ title, children }) {
  const location = useLocation();
  const navigate = useNavigate();
  const user = JSON.parse(localStorage.getItem("skillsync_user") || "{}");

  const handleLogout = () => {
    localStorage.removeItem("skillsync_token");
    localStorage.removeItem("skillsync_user");
    navigate("/login");
  };

  return (
    <div className="min-h-screen">
      <div className="mx-auto flex min-h-screen max-w-7xl gap-6 px-4 py-6 sm:px-6 lg:px-8">
        <aside className="panel hidden w-72 flex-col justify-between p-6 lg:flex">
          <div>
            <div className="mb-10">
              <p className="text-xs font-semibold uppercase tracking-[0.25em] text-brand-dark">
                SkillSync AI
              </p>
              <h1 className="mt-3 font-display text-3xl font-bold text-ink">
                Resume Intelligence
              </h1>
              <p className="mt-3 text-sm leading-6 text-slate-500">
                Clean workflow for login, analysis, and candidate-fit reporting.
              </p>
            </div>

            <nav className="space-y-2">
              {navItems.map((item) => {
                const active = location.pathname === item.to;
                return (
                  <Link
                    key={item.to}
                    to={item.to}
                    className={`flex items-center rounded-2xl px-4 py-3 text-sm font-medium transition ${
                      active
                        ? "bg-brand text-white"
                        : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                    }`}
                  >
                    {item.label}
                  </Link>
                );
              })}
            </nav>
          </div>

          <div className="rounded-2xl bg-slate-50 p-4">
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-slate-400">
              Signed In
            </p>
            <p className="mt-2 font-semibold text-slate-900">
              {user.full_name || "SkillSync User"}
            </p>
            <p className="mt-1 text-sm text-slate-500">{user.email || "user@example.com"}</p>
            <button onClick={handleLogout} className="button-secondary mt-4 w-full">
              Logout
            </button>
          </div>
        </aside>

        <main className="flex-1">
          <header className="mb-6 panel p-5">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p className="text-sm font-medium text-brand-dark">SaaS Dashboard</p>
                <h2 className="mt-1 font-display text-3xl font-bold text-ink">{title}</h2>
              </div>
              <div className="flex gap-3">
                <Link to="/analyze" className="button-primary">
                  New Analysis
                </Link>
              </div>
            </div>

            <nav className="mt-5 flex gap-2 lg:hidden">
              {navItems.map((item) => {
                const active = location.pathname === item.to;
                return (
                  <Link
                    key={item.to}
                    to={item.to}
                    className={`rounded-2xl px-4 py-2 text-sm font-medium transition ${
                      active
                        ? "bg-brand text-white"
                        : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                    }`}
                  >
                    {item.label}
                  </Link>
                );
              })}
            </nav>
          </header>

          {children}
        </main>
      </div>
    </div>
  );
}
