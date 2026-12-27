
import { useCallback, useEffect, useMemo, useState } from "react";
import api from "../lib/api";

const formatNumber = (value, digits = 2) => {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) {
    return "—";
  }

  return Number(value).toLocaleString(undefined, {
    maximumFractionDigits: digits,
  });
};

const formatTime = (value) =>
  value === null || value === undefined
    ? "—"
    : `${formatNumber(value)} ms`;

const formatMemory = (bytes) => {
  if (bytes === null || bytes === undefined) return "Unavailable";

  const value = Number(bytes);
  if (!Number.isFinite(value)) return "Unavailable";
  if (value < 1024) return `${formatNumber(value, 0)} B`;
  if (value < 1024 * 1024) return `${formatNumber(value / 1024)} KB`;

  return `${formatNumber(value / (1024 * 1024))} MB`;
};

const formatPercent = (value) => {
  if (value === null || value === undefined) return "Inconclusive";

  const number = Number(value);
  if (!Number.isFinite(number)) return "Inconclusive";

  return `${number > 0 ? "+" : ""}${formatNumber(number)}%`;
};

const statusStyles = {
  regression: "border-red-200 bg-red-50 text-red-700",
  improvement: "border-emerald-200 bg-emerald-50 text-emerald-700",
  stable: "border-slate-200 bg-slate-100 text-slate-700",
  inconclusive: "border-amber-200 bg-amber-50 text-amber-700",
  high: "border-red-200 bg-red-50 text-red-700",
  medium: "border-orange-200 bg-orange-50 text-orange-700",
  low: "border-amber-200 bg-amber-50 text-amber-700",
  below_threshold: "border-slate-200 bg-slate-100 text-slate-600",
};

function StatusBadge({ status }) {
  const normalized = String(status || "unknown").toLowerCase();

  return (
    <span
      className={`inline-flex rounded-full border px-2.5 py-1 text-xs font-bold ${
        statusStyles[normalized] ||
        "border-slate-200 bg-slate-100 text-slate-600"
      }`}
    >
      {normalized.replaceAll("_", " ")}
    </span>
  );
}

function MetricCard({ label, value, detail, accent = "teal" }) {
  const accents = {
    teal: "from-teal-500 to-cyan-500",
    blue: "from-blue-500 to-sky-500",
    orange: "from-orange-400 to-amber-500",
    purple: "from-violet-500 to-indigo-500",
  };

  return (
    <div className="sc-surface relative overflow-hidden rounded-2xl border p-5 shadow-sm">
      <div
        className={`absolute inset-x-0 top-0 h-1 bg-gradient-to-r ${
          accents[accent]
        }`}
      />

      <p className="sc-muted text-xs font-bold uppercase tracking-wider">
        {label}
      </p>

      <p className="sc-text mt-3 text-3xl font-extrabold tracking-tight">
        {value}
      </p>

      <p className="sc-muted mt-2 text-xs">{detail}</p>
    </div>
  );
}

function SectionHeading({ eyebrow, title, description }) {
  return (
    <div className="mb-5">
      <p className="sc-accent text-xs font-bold uppercase tracking-[0.16em]">
        {eyebrow}
      </p>

      <h2 className="sc-text mt-1 text-xl font-extrabold tracking-tight">
        {title}
      </h2>

      {description && (
        <p className="sc-muted mt-1 text-sm leading-6">{description}</p>
      )}
    </div>
  );
}

function EmptyState({ title, description }) {
  return (
    <div className="sc-soft rounded-2xl border border-dashed p-8 text-center">
      <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-xl bg-teal-500/10 text-xl text-teal-600">
        ◷
      </div>

      <h3 className="sc-text mt-4 font-bold">{title}</h3>

      <p className="sc-muted mx-auto mt-2 max-w-md text-sm leading-6">
        {description}
      </p>
    </div>
  );
}

function ComparisonMetric({ label, metric, unit }) {
  if (!metric) return null;

  const value = (number) => {
    if (number === null || number === undefined) return "—";

    return unit === "memory"
      ? formatMemory(number)
      : formatTime(number);
  };

  return (
    <div className="sc-soft rounded-xl border p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="sc-text text-sm font-bold">{label}</p>
        <StatusBadge status={metric.status} />
      </div>

      <div className="mt-4 grid grid-cols-2 gap-4">
        <div>
          <p className="sc-muted text-xs">Previous</p>
          <p className="sc-text mt-1 font-bold">
            {value(metric.previous_value)}
          </p>
        </div>

        <div>
          <p className="sc-muted text-xs">Current</p>
          <p className="sc-text mt-1 font-bold">
            {value(metric.current_value)}
          </p>
        </div>
      </div>

      <div className="mt-4 flex items-center justify-between border-t border-[var(--sc-border)] pt-3">
        <span className="sc-muted text-xs">Change</span>
        <span className="sc-text text-sm font-extrabold">
          {formatPercent(metric.change_percent)}
        </span>
      </div>
    </div>
  );
}

