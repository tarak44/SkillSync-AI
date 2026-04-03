import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import LoadingSpinner from "../components/LoadingSpinner";
import ResultCard from "../components/ResultCard";
import { getResultById } from "../services/api";

export default function ResultsPage() {
  const { id } = useParams();
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function fetchResult() {
      setLoading(true);
      setError("");

      try {
        const data = await getResultById(id);
        if (active) {
          setResult(data);
        }
      } catch (fetchError) {
        if (active) {
          setError(fetchError.message);
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    fetchResult();
    return () => {
      active = false;
    };
  }, [id]);

  if (loading) {
    return (
      <div className="panel flex min-h-[320px] items-center justify-center p-8">
        <LoadingSpinner label="Loading analysis result..." />
      </div>
    );
  }

  if (error) {
    return (
      <div className="panel p-8">
        <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-4 text-sm text-rose-700">
          {error}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <section className="grid gap-6 xl:grid-cols-[0.9fr_1.1fr]">
        <div className="panel p-8">
          <p className="text-sm font-medium text-brand-dark">Match Score</p>
          <div className="mt-5 inline-flex rounded-full bg-brand-soft px-6 py-3 text-sm font-semibold text-brand-dark">
            Analysis ID: {result.id}
          </div>
          <p className="mt-6 font-display text-7xl font-bold text-ink">
            {Math.round(result.match_score)}%
          </p>
          <p className="mt-4 max-w-md text-sm leading-6 text-slate-500">
            This score reflects overall alignment between the uploaded resume and the target
            job description.
          </p>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="panel p-6">
            <p className="text-sm font-medium text-slate-500">Missing Skills</p>
            <p className="mt-3 font-display text-4xl font-bold text-ink">
              {result.missing_skills?.length ?? 0}
            </p>
          </div>
          <div className="panel p-6">
            <p className="text-sm font-medium text-slate-500">Matched Keywords</p>
            <p className="mt-3 font-display text-4xl font-bold text-ink">
              {result.matched_keywords?.length ?? 0}
            </p>
          </div>
          <div className="panel p-6 sm:col-span-2">
            <p className="text-sm font-medium text-slate-500">Suggestions</p>
            <p className="mt-3 font-display text-4xl font-bold text-ink">
              {result.suggestions?.length ?? 0}
            </p>
          </div>
        </div>
      </section>

      <section className="grid gap-6 xl:grid-cols-2">
        <ResultCard
          title="Missing Skills"
          items={result.missing_skills || []}
          emptyText="No missing skills were identified."
        />
        <ResultCard
          title="Matched Keywords"
          items={result.matched_keywords || []}
          emptyText="No matched keywords were returned."
        />
      </section>

      <section className="panel p-6">
        <h3 className="font-display text-xl font-semibold text-ink">Suggestions</h3>
        {result.suggestions?.length ? (
          <ul className="mt-4 space-y-3">
            {result.suggestions.map((suggestion) => (
              <li
                key={suggestion}
                className="rounded-2xl border border-slate-200 bg-slate-50 px-4 py-4 text-sm leading-6 text-slate-600"
              >
                {suggestion}
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-4 text-sm text-slate-500">No suggestions were returned.</p>
        )}
      </section>
    </div>
  );
}
