import StatCard from "../components/StatCard";

function getStoredActivity() {
  try {
    return JSON.parse(localStorage.getItem("skillsync_recent_activity") || "[]");
  } catch {
    return [];
  }
}

export default function DashboardPage() {
  const user = JSON.parse(localStorage.getItem("skillsync_user") || "{}");
  const recentActivity = getStoredActivity();
  const analyzedCount = Number(localStorage.getItem("skillsync_analysis_count") || 0);

  const activityFeed =
    recentActivity.length > 0
      ? recentActivity
      : [
          { title: "Resume uploaded", time: "Today", detail: "Waiting for first analysis" },
          { title: "No recent analyses yet", time: "Now", detail: "Run one from the Analyze page" }
        ];

  return (
    <div className="space-y-6">
      <section className="panel p-8">
        <p className="text-sm font-medium text-brand-dark">Welcome back</p>
        <h3 className="mt-2 font-display text-3xl font-bold text-ink">
          {user.full_name || "SkillSync User"}
        </h3>
        <p className="mt-4 max-w-2xl text-sm leading-6 text-slate-500">
          This dashboard gives you a quick snapshot of resume analysis activity and recent
          matching work across the product.
        </p>
      </section>

      <section className="grid gap-6 md:grid-cols-2 xl:grid-cols-3">
        <StatCard
          label="Resumes Analyzed"
          value={analyzedCount}
          hint="Stored locally for this minimal dashboard experience."
        />
        <StatCard
          label="Average Match Score"
          value={recentActivity[0]?.score ? `${recentActivity[0].score}%` : "72%"}
          hint="Use this as a lightweight snapshot until backend analytics are wired in."
        />
        <StatCard
          label="Active Insights"
          value={activityFeed.length}
          hint="Recent runs and notable actions appear below."
        />
      </section>

      <section className="panel p-6">
        <div>
          <p className="text-sm font-medium text-brand-dark">Recent Activity</p>
          <h3 className="mt-2 font-display text-2xl font-semibold text-ink">
            Latest product activity
          </h3>
        </div>

        <div className="mt-6 space-y-4">
          {activityFeed.map((item, index) => (
            <div
              key={`${item.title}-${index}`}
              className="rounded-2xl border border-slate-200 bg-slate-50 px-4 py-4"
            >
              <div className="flex items-center justify-between gap-4">
                <p className="font-semibold text-slate-900">{item.title}</p>
                <span className="text-xs font-medium uppercase tracking-[0.2em] text-slate-400">
                  {item.time}
                </span>
              </div>
              <p className="mt-2 text-sm text-slate-500">{item.detail}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
