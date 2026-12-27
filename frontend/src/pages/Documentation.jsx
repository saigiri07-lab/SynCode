import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import DocumentationImpactGraph from "./DocumentationImpactGraph";
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Clock3,
  ChevronDown,
  ChevronRight,
  FileText,
  FolderGit2,
  GitBranch,
  LoaderCircle,
  RefreshCw,
  Sparkles,
} from "lucide-react";
import api from "../lib/api";

const documentationThemeStyles = `
.documentation-page {
  background: #f7fafc;
  color: #172033;
}

.documentation-page .bg-white { background-color: #ffffff; }
.documentation-page .bg-slate-50 { background-color: #f7fafc; }
.documentation-page .bg-slate-100 { background-color: #edf2f7; }
.documentation-page .border-slate-200 { border-color: #d9e2ec; }
.documentation-page .border-slate-100 { border-color: #e7edf4; }
.documentation-page .text-slate-900 { color: #172033; }
.documentation-page .text-slate-800 { color: #253449; }
.documentation-page .text-slate-700 { color: #35465c; }
.documentation-page .text-slate-600 { color: #526176; }
.documentation-page .text-slate-500 { color: #64748b; }
.documentation-page .text-slate-400 { color: #8290a3; }
.documentation-page .bg-sky-50 { background-color: #e8f5ff; }
.documentation-page .bg-sky-50\\\\/60 { background-color: #edf7ff; }
.documentation-page .border-sky-200 { border-color: #b8ddf8; }
.documentation-page .text-sky-700,
.documentation-page .text-sky-800 { color: #0879b9; }
.documentation-page .bg-sky-700 { background-color: #087eaf; }
.documentation-page .hover\\\\:bg-sky-800:hover { background-color: #06658e; }
.documentation-page .divide-slate-100 > :not([hidden]) ~ :not([hidden]) {
  border-color: #e7edf4;
}
.documentation-page .hover\\\\:bg-slate-50:hover { background-color: #f0f6fb; }

.documentation-page select {
  color: #253449;
  background-color: #ffffff;
}

.documentation-page select option {
  color: #253449;
  background-color: #ffffff;
}

/* Dark mode */
:is(.dark, [data-theme="dark"]) .documentation-page {
  background: #111827;
  color: #f1f5f9;
  color-scheme: dark;
}

:is(.dark, [data-theme="dark"]) .documentation-page .bg-white {
  background-color: #202b3a;
}

:is(.dark, [data-theme="dark"]) .documentation-page .bg-slate-50 {
  background-color: #172232;
}

:is(.dark, [data-theme="dark"]) .documentation-page .bg-slate-100 {
  background-color: #354358;
}

:is(.dark, [data-theme="dark"]) .documentation-page .border-slate-200,
:is(.dark, [data-theme="dark"]) .documentation-page .border-slate-100 {
  border-color: #46566d;
}

:is(.dark, [data-theme="dark"]) .documentation-page .text-slate-900 {
  color: #ffffff;
}

:is(.dark, [data-theme="dark"]) .documentation-page .text-slate-800 {
  color: #f1f5f9;
}

:is(.dark, [data-theme="dark"]) .documentation-page .text-slate-700 {
  color: #e2e8f0;
}

:is(.dark, [data-theme="dark"]) .documentation-page .text-slate-600 {
  color: #d1dbe8;
}

:is(.dark, [data-theme="dark"]) .documentation-page .text-slate-500 {
  color: #bdc9d9;
}

:is(.dark, [data-theme="dark"]) .documentation-page .text-slate-400 {
  color: #a5b4c7;
}

:is(.dark, [data-theme="dark"]) .documentation-page .bg-sky-50,
:is(.dark, [data-theme="dark"]) .documentation-page .bg-sky-50\\\\/60 {
  background-color: #173b56;
}

:is(.dark, [data-theme="dark"]) .documentation-page .border-sky-200 {
  border-color: #34749b;
}

:is(.dark, [data-theme="dark"]) .documentation-page .text-sky-700,
:is(.dark, [data-theme="dark"]) .documentation-page .text-sky-800 {
  color: #7dd3fc;
}

:is(.dark, [data-theme="dark"]) .documentation-page .bg-sky-700 {
  background-color: #087eaf;
}

:is(.dark, [data-theme="dark"]) .documentation-page .hover\\\\:bg-sky-800:hover {
  background-color: #0b91c5;
}

:is(.dark, [data-theme="dark"]) .documentation-page .hover\\\\:bg-slate-50:hover {
  background-color: #2b3a4e;
}

:is(.dark, [data-theme="dark"]) .documentation-page .divide-slate-100 > :not([hidden]) ~ :not([hidden]) {
  border-color: #46566d;
}

:is(.dark, [data-theme="dark"]) .documentation-page select,
:is(.dark, [data-theme="dark"]) .documentation-page select option {
  color: #f8fafc;
  background-color: #202b3a;
  border-color: #52647c;
}

/* Review cards */
:is(.dark, [data-theme="dark"]) .documentation-page a.rounded-xl {
  color: #f1f5f9;
}

:is(.dark, [data-theme="dark"]) .documentation-page a.rounded-xl p {
  color: #d1dbe8;
}

:is(.dark, [data-theme="dark"]) .documentation-page a.rounded-xl p.text-slate-900 {
  color: #ffffff;
}

:is(.dark, [data-theme="dark"]) .documentation-page a.rounded-xl p.text-slate-500 {
  color: #bdc9d9;
}

:is(.dark, [data-theme="dark"]) .documentation-page a.rounded-xl span.text-sky-700 {
  color: #7dd3fc;
}

/* Status messages */
:is(.dark, [data-theme="dark"]) .documentation-page .bg-emerald-50 {
  background-color: #153b35;
}

:is(.dark, [data-theme="dark"]) .documentation-page .text-emerald-800 {
  color: #a7f3d0;
}

:is(.dark, [data-theme="dark"]) .documentation-page .border-emerald-200 {
  border-color: #347a66;
}

:is(.dark, [data-theme="dark"]) .documentation-page .bg-red-50 {
  background-color: #48232e;
}

:is(.dark, [data-theme="dark"]) .documentation-page .text-red-800 {
  color: #fecdd3;
}

:is(.dark, [data-theme="dark"]) .documentation-page .border-red-200 {
  border-color: #a44c5c;
}

:is(.dark, [data-theme="dark"]) .documentation-page .bg-amber-50 {
  background-color: #49371c;
}

:is(.dark, [data-theme="dark"]) .documentation-page .text-amber-800 {
  color: #fde68a;
}

:is(.dark, [data-theme="dark"]) .documentation-page .border-amber-200 {
  border-color: #9a7130;
}
`;

