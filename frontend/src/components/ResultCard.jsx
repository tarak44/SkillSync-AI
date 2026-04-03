export default function ResultCard({ title, items = [], emptyText }) {
  return (
    <div className="panel p-6">
      <h3 className="font-display text-xl font-semibold text-ink">{title}</h3>
      {items.length ? (
        <ul className="mt-4 flex flex-wrap gap-3">
          {items.map((item) => (
            <li
              key={item}
              className="rounded-full bg-brand-soft px-3 py-2 text-sm font-medium text-brand-dark"
            >
              {item}
            </li>
          ))}
        </ul>
      ) : (
        <p className="mt-4 text-sm text-slate-500">{emptyText}</p>
      )}
    </div>
  );
}
