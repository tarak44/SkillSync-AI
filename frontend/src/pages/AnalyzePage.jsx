import { useState } from "react";
import { useNavigate } from "react-router-dom";
import LoadingSpinner from "../components/LoadingSpinner";
import { analyzeResume, uploadResume } from "../services/api";

function storeActivity(entry) {
  const existing = JSON.parse(localStorage.getItem("skillsync_recent_activity") || "[]");
  const updated = [entry, ...existing].slice(0, 5);
  localStorage.setItem("skillsync_recent_activity", JSON.stringify(updated));
}

export default function AnalyzePage() {
  const navigate = useNavigate();
  const [resumeFile, setResumeFile] = useState(null);
  const [jobDescription, setJobDescription] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (event) => {
    event.preventDefault();

    if (!resumeFile || !jobDescription.trim()) {
      setError("Please upload a resume and enter a job description.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const uploadResponse = await uploadResume(resumeFile);
      const resumeId = uploadResponse.resume?.id || uploadResponse.id;
      const analysisResponse = await analyzeResume({
        resume_id: resumeId,
        job_description: jobDescription
      });

      localStorage.setItem(
        "skillsync_analysis_count",
        String(Number(localStorage.getItem("skillsync_analysis_count") || 0) + 1)
      );
      storeActivity({
        title: `Analyzed ${resumeFile.name}`,
        time: "Just now",
        detail: "Resume matched against a job description.",
        score: analysisResponse.match_score
      });

      navigate(`/results/${analysisResponse.id}`);
    } catch (submitError) {
      setError(submitError.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
      <section className="panel p-8">
        <p className="text-sm font-medium text-brand-dark">New Match Run</p>
        <h3 className="mt-2 font-display text-3xl font-bold text-ink">Upload and analyze</h3>
        <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-500">
          Upload a resume, paste a job description, and let SkillSync AI generate the fit
          analysis and recommendations.
        </p>

        <form onSubmit={handleSubmit} className="mt-8 space-y-5">
          <div>
            <label className="mb-2 block text-sm font-medium text-slate-700">Resume file</label>
            <input
              type="file"
              accept=".pdf,.txt"
              className="input file:mr-4 file:rounded-xl file:border-0 file:bg-brand-soft file:px-3 file:py-2 file:text-sm file:font-semibold file:text-brand-dark"
              onChange={(event) => setResumeFile(event.target.files?.[0] ?? null)}
            />
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-slate-700">Job description</label>
            <textarea
              rows="12"
              value={jobDescription}
              onChange={(event) => setJobDescription(event.target.value)}
              className="input resize-none"
              placeholder="Paste the target job description here..."
            />
          </div>

          {error ? (
            <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
              {error}
            </div>
          ) : null}

          <button type="submit" className="button-primary min-w-40">
            {loading ? <LoadingSpinner label="Analyzing..." /> : "Analyze"}
          </button>
        </form>
      </section>

      <section className="panel p-8">
        <p className="text-sm font-medium text-brand-dark">Processing Notes</p>
        <h3 className="mt-2 font-display text-2xl font-semibold text-ink">What happens next</h3>
        <div className="mt-6 space-y-4">
          <div className="rounded-2xl bg-slate-50 p-4">
            <p className="font-semibold text-slate-900">1. Resume upload</p>
            <p className="mt-2 text-sm text-slate-500">
              The file is sent to the backend and converted into extracted text.
            </p>
          </div>
          <div className="rounded-2xl bg-slate-50 p-4">
            <p className="font-semibold text-slate-900">2. Semantic analysis</p>
            <p className="mt-2 text-sm text-slate-500">
              The API evaluates alignment and returns skills, keywords, and suggestions.
            </p>
          </div>
          <div className="rounded-2xl bg-slate-50 p-4">
            <p className="font-semibold text-slate-900">3. Results review</p>
            <p className="mt-2 text-sm text-slate-500">
              You land on a focused results page with cards for each insight.
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}