const DOCUMENTATION_STORAGE_KEY = "syncode_documentation_workspace_v1";

function readDocumentationWorkspace() {
  try {
    const raw = sessionStorage.getItem(DOCUMENTATION_STORAGE_KEY);
    return raw ? JSON.parse(raw) : {};
  } catch {
    return {};
  }
}

function clearDocumentationWorkspace() {
  try {
    sessionStorage.removeItem(DOCUMENTATION_STORAGE_KEY);
  } catch {
    // Storage is optional.
  }
}

function formatDate(value) {
  if (!value) return "Date unavailable";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "Date unavailable";
  }

  return date.toLocaleString();
}

function getErrorMessage(error, fallback) {
  const detail = error.response?.data?.detail;

  if (typeof detail === "string") return detail;

  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).filter(Boolean).join(", ");
  }

  return error.message || fallback;
}

function StatCard({ label, value, description, icon: Icon }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium text-slate-500">{label}</p>

        <div className="rounded-xl bg-sky-50 p-2.5 text-sky-700">
          <Icon size={19} />
        </div>
      </div>

      <p className="mt-4 text-3xl font-bold tracking-tight text-slate-900">
        {value}
      </p>

      <p className="mt-1 text-xs text-slate-500">{description}</p>
    </div>
  );
}

function StatusMessage({ type = "info", children }) {
  const styles = {
    info: "border-sky-200 bg-sky-50 text-sky-800",
    success: "border-emerald-200 bg-emerald-50 text-emerald-800",
    error: "border-red-200 bg-red-50 text-red-800",
    warning: "border-amber-200 bg-amber-50 text-amber-800",
  };

  return (
    <div
      className={`flex items-start gap-3 rounded-xl border px-4 py-3 text-sm ${styles[type]}`}
    >
      {type === "success" ? (
        <CheckCircle2 size={18} className="mt-0.5 shrink-0" />
      ) : (
        <AlertCircle size={18} className="mt-0.5 shrink-0" />
      )}

      <div>{children}</div>
    </div>
  );
}

function getProgramFiles(analysis) {
  const candidates = [
    analysis?.program_files,
    analysis?.repository_analysis?.program_files,
    analysis?.repository_analysis?.files,
  ];

  for (const candidate of candidates) {
    if (Array.isArray(candidate)) {
      return candidate;
    }
  }

  return [];
}

function getProgramFileCoverage(analysis) {
  const candidates = [
    analysis?.program_file_coverage,
    analysis?.review?.analysis_details?.program_file_coverage,
    analysis?.review?.analysisDetails?.program_file_coverage,
  ];

  for (const candidate of candidates) {
    if (Array.isArray(candidate)) {
      return candidate;
    }
  }

  return [];
}

function getDocumentationStatusLabel(status) {
  const labels = {
    documented: "Documentation covered",
    needs_update: "Documentation needs update",
    missing_documentation: "Documentation missing",
    unable_to_assess: "Unable to assess documentation",
  };

  return labels[status] || "Documentation status unavailable";
}

function getProgramFilePath(file) {
  if (typeof file === "string") {
    return file;
  }

  return (
    file?.path ||
    file?.file_path ||
    file?.source_file ||
    file?.relative_path ||
    file?.filename ||
    "Unknown file"
  );
}

function getSuggestionSourceFile(suggestion) {
  return (
    suggestion?.source_file ||
    suggestion?.sourceFile ||
    suggestion?.file_path ||
    suggestion?.filePath ||
    suggestion?.source_path ||
    suggestion?.sourcePath ||
    suggestion?.evidence?.source_file ||
    suggestion?.evidence?.file_path ||
    ""
  );
}