export default function Performance() {
  const [projects, setProjects] = useState([]);
  const [selectedProjectId, setSelectedProjectId] = useState("");

  const [history, setHistory] = useState(null);
  const [regressions, setRegressions] = useState(null);

  const [loadingProjects, setLoadingProjects] = useState(true);
  const [loadingPerformance, setLoadingPerformance] = useState(false);
  const [error, setError] = useState("");
  const [regressionError, setRegressionError] = useState("");

  const loadProjects = useCallback(async () => {
    setLoadingProjects(true);
    setError("");

    try {
      const response = await api.get("/projects/");
      const data = response.data;

      const projectList = Array.isArray(data)
        ? data
        : Array.isArray(data?.projects)
          ? data.projects
          : [];

      setProjects(projectList);

      if (projectList.length > 0) {
        setSelectedProjectId((current) => {
          const stillExists = projectList.some(
            (project) => String(project.id) === String(current)
          );

          return stillExists ? current : String(projectList[0].id);
        });
      } else {
        setSelectedProjectId("");
        setHistory(null);
        setRegressions(null);
      }
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to load your projects. Please try again."
      );
    } finally {
      setLoadingProjects(false);
    }
  }, []);

  const loadPerformance = useCallback(async () => {
    if (!selectedProjectId) {
      setHistory(null);
      setRegressions(null);
      return;
    }

    setLoadingPerformance(true);
    setError("");
    setRegressionError("");

    setHistory(null);
    setRegressions(null);

    const historyRequest = api.get(
      `/performance/projects/${selectedProjectId}/history`
    );

    const regressionRequest = api.get(
      `/performance/projects/${selectedProjectId}/regressions`
    );

    const [historyResult, regressionResult] = await Promise.allSettled([
      historyRequest,
      regressionRequest,
    ]);

    if (historyResult.status === "fulfilled") {
      setHistory(historyResult.value.data);
    } else {
      setError(
        historyResult.reason?.response?.data?.detail ||
          "Unable to load performance history."
      );
    }

    if (regressionResult.status === "fulfilled") {
      setRegressions(regressionResult.value.data);
    } else {
      setRegressionError(
        regressionResult.reason?.response?.data?.detail ||
          "Unable to load regression information."
      );
    }

    setLoadingPerformance(false);
  }, [selectedProjectId]);

  useEffect(() => {
    loadProjects();
  }, [loadProjects]);

  useEffect(() => {
    loadPerformance();
  }, [loadPerformance]);

  const selectedProject = projects.find(
    (project) => String(project.id) === String(selectedProjectId)
  );

  const timeline = history?.timeline || [];
  const comparisons = history?.comparisons || [];
  const regressionItems = regressions?.regressions || [];

  const latestBenchmark = useMemo(() => {
    const benchmarked = timeline.filter(
      (item) => item.benchmark_available && item.performance
    );

    return benchmarked.length
      ? benchmarked[benchmarked.length - 1].performance
      : null;
  }, [timeline]);

  const latestComparison = comparisons.length
    ? comparisons[comparisons.length - 1]
    : null;

  const totalRegressions = regressions?.total_regressions ?? 0;

  return (
    <div className="space-y-7 pb-10">
      {/* Page heading */}
      <section className="relative overflow-hidden rounded-3xl border border-teal-500/20 bg-gradient-to-br from-teal-500/10 via-cyan-500/5 to-transparent p-6 md:p-8">
        <div className="absolute -right-10 -top-16 h-48 w-48 rounded-full bg-teal-500/10 blur-3xl" />

        <div className="relative flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
          <div>
            <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-teal-500/20 bg-teal-500/10 px-3 py-1.5 text-xs font-bold uppercase tracking-wider text-teal-700 dark:text-teal-300">
              <span className="h-2 w-2 rounded-full bg-teal-500" />
              Performance Intelligence
            </div>

            <h1 className="sc-text text-3xl font-black tracking-tight md:text-4xl">
              Performance Overview
            </h1>

            <p className="sc-muted mt-3 max-w-2xl text-sm leading-7">
              Track repository-analysis performance across project versions.
              Compare execution time, memory measurements and detected
              regressions.
            </p>
          </div>

          <div className="relative w-full lg:w-72">
            <label
              htmlFor="performance-project"
              className="sc-muted mb-2 block text-xs font-bold uppercase tracking-wider"
            >
              Select project
            </label>

            <select
              id="performance-project"
              value={selectedProjectId}
              onChange={(event) => setSelectedProjectId(event.target.value)}
              disabled={loadingProjects || projects.length === 0}
              className="sc-surface sc-text w-full rounded-xl border px-4 py-3 text-sm font-semibold outline-none transition focus:border-teal-500 focus:ring-2 focus:ring-teal-500/20"
            >
              {projects.length === 0 && (
                <option value="">No projects available</option>
              )}

              {projects.map((project) => (
                <option key={project.id} value={project.id}>
                  {project.name || project.title || `Project ${project.id}`}
                </option>
              ))}
            </select>
          </div>
        </div>
      </section>

      {/* Loading and errors */}
      {loadingProjects && (
        <div className="sc-surface rounded-2xl border p-6 text-center">
          <div className="mx-auto h-8 w-8 animate-spin rounded-full border-4 border-teal-100 border-t-teal-600" />
          <p className="sc-muted mt-3 text-sm">Loading projects...</p>
        </div>
      )}

      {!loadingProjects && error && (
        <div className="rounded-2xl border border-red-300 bg-red-50 p-4 text-sm text-red-700 dark:border-red-900 dark:bg-red-950/30 dark:text-red-300">
          <p className="font-bold">Performance data unavailable</p>
          <p className="mt-1">{error}</p>
          <button
            onClick={loadPerformance}
            className="mt-3 rounded-lg border border-current px-3 py-1.5 text-xs font-bold"
          >
            Retry
          </button>
        </div>
      )}

      {!loadingProjects && projects.length === 0 && !error && (
        <EmptyState
          title="No projects found"
          description="Create or upload a project in the Projects workspace before viewing its performance history."
        />
      )}

      {!loadingProjects && selectedProject && (
        <>
          {loadingPerformance && (
            <div className="sc-surface rounded-2xl border p-5">
              <div className="flex items-center gap-3">
                <div className="h-5 w-5 animate-spin rounded-full border-2 border-teal-200 border-t-teal-600" />
                <p className="sc-muted text-sm">
                  Loading performance history for{" "}
                  <strong className="sc-text">
                    {selectedProject.name || selectedProject.title || "project"}
                  </strong>
                  ...
                </p>
              </div>
            </div>
          )}

          {!loadingPerformance && history && (
            <>
              {/* Summary cards */}
              <section>
                <SectionHeading
                  eyebrow="Project metrics"
                  title="Performance at a glance"
                  description="A summary of the benchmark records currently stored for this project."
                />

                <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                  <MetricCard
                    label="Total versions"
                    value={history.total_versions ?? 0}
                    detail="Versions in project history"
                    accent="blue"
                  />

                  <MetricCard
                    label="Benchmarked versions"
                    value={history.benchmarked_versions ?? 0}
                    detail={`${history.versions_without_benchmarks ?? 0} versions without benchmarks`}
                    accent="teal"
                  />

                  <MetricCard
                    label="Comparisons"
                    value={history.total_comparisons ?? 0}
                    detail="Comparisons between benchmarked versions"
                    accent="purple"
                  />

                  <MetricCard
                    label="Regressions"
                    value={totalRegressions}
                    detail="Detected performance regressions"
                    accent="orange"
                  />
                </div>
              </section>

              {/* Latest benchmark */}
              <section>
                <SectionHeading
                  eyebrow="Latest benchmark"
                  title="Current performance measurements"
                  description="The latest saved benchmark for the selected project."
                />

                {latestBenchmark ? (
                  <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                    <MetricCard
                      label="Median execution"
                      value={formatTime(latestBenchmark.median_execution_time_ms)}
                      detail="Primary comparison metric"
                    />

                    <MetricCard
                      label="Average execution"
                      value={formatTime(latestBenchmark.average_execution_time_ms)}
                      detail="Average across benchmark runs"
                      accent="blue"
                    />

                    <MetricCard
                      label="Peak traced memory"
                      value={formatMemory(latestBenchmark.peak_traced_memory_bytes)}
                      detail={
                        latestBenchmark.memory_measurement_available
                          ? "Memory measurement available"
                          : "Memory measurement unavailable"
                      }
                      accent="purple"
                    />

                    <MetricCard
                      label="Files analyzed"
                      value={formatNumber(latestBenchmark.total_files, 0)}
                      detail={`${formatNumber(latestBenchmark.total_errors, 0)} analysis errors`}
                      accent="orange"
                    />
                  </div>
                ) : (
                  <EmptyState
                    title="No benchmark measurements yet"
                    description="This project does not have a saved benchmark. The current backend generates performance benchmarks during version-comparison documentation analysis, not during initial analysis."
                  />
                )}
              </section>

              {/* Latest comparison */}
              <section>
                <SectionHeading
                  eyebrow="Version comparison"
                  title="Latest benchmark comparison"
                  description="Compare the most recent two benchmarked versions."
                />

                {latestComparison ? (
                  <div className="sc-surface rounded-2xl border p-5 md:p-6">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div>
                        <p className="sc-muted text-xs font-bold uppercase tracking-wider">
                          Version transition
                        </p>

                        <h3 className="sc-text mt-1 text-xl font-extrabold">
                          v{latestComparison.previous_version_number} → v
                          {latestComparison.current_version_number}
                        </h3>
                      </div>

                      <StatusBadge status={latestComparison.overall_status} />
                    </div>

                    <div className="mt-6 grid gap-4 lg:grid-cols-2">
                      <ComparisonMetric
                        label="Execution time"
                        metric={latestComparison.execution_time}
                        unit="time"
                      />

                      <ComparisonMetric
                        label="Peak traced memory"
                        metric={latestComparison.peak_traced_memory}
                        unit="memory"
                      />
                    </div>
                  </div>
                ) : (
                  <EmptyState
                    title="Not enough benchmark history"
                    description="At least two benchmarked versions are needed to compare performance."
                  />
                )}
              </section>

              {/* Timeline */}
              <section>
                <SectionHeading
                  eyebrow="Historical tracking"
                  title="Version performance timeline"
                  description="Every project version is shown, including versions that do not yet have a benchmark."
                />

                <div className="sc-surface overflow-hidden rounded-2xl border">
                  {timeline.length === 0 ? (
                    <div className="p-6">
                      <EmptyState
                        title="No version history"
                        description="No version timeline was returned for this project."
                      />
                    </div>
                  ) : (
                    <div className="overflow-x-auto">
                      <table className="w-full min-w-[650px] text-left text-sm">
                        <thead className="sc-soft border-b">
                          <tr>
                            <th className="px-5 py-4 font-bold">Version</th>
                            <th className="px-5 py-4 font-bold">Benchmark</th>
                            <th className="px-5 py-4 font-bold">Median time</th>
                            <th className="px-5 py-4 font-bold">Peak memory</th>
                            <th className="px-5 py-4 font-bold">Files</th>
                          </tr>
                        </thead>

                        <tbody>
                          {timeline.map((item) => (
                            <tr
                              key={item.project_version_id}
                              className="border-b border-[var(--sc-border)] last:border-0"
                            >
                              <td className="sc-text px-5 py-4 font-bold">
                                v{item.version_number}
                              </td>

                              <td className="px-5 py-4">
                                {item.benchmark_available ? (
                                  <StatusBadge status="stable" />
                                ) : (
                                  <StatusBadge status="inconclusive" />
                                )}
                                {!item.benchmark_available && (
                                  <span className="sc-muted ml-2 text-xs">
                                    Not benchmarked
                                  </span>
                                )}
                              </td>

                              <td className="sc-text px-5 py-4 font-medium">
                                {formatTime(item.performance?.median_execution_time_ms)}
                              </td>

                              <td className="sc-text px-5 py-4 font-medium">
                                {formatMemory(item.performance?.peak_traced_memory_bytes)}
                              </td>

                              <td className="sc-text px-5 py-4 font-medium">
                                {item.performance
                                  ? formatNumber(item.performance.total_files, 0)
                                  : "—"}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              </section>

              {/* All comparisons */}
              <section>
                <SectionHeading
                  eyebrow="Performance changes"
                  title="Version comparison history"
                  description="Historical comparisons use the latest saved benchmark for each version."
                />

                {comparisons.length === 0 ? (
                  <EmptyState
                    title="No comparisons available"
                    description="Once two or more versions have saved benchmark records, their performance comparisons will appear here."
                  />
                ) : (
                  <div className="space-y-4">
                    {comparisons.map((comparison, index) => (
                      <div
                        key={`${comparison.previous_version_id}-${comparison.current_version_id}`}
                        className="sc-surface rounded-2xl border p-5"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-3">
                          <h3 className="sc-text font-extrabold">
                            v{comparison.previous_version_number} → v
                            {comparison.current_version_number}
                          </h3>

                          <StatusBadge status={comparison.overall_status} />
                        </div>

                        <div className="mt-4 grid gap-3 md:grid-cols-2">
                          <ComparisonMetric
                            label="Execution time"
                            metric={comparison.execution_time}
                            unit="time"
                          />

                          <ComparisonMetric
                            label="Peak traced memory"
                            metric={comparison.peak_traced_memory}
                            unit="memory"
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </section>

              {/* Regressions */}
              <section>
                <SectionHeading
                  eyebrow="Regression monitoring"
                  title="Detected regressions"
                  description="Regression severity is determined by percentage increase against the configured thresholds."
                />

                {regressionError ? (
                  <div className="rounded-2xl border border-red-300 bg-red-50 p-4 text-sm text-red-700 dark:border-red-900 dark:bg-red-950/30 dark:text-red-300">
                    {regressionError}
                  </div>
                ) : regressionItems.length === 0 ? (
                  <EmptyState
                    title={
                      regressions?.overall_status === "insufficient_history"
                        ? "Insufficient benchmark history"
                        : "No regressions detected"
                    }
                    description={
                      regressions?.overall_status === "insufficient_history"
                        ? "More benchmarked versions are needed before SynCode can identify regressions."
                        : "No version transitions currently meet the configured regression threshold."
                    }
                  />
                ) : (
                  <div className="space-y-4">
                    {regressionItems.map((regression, index) => (
                      <div
                        key={`${regression.previous_version_id}-${regression.current_version_id}`}
                        className="sc-surface rounded-2xl border p-5"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-3">
                          <div>
                            <h3 className="sc-text font-extrabold">
                              v{regression.previous_version_number} → v
                              {regression.current_version_number}
                            </h3>

                            <p className="sc-muted mt-1 text-xs">
                              Affected version: v
                              {regression.current_version_number}
                            </p>
                          </div>

                          <StatusBadge status={regression.severity} />
                        </div>

                        <div className="mt-4 grid gap-3 sm:grid-cols-2">
                          {regression.regressed_metrics.map((metric) => (
                            <div
                              key={metric.metric}
                              className="sc-soft rounded-xl border p-4"
                            >
                              <p className="sc-muted text-xs font-bold uppercase tracking-wider">
                                {metric.metric.replaceAll("_", " ")}
                              </p>

                              <p className="sc-text mt-2 text-2xl font-extrabold">
                                {formatPercent(metric.change_percent)}
                              </p>

                              <div className="mt-2">
                                <StatusBadge status={metric.severity} />
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </section>

              {/* Thresholds */}
              <section>
                <SectionHeading
                  eyebrow="Detection configuration"
                  title="Regression thresholds"
                  description="Thresholds returned by the backend for this project's regression analysis."
                />

                <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                  <MetricCard
                    label="Regression"
                    value={`${formatNumber(regressions?.thresholds?.regression_percent ?? history.thresholds?.regression_percent)}%`}
                    detail="Minimum performance increase"
                    accent="orange"
                  />

                  <MetricCard
                    label="Improvement"
                    value={`${formatNumber(regressions?.thresholds?.improvement_percent ?? history.thresholds?.improvement_percent)}%`}
                    detail="Minimum performance decrease"
                    accent="teal"
                  />

                  <MetricCard
                    label="Medium severity"
                    value={`${formatNumber(regressions?.thresholds?.medium_severity_percent)}%`}
                    detail="Medium regression threshold"
                    accent="blue"
                  />

                  <MetricCard
                    label="High severity"
                    value={`${formatNumber(regressions?.thresholds?.high_severity_percent)}%`}
                    detail="High regression threshold"
                    accent="purple"
                  />
                </div>
              </section>

              {/* Limitations */}
              <section>
                <SectionHeading
                  eyebrow="Measurement transparency"
                  title="Benchmark methodology and limitations"
                  description="Understand what these measurements represent before interpreting performance changes."
                />

                <div className="sc-soft rounded-2xl border p-5">
                  <div className="mb-4 flex items-center gap-2">
                    <span className="text-lg text-teal-600">ⓘ</span>
                    <h3 className="sc-text font-bold">
                      Measurement type: Repository analysis pipeline
                    </h3>
                  </div>

                  <p className="sc-muted text-sm leading-7">
                    These benchmarks measure SynCode's repository-analysis
                    pipeline. They do not measure the runtime performance of
                    the application contained in the analyzed repository.
                  </p>

                  <ul className="sc-muted mt-4 list-disc space-y-2 pl-5 text-sm leading-6">
                    {(history.limitations || []).map((item, index) => (
                      <li key={index}>{item}</li>
                    ))}
                  </ul>
                </div>
              </section>
            </>
          )}
        </>
      )}
    </div>
  );
}
