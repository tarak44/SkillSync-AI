export default function StatCard({ label, value, hint }) {
  return (
    <div className="panel p-6">
      <p className="text-sm font-medium text-slate-500">{label}</p>
      <p className="mt-4 font-display text-4xl font-bold text-ink">{value}</p>
      <p className="mt-3 text-sm text-slate-500">{hint}</p>
    </div>
  );
}