// Windows repository inventories may use backslashes while AI suggestions
// use forward slashes. Normalize both before comparing file associations.
function normalizeProgramFilePath(value) {
  return String(value || "")
    .trim()
    .replace(/\\/g, "/")
    .replace(/^\.\//, "")
    .replace(/\/{2,}/g, "/")
    .replace(/\/$/, "")
    .toLowerCase();
}

export default function Documentation() {
  const [projects, setProjects] = useState([]);
  const [versions, setVersions] = useState([]);
  const [reviewHistory, setReviewHistory] = useState([]);

  const [loadingReviewHistory, setLoadingReviewHistory] = useState(false);
  const [reviewHistoryError, setReviewHistoryError] = useState("");

  const [changedComponentsExpanded, setChangedComponentsExpanded] =
    useState(false);

  const [reviewHistoryExpanded, setReviewHistoryExpanded] = useState(false);

  const [programFilesExpanded, setProgramFilesExpanded] = useState(true);

  const [restoredWorkspace] = useState(() =>
    readDocumentationWorkspace()
  );

  const [selectedProjectId, setSelectedProjectId] = useState(
    () => restoredWorkspace.selectedProjectId || ""
  );

  const [selectedVersionId, setSelectedVersionId] = useState(
    () => restoredWorkspace.selectedVersionId || ""
  );

  const [loadingProjects, setLoadingProjects] = useState(true);
  const [loadingVersions, setLoadingVersions] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);

  const [analysis, setAnalysis] = useState(
    () => restoredWorkspace.analysis || null
  );

  const [error, setError] = useState("");
  const [projectError, setProjectError] = useState("");
  const [versionError, setVersionError] = useState("");

  // This remains false until the backend confirms which projects exist.
  // It prevents stale session data from being written back before validation.
  const [projectsValidated, setProjectsValidated] = useState(false);

  // Persist only after project validation.
  useEffect(() => {
    if (!projectsValidated) return;

    try {
      if (!selectedProjectId) {
        clearDocumentationWorkspace();
        return;
      }

      sessionStorage.setItem(
        DOCUMENTATION_STORAGE_KEY,
        JSON.stringify({
          selectedProjectId,
          selectedVersionId,
          analysis,
        })
      );
    } catch {
      // Storage is optional; the page remains functional without it.
    }
  }, [
    projectsValidated,
    selectedProjectId,
    selectedVersionId,
    analysis,
  ]);

  // Load projects and validate the project restored from session storage.
  useEffect(() => {
    let active = true;

    async function loadProjects() {
      setLoadingProjects(true);
      setProjectError("");

      try {
        const response = await api.get("/projects/");

        if (!active) return;

        const projectList = Array.isArray(response.data)
          ? response.data
          : [];

        setProjects(projectList);

        const restoredProjectExists =
          restoredWorkspace.selectedProjectId &&
          projectList.some(
            (project) =>
              String(project.id) ===
              String(restoredWorkspace.selectedProjectId)
          );

        if (!restoredProjectExists) {
          // The previously selected project was deleted or is unavailable.
          setSelectedProjectId("");
          setSelectedVersionId("");
          setVersions([]);
          setAnalysis(null);
          setReviewHistory([]);
          setReviewHistoryError("");
          setVersionError("");
          setError("");
          setChangedComponentsExpanded(false);
          setReviewHistoryExpanded(false);
          setProgramFilesExpanded(true);

          clearDocumentationWorkspace();
        } else {
          setSelectedProjectId(
            String(restoredWorkspace.selectedProjectId)
          );
        }

        setProjectsValidated(true);
      } catch (err) {
        if (!active) return;

        setProjectError(
          getErrorMessage(err, "Unable to load your projects.")
        );

        // Do not show cached analysis when the backend could not validate
        // whether its project still exists.
        setSelectedProjectId("");
        setSelectedVersionId("");
        setVersions([]);
        setAnalysis(null);
        setReviewHistory([]);
        clearDocumentationWorkspace();

        setProjectsValidated(true);
      } finally {
        if (active) {
          setLoadingProjects(false);
        }
      }
    }

    loadProjects();

    return () => {
      active = false;
    };
  }, [restoredWorkspace]);

  // Load versions belonging to the currently selected project.
  useEffect(() => {
    let active = true;

    async function loadVersions() {
      if (!projectsValidated) return;

      if (!selectedProjectId) {
        setVersions([]);
        setSelectedVersionId("");
        setAnalysis(null);
        setReviewHistory([]);
        setLoadingVersions(false);
        return;
      }

      setLoadingVersions(true);
      setVersionError("");
      setVersions([]);

      try {
        const response = await api.get(
          `/projects/${selectedProjectId}/versions`
        );

        if (!active) return;

        const versionList = Array.isArray(response.data)
          ? response.data
          : [];

        setVersions(versionList);

        const restoredVersionExists = versionList.some(
          (version) =>
            String(version.id) === String(selectedVersionId)
        );

        if (restoredVersionExists) {
          return;
        }

        // If the old version no longer exists, do not retain its analysis.
        setAnalysis(null);

        if (versionList.length > 0) {
          setSelectedVersionId(String(versionList[0].id));
        } else {
          setSelectedVersionId("");
        }
      } catch (err) {
        if (!active) return;

        setVersions([]);
        setSelectedVersionId("");
        setAnalysis(null);

        setVersionError(
          getErrorMessage(err, "Unable to load project versions.")
        );
      } finally {
        if (active) {
          setLoadingVersions(false);
        }
      }
    }

    loadVersions();

    return () => {
      active = false;
    };
  }, [selectedProjectId, projectsValidated]);

  // Load saved review history for the selected project only.
  useEffect(() => {
    let active = true;

    async function loadReviewHistory() {
      if (!projectsValidated || !selectedProjectId) {
        setReviewHistory([]);
        setReviewHistoryError("");
        setLoadingReviewHistory(false);
        return;
      }

      setLoadingReviewHistory(true);
      setReviewHistoryError("");
      setReviewHistory([]);

      try {
        const response = await api.get(
          `/documentation/projects/${selectedProjectId}/reviews`
        );

        if (!active) return;

        const items = Array.isArray(response.data)
          ? response.data
          : [];

        setReviewHistory(
          items.slice().sort(
            (a, b) =>
              new Date(b.created_at || 0).getTime() -
              new Date(a.created_at || 0).getTime()
          )
        );
      } catch (err) {
        if (!active) return;

        setReviewHistory([]);

        setReviewHistoryError(
          getErrorMessage(
            err,
            "Unable to load saved documentation reviews."
          )
        );
      } finally {
        if (active) {
          setLoadingReviewHistory(false);
        }
      }
    }

    loadReviewHistory();

    return () => {
      active = false;
    };
  }, [selectedProjectId, projectsValidated]);

  function handleProjectChange(event) {
    const nextProjectId = event.target.value;

    setSelectedProjectId(nextProjectId);
    setSelectedVersionId("");

    // Clear all data belonging to the previously selected project.
    setVersions([]);
    setAnalysis(null);
    setReviewHistory([]);
    setReviewHistoryError("");
    setVersionError("");
    setError("");

    setChangedComponentsExpanded(false);
    setReviewHistoryExpanded(false);
    setProgramFilesExpanded(true);
  }

  function handleVersionChange(event) {
    setSelectedVersionId(event.target.value);
    setAnalysis(null);
    setError("");
  }

  async function handleAnalyze() {
    if (!selectedProjectId) {
      setError("Select a project before starting the analysis.");
      return;
    }

    if (!selectedVersionId) {
      setError(
        "Select a repository version before starting the analysis."
      );
      return;
    }

    setAnalyzing(true);
    setError("");

    try {
      const response = await api.post(
        `/documentation/versions/${selectedVersionId}/analyze-repository`
      );

      setAnalysis(response.data);

      // Refresh saved review history after successful analysis.
      try {
        const historyResponse = await api.get(
          `/documentation/projects/${selectedProjectId}/reviews`
        );

        const items = Array.isArray(historyResponse.data)
          ? historyResponse.data
          : [];

        setReviewHistory(
          items.slice().sort(
            (a, b) =>
              new Date(b.created_at || 0).getTime() -
              new Date(a.created_at || 0).getTime()
          )
        );

        setReviewHistoryError("");
      } catch (historyError) {
        setReviewHistoryError(
          getErrorMessage(
            historyError,
            "Unable to refresh saved documentation reviews."
          )
        );
      }
    } catch (err) {
      setError(
        getErrorMessage(
          err,
          "Repository documentation analysis failed."
        )
      );
    } finally {
      setAnalyzing(false);
    }
  }

  const changedComponents = Array.isArray(
    analysis?.changed_components
  )
    ? analysis.changed_components
    : [];

  const suggestions = Array.isArray(analysis?.suggestions)
    ? analysis.suggestions
    : [];

  const programFiles = getProgramFiles(analysis);
  const programFileCoverage = getProgramFileCoverage(analysis);

  // Coverage is persisted inside review.analysis_details. Merge it with the
  // repository inventory by exact normalized path so every discovered source
  // file remains visible, including files with no generated suggestion.
  const coverageByPath = new Map();

  for (const coverage of programFileCoverage) {
    if (!coverage || typeof coverage !== "object") continue;

    const coveragePath =
      coverage.file_path || coverage.path || coverage.source_file || "";
    const normalizedPath = normalizeProgramFilePath(coveragePath);

    if (normalizedPath) {
      coverageByPath.set(normalizedPath, coverage);
    }
  }

  const inventoryByPath = new Map();

  for (const file of programFiles) {
    const path = getProgramFilePath(file);
    const normalizedPath = normalizeProgramFilePath(path);

    if (!normalizedPath) continue;

    inventoryByPath.set(normalizedPath, {
      path,
      file,
    });
  }

  // Coverage entries are also included if an API response omits the separate
  // program_files array. This prevents persisted per-file results disappearing.
  for (const [normalizedPath, coverage] of coverageByPath.entries()) {
    if (!inventoryByPath.has(normalizedPath)) {
      inventoryByPath.set(normalizedPath, {
        path: coverage.file_path || coverage.path || coverage.source_file,
        file: coverage,
      });
    }
  }

  const programFileRows = Array.from(inventoryByPath.entries()).map(
    ([normalizedPath, inventory], index) => {
      const { path, file } = inventory;
      const coverage = coverageByPath.get(normalizedPath) || null;

      const fileSuggestions = suggestions.filter((suggestion) => {
        const suggestionPath = normalizeProgramFilePath(
          getSuggestionSourceFile(suggestion)
        );

        return (
          suggestionPath &&
          (suggestionPath === normalizedPath ||
            suggestionPath.endsWith(`/${normalizedPath}`))
        );
      });

      return {
        key: `${path}-${index}`,
        path,
        file,
        coverage,
        suggestions: fileSuggestions,
        status:
          (coverage && coverage.analysis_status) ||
          (typeof file === "object" && file !== null
            ? file.analysis_status || file.status || "Analyzed"
            : "Analyzed"),
        documentationStatus: coverage?.documentation_status || "",
        relatedDocumentation: Array.isArray(coverage?.related_documentation)
          ? coverage.related_documentation
          : [],
        finding: coverage?.finding || "",
        limitation: coverage?.limitation || "",
        error:
          typeof file === "object" && file !== null
            ? file.analysis_error || file.error || ""
            : "",
      };
    }
  );

  const review = analysis?.review || null;

  const impactGraph =
    analysis?.documentation_impact_graph || null;

  const aiStatus = analysis?.ai_status;

  const aiFailed =
    aiStatus &&
    !["success", "completed", "available"].includes(
      String(aiStatus).toLowerCase()
    );

  return (
    <>
      <style>{documentationThemeStyles}</style>

      <main className="documentation-page min-h-full bg-slate-50 px-5 py-8 sm:px-8 lg:px-10">
        <div className="mx-auto max-w-7xl">
          <div className="mb-8">
            <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-sky-700">
              <FileText size={17} />
              Documentation intelligence
            </div>

            <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
              <div>
                <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
                  Documentation analysis
                </h1>

                <p className="mt-3 max-w-2xl text-sm leading-7 text-slate-500">
                  Understand how repository changes affect your documentation.
                  Trace changed components, review AI suggestions, and inspect
                  the relationships between code and documentation.
                </p>

                <div className="mt-4 max-w-3xl rounded-xl border border-sky-200 bg-sky-50 p-4 text-sm leading-6 text-sky-900">
                  <p className="font-semibold">How baseline analysis and suggestions work</p>
                  <p className="mt-1">For a ZIP project, the first analysis (Version 1) establishes the baseline. It is expected to show zero changed components and may show zero documentation suggestions because there is no earlier version to compare against. Upload and analyze Version 2 after making code changes; SynCode compares it with the baseline and generates documentation suggestions where relevant changes are detected.</p>
                  <p className="mt-2">The same baseline principle applies to GitHub: the first analysis establishes the repository baseline, and a subsequent analysis after repository changes can identify differences and generate suggestions. Every individual program file remains part of the analysis inventory, including files that have zero suggestions.</p>
                </div>
              </div>

              <div className="flex w-fit items-center gap-2 rounded-full border border-sky-200 bg-sky-50 px-4 py-2 text-xs font-semibold text-sky-800">
                <GitBranch size={15} />
                Repository impact analysis
              </div>
            </div>
          </div>

          <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
            <div className="mb-6">
              <h2 className="text-lg font-bold text-slate-900">
                Select a repository version
              </h2>

              <p className="mt-1 text-sm text-slate-500">
                Choose a project and one of its uploaded versions to analyze.
              </p>
            </div>

            {projectError && (
              <div className="mb-5">
                <StatusMessage type="error">
                  {projectError}
                </StatusMessage>
              </div>
            )}

            <div className="grid gap-5 md:grid-cols-2">
              <div>
                <label
                  htmlFor="documentation-project"
                  className="mb-2 block text-sm font-semibold text-slate-700"
                >
                  Project
                </label>

                <div className="relative">
                  <FolderGit2
                    size={18}
                    className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                  />

                  <select
                    id="documentation-project"
                    value={selectedProjectId}
                    onChange={handleProjectChange}
                    disabled={
                      loadingProjects ||
                      !projectsValidated ||
                      projects.length === 0
                    }
                    className="w-full appearance-none rounded-xl border border-slate-200 bg-white py-3 pl-10 pr-4 text-sm text-slate-800 outline-none transition focus:border-sky-400 focus:ring-4 focus:ring-sky-100 disabled:cursor-not-allowed disabled:bg-slate-50 disabled:text-slate-400"
                  >
                    <option value="">
                      {loadingProjects
                        ? "Loading projects..."
                        : projects.length === 0
                          ? "No projects available"
                          : "Select a project"}
                    </option>

                    {projects.map((project) => (
                      <option key={project.id} value={project.id}>
                        {project.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label
                  htmlFor="documentation-version"
                  className="mb-2 block text-sm font-semibold text-slate-700"
                >
                  Repository version
                </label>

                <div className="relative">
                  <GitBranch
                    size={18}
                    className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                  />

                  <select
                    id="documentation-version"
                    value={selectedVersionId}
                    onChange={handleVersionChange}
                    disabled={
                      !selectedProjectId ||
                      loadingVersions ||
                      versions.length === 0
                    }
                    className="w-full appearance-none rounded-xl border border-slate-200 bg-white py-3 pl-10 pr-4 text-sm text-slate-800 outline-none transition focus:border-sky-400 focus:ring-4 focus:ring-sky-100 disabled:cursor-not-allowed disabled:bg-slate-50 disabled:text-slate-400"
                  >
                    <option value="">
                      {loadingVersions
                        ? "Loading versions..."
                        : !selectedProjectId
                          ? "Select a project first"
                          : versions.length === 0
                            ? "No versions available"
                            : "Select a version"}
                    </option>

                    {versions.map((version) => (
                      <option key={version.id} value={version.id}>
                        Version {version.version_number} · {version.source_type}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            </div>

            {loadingVersions && (
              <p className="mt-4 flex items-center gap-2 text-xs text-slate-500">
                <LoaderCircle size={14} className="animate-spin" />
                Loading repository versions...
              </p>
            )}

            {versionError && (
              <div className="mt-4">
                <StatusMessage type="error">
                  {versionError}
                </StatusMessage>
              </div>
            )}

            {!loadingVersions &&
              selectedProjectId &&
              versions.length === 0 &&
              !versionError && (
                <div className="mt-4">
                  <StatusMessage type="warning">
                    This project does not have any uploaded versions yet.
                    Upload a repository version from the Projects section first.
                  </StatusMessage>
                </div>
              )}

            <div className="mt-7 flex flex-col justify-between gap-4 border-t border-slate-100 pt-6 sm:flex-row sm:items-center">
              <div className="text-xs text-slate-500">
                {selectedVersionId
                  ? "Your selected repository version is ready for analysis."
                  : "Select a project and version to continue."}
              </div>

              <button
                type="button"
                onClick={handleAnalyze}
                disabled={
                  !selectedVersionId ||
                  analyzing ||
                  !projectsValidated
                }
                className="inline-flex items-center justify-center gap-2 rounded-xl bg-sky-700 px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-sky-800 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {analyzing ? (
                  <>
                    <LoaderCircle size={17} className="animate-spin" />
                    Analyzing repository...
                  </>
                ) : (
                  <>
                    <Sparkles size={17} />
                    Analyze repository
                    <ArrowRight size={16} />
                  </>
                )}
              </button>
            </div>
          </section>

          {error && (
            <div className="mt-6">
              <StatusMessage type="error">
                {error}
              </StatusMessage>
            </div>
          )}

          {/* Never render cached analysis before project validation. */}
          {projectsValidated && selectedProjectId && analysis && (
            <section className="mt-8 space-y-6">
              <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
                <div>
                  <p className="text-xs font-bold uppercase tracking-wider text-sky-700">
                    Analysis results
                  </p>

                  <h2 className="mt-1 text-2xl font-bold text-slate-900">
                    Repository analysis complete
                  </h2>
                </div>

                <div className="flex items-center gap-2 text-xs text-slate-500">
                  <Clock3 size={15} />
                  Analysis results
                </div>
              </div>

              {analysis.message && (
                <StatusMessage type="success">
                  {analysis.message}
                </StatusMessage>
              )}

              {aiFailed && (
                <StatusMessage type="warning">
                  <p className="font-semibold">
                    AI suggestions may be unavailable.
                  </p>

                  <p className="mt-1">
                    Deterministic repository and impact analysis results are
                    displayed where available.
                    {analysis.ai_error ? ` ${analysis.ai_error}` : ""}
                  </p>
                </StatusMessage>
              )}

              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                <StatCard
                  label="Changed components"
                  value={changedComponents.length}
                  description="Components detected in this analysis"
                  icon={GitBranch}
                />

                <StatCard
                  label="Documentation suggestions"
                  value={suggestions.length}
                  description="Suggestions returned by the analysis"
                  icon={FileText}
                />

                <StatCard
                  label="Program files analyzed"
                  value={programFileRows.length}
                  description="Individual repository files in the analysis inventory"
                  icon={FolderGit2}
                />

                <StatCard
                  label="Impact graph nodes"
                  value={
                    Array.isArray(impactGraph?.nodes)
                      ? impactGraph.nodes.length
                      : 0
                  }
                  description="Code and documentation graph nodes"
                  icon={GitBranch}
                />
              </div>

              {/* INDIVIDUAL PROGRAM FILE INVENTORY */}
              <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <button
                  type="button"
                  aria-expanded={programFilesExpanded}
                  onClick={() =>
                    setProgramFilesExpanded((value) => !value)
                  }
                  className="flex w-full items-center justify-between gap-4 text-left"
                >
                  <span>
                    <span className="block font-bold text-slate-900">
                      Analysed program files
                    </span>

                    <span className="mt-1 block text-sm text-slate-500">
                      Individual source files included in this repository analysis.
                      Files remain listed even when no documentation suggestion is required.
                    </span>
                  </span>

                  <span className="flex shrink-0 items-center gap-3">
                    <span className="rounded-full bg-sky-50 px-3 py-1 text-xs font-semibold text-sky-800">
                      {programFileRows.length} files
                    </span>

                    {programFilesExpanded ? (
                      <ChevronDown size={18} />
                    ) : (
                      <ChevronRight size={18} />
                    )}
                  </span>
                </button>

                {programFilesExpanded && (
                  <div className="mt-4">
                    {programFileRows.length > 0 ? (
                      <div className="max-h-[32rem] overflow-y-auto overscroll-contain rounded-xl border border-slate-200">
                        <div className="divide-y divide-slate-100">
                          {programFileRows.map((row) => (
                            <div
                              key={row.key}
                              className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between"
                            >
                              <div className="flex min-w-0 items-start gap-3">
                                <div className="mt-0.5 rounded-lg bg-sky-50 p-2 text-sky-700">
                                  <FileText size={17} />
                                </div>

                                <div className="min-w-0">
                                  <p className="break-all text-sm font-semibold text-slate-800">
                                    {row.path}
                                  </p>

                                  <p className="mt-1 text-xs text-slate-500">
                                    {row.error
                                      ? `Analysis issue: ${row.error}`
                                      : row.status}
                                  </p>

                                  {row.finding && (
                                    <p className="mt-2 text-xs leading-5 text-slate-600">
                                      {row.finding}
                                    </p>
                                  )}

                                  {row.relatedDocumentation.length > 0 && (
                                    <p className="mt-2 break-all text-xs text-slate-500">
                                      Related documentation: {row.relatedDocumentation.join(", ")}
                                    </p>
                                  )}

                                  {row.limitation && (
                                    <p className="mt-2 text-xs text-amber-700">
                                      Limitation: {row.limitation}
                                    </p>
                                  )}
                                </div>
                              </div>

                              <div className="flex shrink-0 flex-wrap items-center gap-3 sm:justify-end">
                                {row.documentationStatus && (
                                  <span className="rounded-full bg-sky-50 px-3 py-1 text-xs font-semibold text-sky-800">
                                    {getDocumentationStatusLabel(row.documentationStatus)}
                                  </span>
                                )}
                                <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-700">
                                  {row.suggestions.length}{" "}
                                  {row.suggestions.length === 1
                                    ? "suggestion"
                                    : "suggestions"}
                                </span>

                                {review?.id && (
                                  <Link
                                    to={`/documentation/reviews/${review.id}?source_file=${encodeURIComponent(
                                      row.path
                                    )}`}
                                    className="inline-flex items-center gap-1 text-xs font-semibold text-sky-700 hover:underline"
                                  >
                                    Review file
                                    <ArrowRight size={13} />
                                  </Link>
                                )}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    ) : (
                      <StatusMessage type="warning">
                        The analysis response did not include a program-file
                        inventory. The file list cannot be populated until
                        the backend returns its analysed program files.
                      </StatusMessage>
                    )}
                  </div>
                )}
              </section>

              <div className="grid gap-5 lg:grid-cols-2">
                <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                  <h3 className="font-bold text-slate-900">
                    Analysis details
                  </h3>

                  <div className="mt-5 space-y-4">
                    <div className="flex items-center justify-between gap-4 border-b border-slate-100 pb-3">
                      <span className="text-sm text-slate-500">
                        Analysis mode
                      </span>

                      <span className="text-sm font-semibold text-slate-800">
                        {analysis.analysis_mode || "Not specified"}
                      </span>
                    </div>

                    <div className="flex items-center justify-between gap-4 border-b border-slate-100 pb-3">
                      <span className="text-sm text-slate-500">
                        Previous version
                      </span>

                      <span className="text-sm font-semibold text-slate-800">
                        {analysis.previous_version_id ?? "Initial analysis"}
                      </span>
                    </div>

                    <div className="flex items-center justify-between gap-4 border-b border-slate-100 pb-3">
                      <span className="text-sm text-slate-500">
                        AI status
                      </span>

                      <span className="text-sm font-semibold text-slate-800">
                        {analysis.ai_status || "Not specified"}
                      </span>
                    </div>

                    <div className="flex items-center justify-between gap-4">
                      <span className="text-sm text-slate-500">
                        Graph validation
                      </span>

                      <span className="text-sm font-semibold text-slate-800">
                        {impactGraph?.success === true
                          ? "Passed"
                          : impactGraph?.success === false
                            ? "Needs attention"
                            : "Not available"}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                  <h3 className="font-bold text-slate-900">
                    Documentation review
                  </h3>

                  {review ? (
                    <div className="mt-5 space-y-4">
                      <div>
                        <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
                          Review title
                        </p>

                        <p className="mt-1 font-semibold text-slate-800">
                          {review.title || "Untitled review"}
                        </p>
                      </div>

                      <div>
                        <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
                          Status
                        </p>

                        <p className="mt-1 text-sm font-semibold text-slate-800">
                          {review.status || "Not specified"}
                        </p>
                      </div>

                      {review.analysis_summary && (
                        <p className="text-sm leading-6 text-slate-600">
                          {review.analysis_summary}
                        </p>
                      )}

                      <Link
                        to={`/documentation/reviews/${review.id}`}
                        className="mt-2 inline-flex items-center gap-2 rounded-xl bg-sky-700 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-sky-800"
                      >
                        Open AI Review <ArrowRight size={15} />
                      </Link>
                    </div>
                  ) : (
                    <p className="mt-5 text-sm leading-6 text-slate-500">
                      No review details were returned with this analysis.
                    </p>
                  )}
                </div>
              </div>

              <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <button
                  type="button"
                  aria-expanded={changedComponentsExpanded}
                  onClick={() =>
                    setChangedComponentsExpanded((value) => !value)
                  }
                  className="flex w-full items-center justify-between gap-4 text-left"
                >
                  <span>
                    <span className="block font-bold text-slate-900">
                      Changed components
                    </span>

                    <span className="mt-1 block text-sm text-slate-500">
                      Components identified during repository comparison.
                    </span>
                  </span>

                  <span className="flex shrink-0 items-center gap-3">
                    <span className="rounded-full bg-sky-50 px-3 py-1 text-xs font-semibold text-sky-800">
                      {changedComponents.length} detected
                    </span>

                    {changedComponentsExpanded ? (
                      <ChevronDown size={18} />
                    ) : (
                      <ChevronRight size={18} />
                    )}
                  </span>
                </button>

                {changedComponentsExpanded && (
                  <div className="mt-4 max-h-[26rem] overflow-y-auto overscroll-contain rounded-xl border border-slate-200 bg-slate-50/50 p-3">
                    <div className="divide-y divide-slate-100">
                      {changedComponents.length > 0 ? (
                        changedComponents.map((component, index) => {
                          const name =
                            typeof component === "string"
                              ? component
                              : component.name ||
                                component.qualified_name ||
                                component.identifier ||
                                component.file_path ||
                                `Component ${index + 1}`;

                          return (
                            <div
                              key={component.id || name || index}
                              className="flex flex-col gap-2 py-4 sm:flex-row sm:items-center sm:justify-between"
                            >
                              <div className="min-w-0">
                                <p className="break-words text-sm font-semibold text-slate-800">
                                  {name}
                                </p>

                                {typeof component !== "string" &&
                                  component.file_path && (
                                    <p className="mt-1 break-all text-xs text-slate-500">
                                      {component.file_path}
                                    </p>
                                  )}
                              </div>

                              {typeof component !== "string" &&
                                component.change_type && (
                                  <span className="w-fit rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-600">
                                    {component.change_type}
                                  </span>
                                )}
                            </div>
                          );
                        })
                      ) : (
                        <p className="py-4 text-sm text-slate-500">
                          No changed components were returned for this analysis.
                        </p>
                      )}
                    </div>
                  </div>
                )}
              </section>

              <DocumentationImpactGraph graph={impactGraph} />

              {review?.id && (
                <div className="flex justify-end">
                  <Link
                    to={`/documentation/reviews/${review.id}`}
                    className="inline-flex items-center gap-2 rounded-xl bg-sky-700 px-5 py-3 text-sm font-semibold text-white transition hover:bg-sky-800"
                  >
                    Open detailed AI Review <ArrowRight size={16} />
                  </Link>
                </div>
              )}

              <div className="flex justify-end">
                <button
                  type="button"
                  onClick={handleAnalyze}
                  disabled={analyzing}
                  className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 disabled:opacity-50"
                >
                  <RefreshCw size={15} />
                  Run analysis again
                </button>
              </div>

              {/* SAVED REVIEW HISTORY */}
              <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <button
                  type="button"
                  aria-expanded={reviewHistoryExpanded}
                  onClick={() =>
                    setReviewHistoryExpanded((value) => !value)
                  }
                  className="flex w-full items-center justify-between gap-4 text-left"
                >
                  <span>
                    <span className="block font-bold text-slate-900">
                      Saved review history
                    </span>

                    <span className="mt-1 block text-sm text-slate-500">
                      Open a previous review to inspect its original summary,
                      suggestions, decisions, and audit history.
                    </span>
                  </span>

                  <span className="flex shrink-0 items-center gap-3">
                    <span className="w-fit rounded-full bg-sky-50 px-3 py-1 text-xs font-semibold text-sky-800">
                      {reviewHistory.length} saved reviews
                    </span>

                    {reviewHistoryExpanded ? (
                      <ChevronDown size={18} />
                    ) : (
                      <ChevronRight size={18} />
                    )}
                  </span>
                </button>

                {reviewHistoryExpanded && (
                  <div className="mt-4 max-h-[26rem] overflow-y-auto overscroll-contain rounded-xl border border-slate-200 bg-slate-50/50 p-3">
                    {loadingReviewHistory ? (
                      <p className="p-3 text-sm text-slate-500">
                        Loading saved reviews…
                      </p>
                    ) : reviewHistoryError ? (
                      <StatusMessage type="warning">
                        {reviewHistoryError}
                      </StatusMessage>
                    ) : reviewHistory.length ? (
                      <div className="grid gap-3 md:grid-cols-2">
                        {reviewHistory.map((item) => (
                          <Link
                            key={item.id}
                            to={`/documentation/reviews/${item.id}`}
                            className="rounded-xl border border-slate-200 bg-white p-4 transition hover:border-sky-300 hover:bg-sky-50/60"
                          >
                            <div className="flex items-start justify-between gap-3">
                              <div className="min-w-0">
                                <p className="truncate text-sm font-semibold text-slate-900">
                                  {item.title || `Review #${item.id}`}
                                </p>

                                <p className="mt-1 text-xs text-slate-500">
                                  {formatDate(item.created_at)}
                                </p>
                              </div>

                              <span className="shrink-0 rounded-full bg-slate-100 px-2.5 py-1 text-[10px] font-semibold capitalize text-slate-700">
                                {String(item.status || "pending").replaceAll(
                                  "_",
                                  " "
                                )}
                              </span>
                            </div>

                            <p className="mt-3 line-clamp-2 text-xs leading-5 text-slate-600">
                              {item.analysis_summary ||
                                "No summary was saved for this review."}
                            </p>

                            <span className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-sky-700">
                              Open saved review <ArrowRight size={13} />
                            </span>
                          </Link>
                        ))}
                      </div>
                    ) : (
                      <p className="p-3 text-sm text-slate-500">
                        No saved reviews exist for this project yet.
                      </p>
                    )}
                  </div>
                )}
              </section>
            </section>
          )}
        </div>
      </main>
    </>
  );
}