import { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import LoadingSpinner from "../components/LoadingSpinner";
import { loginUser } from "../services/api";

export default function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ email: "", password: "" });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleChange = (event) => {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setLoading(true);
    setError("");

    try {
      const data = await loginUser(form);
      localStorage.setItem("skillsync_token", data.access_token);
      localStorage.setItem("skillsync_user", JSON.stringify(data.user ?? { email: form.email }));
      navigate(location.state?.from || "/dashboard", { replace: true });
    } catch (submitError) {
      setError(submitError.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center px-4 py-10">
      <div className="grid w-full max-w-5xl overflow-hidden rounded-[2rem] border border-slate-200/70 bg-white shadow-panel lg:grid-cols-[1.1fr_0.9fr]">
        <section className="hidden bg-slate-900 px-10 py-14 text-white lg:block">
          <p className="text-sm font-semibold uppercase tracking-[0.25em] text-brand-soft">
            SkillSync AI
          </p>
          <h1 className="mt-6 max-w-md font-display text-5xl font-bold leading-tight">
            Match talent to roles with a cleaner workflow.
          </h1>
          <p className="mt-6 max-w-lg text-base leading-7 text-slate-300">
            Log in to upload resumes, run job-match analysis, and review actionable
            recommendations in a lightweight SaaS dashboard.
          </p>
        </section>

        <section className="px-6 py-10 sm:px-10 sm:py-14">
          <div className="mx-auto max-w-md">
            <p className="text-sm font-semibold uppercase tracking-[0.2em] text-brand-dark">
              Welcome Back
            </p>
            <h2 className="mt-3 font-display text-4xl font-bold text-ink">Sign in</h2>
            <p className="mt-3 text-sm leading-6 text-slate-500">
              Use your account to access dashboard insights and run resume analysis.
            </p>

            <form onSubmit={handleSubmit} className="mt-10 space-y-5">
              <div>
                <label className="mb-2 block text-sm font-medium text-slate-700">Email</label>
                <input
                  name="email"
                  type="email"
                  value={form.email}
                  onChange={handleChange}
                  className="input"
                  placeholder="you@company.com"
                  required
                />
              </div>

              <div>
                <label className="mb-2 block text-sm font-medium text-slate-700">Password</label>
                <input
                  name="password"
                  type="password"
                  value={form.password}
                  onChange={handleChange}
                  className="input"
                  placeholder="Enter your password"
                  required
                />
              </div>

              {error ? (
                <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
                  {error}
                </div>
              ) : null}

              <button type="submit" className="button-primary w-full">
                {loading ? <LoadingSpinner label="Signing in..." /> : "Login"}
              </button>
            </form>
          </div>
        </section>
      </div>
    </div>
  );
}

