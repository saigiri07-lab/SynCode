import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import {
  ArrowLeft,
  Check,
  X,
  FileText,
  ShieldCheck,
  AlertTriangle,
  RefreshCw,
  Save,
  History,
  ChevronDown,
  LoaderCircle,
  RotateCcw,
  Eye,
} from "lucide-react";
import api from "../lib/api";

const theme = `
.ai-review-page {
  background: #f5f8f7;
  color: #18312e;
  min-height: 100%;
}
.ai-review-page .panel {
  background: #fff;
  border: 1px solid #dce7e4;
  border-radius: 16px;
  box-shadow: 0 3px 12px rgba(24,49,46,.045);
}
.ai-review-page .muted { color: #647b76; }
.ai-review-page .soft { background: #edf7f4; }
.ai-review-page textarea,
.ai-review-page input {
  background: #fff;
  color: #18312e;
  border: 1px solid #cfdfda;
}
.ai-review-page pre { max-width: 100%; }
.ai-review-page .review-modal-backdrop {
  position: fixed;
  inset: 0;
  z-index: 1000;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
  background: rgba(10, 20, 18, 0.62);
}
.ai-review-page .review-modal {
  width: min(900px, 100%);
  max-height: min(85vh, 900px);
  overflow: hidden;
  display: flex;
  flex-direction: column;
  background: #fff;
  color: #18312e;
  border: 1px solid #dce7e4;
  border-radius: 16px;
  box-shadow: 0 18px 60px rgba(0,0,0,.28);
}
.ai-review-page .review-modal-body { overflow: auto; }
[data-theme="dark"] .ai-review-page .review-modal {
  background: #222d2a;
  color: #edf5f2;
  border-color: #3b504a;
}

.ai-review-page button {
  transition: background-color 150ms ease, border-color 150ms ease,
    opacity 150ms ease;
}

.ai-review-page .review-detail-stack {
  display: flex;
  flex-direction: column;
  gap: 20px;
  min-width: 0;
  width: 100%;
}

.ai-review-page .review-section {
  min-width: 0;
  width: 100%;
  padding: 24px;
}

.ai-review-page .review-info-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.ai-review-page .suggestion-list {
  max-height: 360px;
  overflow-y: auto;
}

.ai-review-page .review-stat {
  min-width: 0;
  min-height: 112px;
}

.ai-review-page .review-code {
  max-height: 280px;
  overflow: auto;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}

.ai-review-page .action-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 10px;
}

.ai-review-page .reject-button {
  border: 2px solid #dc2626;
  background: #fff1f2;
  color: #b91c1c;
  font-weight: 700;
}

.ai-review-page .reject-button:hover:not(:disabled) {
  background: #ffe4e6;
  border-color: #b91c1c;
}

.ai-review-page .reuse-panel {
  border: 1px solid #e5b95c;
  background: #fff9e9;
  color: #704b0b;
}

/* Accordion sections */

.ai-review-page .accordion {
  width: 100%;
  overflow: hidden;
}

.ai-review-page .accordion-trigger {
  display: flex;
  width: 100%;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 20px 24px;
  text-align: left;
  cursor: pointer;
}

.ai-review-page .accordion-trigger:hover {
  background: rgba(237, 247, 244, 0.55);
}

.ai-review-page .accordion-trigger:focus-visible {
  outline: 2px solid #0f766e;
  outline-offset: -3px;
}

.ai-review-page .accordion-arrow {
  flex-shrink: 0;
  transition: transform 180ms ease;
}

.ai-review-page .accordion-arrow.open {
  transform: rotate(180deg);
}

.ai-review-page .accordion-content {
  border-top: 1px solid #dce7e4;
  padding: 20px 24px 24px;
}

.ai-review-page .nested-accordion {
  border: 1px solid #dce7e4;
  border-radius: 12px;
  overflow: hidden;
}

.ai-review-page .nested-accordion-trigger {
  display: flex;
  width: 100%;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 16px;
  text-align: left;
  font-size: 14px;
  font-weight: 600;
}

.ai-review-page .nested-accordion-content {
  border-top: 1px solid #dce7e4;
  padding: 14px 16px;
}

[data-theme="dark"] .ai-review-page {
  background: #171f1e;
  color: #edf5f2;
  color-scheme: dark;
}

[data-theme="dark"] .ai-review-page .panel {
  background: #222d2a;
  border-color: #3b504a;
}

[data-theme="dark"] .ai-review-page .muted {
  color: #b0c4bd;
}

[data-theme="dark"] .ai-review-page .soft {
  background: #294039;
}

[data-theme="dark"] .ai-review-page textarea,
[data-theme="dark"] .ai-review-page input {
  background: #182320;
  color: #edf5f2;
  border-color: #496159;
}

[data-theme="dark"] .ai-review-page .border-slate-100 {
  border-color: #3b504a;
}

[data-theme="dark"] .ai-review-page .bg-slate-50 {
  background: #1a2522;
}

[data-theme="dark"] .ai-review-page .reject-button {
  background: #401f22;
  color: #ffb4b4;
  border-color: #f87171;
}

[data-theme="dark"] .ai-review-page .reject-button:hover:not(:disabled) {
  background: #54262b;
}

[data-theme="dark"] .ai-review-page .reuse-panel {
  background: #3a3020;
  border-color: #80652d;
  color: #f5d995;
}

[data-theme="dark"] .ai-review-page .accordion-trigger:hover {
  background: rgba(41, 64, 57, 0.5);
}

[data-theme="dark"] .ai-review-page .accordion-content,
[data-theme="dark"] .ai-review-page .nested-accordion,
[data-theme="dark"] .ai-review-page .nested-accordion-content {
  border-color: #3b504a;
}

@media (max-width: 640px) {
  .ai-review-page .review-section {
    padding: 18px;
  }

  .ai-review-page .review-info-grid {
    grid-template-columns: minmax(0, 1fr);
  }

  .ai-review-page .action-row {
    justify-content: stretch;
  }

  .ai-review-page .action-row button {
    flex: 1 1 130px;
    justify-content: center;
  }

  .ai-review-page .accordion-trigger {
    padding: 17px;
  }

  .ai-review-page .accordion-content {
    padding: 16px;
  }
}
`;

function messageOf(error, fallback) {
  const detail = error?.response?.data?.detail;

  if (typeof detail === "string") return detail;

  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).filter(Boolean).join(" · ");
  }

  return error?.message || fallback;
}

function pretty(value) {
  return String(value || "not available").replaceAll("_", " ");
}

function date(value) {
  return value ? new Date(value).toLocaleString() : "Date unavailable";
}

/* Reusable accordion section. Every instance starts collapsed. */
function AccordionSection({
  title,
  description,
  icon: Icon,
  children,
  className = "",
  contentClassName = "",
  headingClassName = "",
}) {
  const [open, setOpen] = useState(false);

  return (
    <section className={`panel accordion ${className}`}>
      <button
        type="button"
        className={`accordion-trigger ${headingClassName}`}
        onClick={() => setOpen((previous) => !previous)}
        aria-expanded={open}
      >
        <span className="flex min-w-0 items-center gap-3">
          {Icon && <Icon size={19} className="shrink-0" />}

          <span className="min-w-0">
            <span className="block text-lg font-bold">{title}</span>
            {description && (
              <span className="muted mt-1 block text-xs leading-5">
                {description}
              </span>
            )}
          </span>
        </span>

        <ChevronDown
          size={21}
          className={`accordion-arrow ${open ? "open" : ""}`}
        />
      </button>

      {open && (
        <div className={`accordion-content ${contentClassName}`}>
          {children}
        </div>
      )}
    </section>
  );
}

/* Nested accordion, also collapsed by default. */
function NestedAccordion({ title, children }) {
  const [open, setOpen] = useState(false);

  return (
    <div className="nested-accordion">
      <button
        type="button"
        className="nested-accordion-trigger"
        onClick={() => setOpen((previous) => !previous)}
        aria-expanded={open}
      >
        <span>{title}</span>
        <ChevronDown
          size={17}
          className={`accordion-arrow ${open ? "open" : ""}`}
        />
      </button>

      {open && (
        <div className="nested-accordion-content">
          {children}
        </div>
      )}
    </div>
  );
}

const DOCUMENTATION_STORAGE_KEY = "syncode_documentation_workspace_v1";

function normalizeProgramPath(value) {
  return String(value || "")
    .replace(/\\/g, "/")
    .trim()
    .replace(/^\.\//, "")
    .replace(/\/{2,}/g, "/")
    .toLocaleLowerCase();
}

function extractProgramFilePaths(value) {
  if (!Array.isArray(value)) return [];

  return value
    .map((item) => {
      if (typeof item === "string") return item.trim();
      if (!item || typeof item !== "object") return "";
      return String(
        item.path || item.file_path || item.source_file || item.relative_path || ""
      ).trim();
    })
    .filter(Boolean);
}

function readAnalysedProgramFiles() {
  try {
    const raw = sessionStorage.getItem(DOCUMENTATION_STORAGE_KEY);
    if (!raw) return [];

    const workspace = JSON.parse(raw);
    const analysis = workspace?.analysis || {};
    const repositoryAnalysis = analysis?.repository_analysis || {};
    const candidates = Array.isArray(analysis?.program_files)
      ? analysis.program_files
      : Array.isArray(repositoryAnalysis?.program_files)
        ? repositoryAnalysis.program_files
        : [];

    return extractProgramFilePaths(candidates);
  } catch {
    return [];
  }
}

function readProgramFilesFromReview(review) {
  const details = review?.analysis_details;
  if (!details || typeof details !== "object") return [];

  const analyses = [details];
  if (Array.isArray(details.additional_analyses)) {
    analyses.push(...details.additional_analyses);
  }

  const paths = [];
  analyses.forEach((entry) => {
    if (!entry || typeof entry !== "object") return;
    paths.push(...extractProgramFilePaths(entry.program_files));
    paths.push(...extractProgramFilePaths(entry.repository_analysis?.program_files));
    paths.push(...extractProgramFilePaths(entry.code_analysis?.program_files));
    paths.push(...extractProgramFilePaths(entry.documentation_analysis?.program_files));
  });
  return paths;
}

function sameProgramPath(left, right) {
  return normalizeProgramPath(left) === normalizeProgramPath(right);
}

export default function AIReview() {
  const { reviewId } = useParams();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const sourceFileFilter = searchParams.get("source_file") || "";

  const [review, setReview] = useState(null);
  const [suggestions, setSuggestions] = useState([]);
  const [status, setStatus] = useState(null);
  const [selectedId, setSelectedId] = useState(null);
  const [history, setHistory] = useState([]);
  const [draft, setDraft] = useState("");
  const [editing, setEditing] = useState(false);
  const [loading, setLoading] = useState(true);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [publishing, setPublishing] = useState(false);
  const [savedDocumentationIds, setSavedDocumentationIds] = useState({});
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [editSuccess, setEditSuccess] = useState("");
  const [confirmationOpen, setConfirmationOpen] = useState(false);
  const [currentDocumentationOpen, setCurrentDocumentationOpen] = useState(false);
  const [currentDocumentation, setCurrentDocumentation] = useState(null);
  const [currentDocumentationLoading, setCurrentDocumentationLoading] = useState(false);
  const [currentDocumentationError, setCurrentDocumentationError] = useState("");
  const [analysedProgramFiles] = useState(() => readAnalysedProgramFiles());

  const programFileOptions = useMemo(() => {
    const paths = new Map();

    [...analysedProgramFiles, ...readProgramFilesFromReview(review)].forEach((path) => {
      const key = normalizeProgramPath(path);
      if (key && !paths.has(key)) paths.set(key, path);
    });

    // Keep the selector useful if the workspace inventory is unavailable.
    suggestions.forEach((item) => {
      if (item?.source_file) {
        const path = String(item.source_file);
        const key = normalizeProgramPath(path);
        if (key && !paths.has(key)) paths.set(key, path);
      }
    });
    if (sourceFileFilter) {
      const key = normalizeProgramPath(sourceFileFilter);
      if (key && !paths.has(key)) paths.set(key, sourceFileFilter);
    }

    return Array.from(paths.values()).sort((a, b) => a.localeCompare(b));
  }, [analysedProgramFiles, review, suggestions, sourceFileFilter]);

  function handleProgramFileChange(event) {
    const nextFile = event.target.value;
    const nextUrl = nextFile
      ? `/documentation/reviews/${reviewId}?source_file=${encodeURIComponent(nextFile)}`
      : `/documentation/reviews/${reviewId}`;
    navigate(nextUrl);
  }

  /*
   * When a source_file query parameter is present, show only suggestions
   * associated with that exact program file.
   *
   * Without the parameter, preserve the original behaviour and show every
   * suggestion belonging to the review.
   */
  const filteredSuggestions = useMemo(() => {
    if (!sourceFileFilter) return suggestions;

    return suggestions.filter(
      (item) => sameProgramPath(item.source_file, sourceFileFilter)
    );
  }, [suggestions, sourceFileFilter]);

  const selected = useMemo(
    () =>
      filteredSuggestions.find(
        (item) => String(item.id) === String(selectedId)
      ) || null,
    [filteredSuggestions, selectedId]
  );

  const selectedStatus = String(
    selected?.status || "pending"
  ).toLowerCase();

  const isRejected = selectedStatus === "rejected";
  const isApproved = selectedStatus === "approved";

  const loadReview = useCallback(
    async (keepSelection = true, showLoading = true) => {
      if (showLoading) setLoading(true);
      setError("");

      try {
        const [
          reviewResponse,
          suggestionsResponse,
          statusResponse,
        ] = await Promise.all([
          api.get(`/documentation/reviews/${reviewId}`),
          api.get(`/documentation/reviews/${reviewId}/suggestions`),
          api.get(`/documentation/reviews/${reviewId}/status`),
        ]);

        const list = Array.isArray(suggestionsResponse.data)
          ? suggestionsResponse.data
          : [];

        setReview(reviewResponse.data);
        setSuggestions(list);
        setStatus(statusResponse.data);

        const visibleList = sourceFileFilter
          ? list.filter(
              (item) => sameProgramPath(item.source_file, sourceFileFilter)
            )
          : list;

        setSelectedId((current) =>
          keepSelection &&
          visibleList.some((item) => String(item.id) === String(current))
            ? current
            : visibleList[0]?.id ?? null
        );

        return true;
      } catch (err) {
        setError(
          messageOf(err, "Unable to load this documentation review.")
        );
        return false;
      } finally {
        if (showLoading) setLoading(false);
      }
    },
    [reviewId, sourceFileFilter]
  );

  useEffect(() => {
    loadReview(false);
  }, [loadReview]);

  const refreshHistory = useCallback(async (suggestionId) => {
    if (!suggestionId) {
      setHistory([]);
      return;
    }

    setHistoryLoading(true);

    try {
      const response = await api.get(
        `/documentation/suggestions/${suggestionId}/history`
      );

      setHistory(
        Array.isArray(response.data) ? response.data : []
      );
    } catch (err) {
      setError(
        messageOf(err, "Could not load suggestion history.")
      );
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!selected) {
      setHistory([]);
      setDraft("");
      setEditing(false);
      setEditSuccess("");
      return;
    }

    setDraft(selected.proposed_content || "");
    setEditing(false);
    setEditSuccess("");
    refreshHistory(selected.id);
  }, [selected?.id, refreshHistory]);

  async function saveEdit() {
    if (!selected || !draft.trim()) return;

    setSaving(true);
    setError("");
    setNotice("");
    setEditSuccess("");

    try {
      const response = await api.patch(
        `/documentation/suggestions/${selected.id}`,
        { proposed_content: draft }
      );

      setSuggestions((items) =>
        items.map((item) =>
          String(item.id) === String(selected.id)
            ? response.data
            : item
        )
      );

      setEditing(false);
      setEditSuccess("Saved successfully!");

      await refreshHistory(selected.id);
    } catch (err) {
      setError(
        messageOf(err, "Could not save the edited suggestion.")
      );
    } finally {
      setSaving(false);
    }
  }

  async function decide(action) {
    if (!selected || saving || generating) return;
    if (isApproved) return;
    if (!["pending", "rejected"].includes(selectedStatus)) return;

    setSaving(true);
    setError("");
    setNotice("");

    try {
      const response = await api.post(
        `/documentation/suggestions/${selected.id}/${action}`
      );

      setSuggestions((items) =>
        items.map((item) =>
          String(item.id) === String(selected.id)
            ? response.data
            : item
        )
      );

      const [statusResponse, reviewResponse] = await Promise.all([
        api.get(`/documentation/reviews/${reviewId}/status`),
        api.get(`/documentation/reviews/${reviewId}`),
      ]);

      setStatus(statusResponse.data);
      setReview(reviewResponse.data);

      await refreshHistory(selected.id);

      setNotice(
        action === "approve"
          ? "This suggestion has been approved successfully."
          : "This suggestion has been rejected."
      );
    } catch (err) {
      setError(
        messageOf(err, `Could not ${action} this suggestion.`)
      );
    } finally {
      setSaving(false);
    }
  }

  async function saveDocumentation() {
    if (!selected || publishing || !isApproved) return;

    if (savedDocumentationIds[String(selected.id)]) {
      setNotice("This documentation has already been saved to the repository.");
      return;
    }

    setConfirmationOpen(true);
  }

  async function confirmSaveDocumentation() {
    if (!selected || publishing || !isApproved) return;

    setConfirmationOpen(false);
    setPublishing(true);
    setError("");
    setNotice("");

    try {
      const response = await api.post(
        `/documentation/suggestions/${selected.id}/save-documentation`
      );

      setSavedDocumentationIds((current) => ({
        ...current,
        [String(selected.id)]: true,
      }));

      const [statusResponse, reviewResponse] = await Promise.all([
        api.get(`/documentation/reviews/${reviewId}/status`),
        api.get(`/documentation/reviews/${reviewId}`),
      ]);

      setStatus(statusResponse.data);
      setReview(reviewResponse.data);
      await refreshHistory(selected.id);

      setNotice(
        response.data?.message ||
          `Documentation saved successfully to ${
            response.data?.documentation_file ||
            selected.documentation_file ||
            "the project repository"
          }.`
      );
    } catch (err) {
      setError(
        messageOf(err, "Could not save the documentation to the project repository.")
      );
    } finally {
      setPublishing(false);
    }
  }

  async function openCurrentDocumentation() {
    if (!selected?.documentation_file || currentDocumentationLoading) return;

    setCurrentDocumentationOpen(true);
    setCurrentDocumentationLoading(true);
    setCurrentDocumentationError("");
    setCurrentDocumentation(null);

    try {
      const response = await api.get(
        `/documentation/suggestions/${selected.id}/current-documentation`
      );
      setCurrentDocumentation(response.data);
    } catch (err) {
      setCurrentDocumentationError(
        messageOf(err, "Could not load the current documentation file.")
      );
    } finally {
      setCurrentDocumentationLoading(false);
    }
  }

  async function generateAgain() {
    if (!selected || isApproved || generating || saving || publishing) return;

    setGenerating(true);
    setError("");
    setNotice("");

    try {
      const response = await api.post(
        `/documentation/reviews/${reviewId}/suggestions/${selected.id}/generate-again`
      );

      const newSuggestions = Array.isArray(response.data?.new_suggestions)
        ? response.data.new_suggestions
        : [];

      const reviewLoaded = await loadReview(true, false);
      if (!reviewLoaded) {
        setNotice("Alternative created, but the review could not be refreshed. Use Refresh review.");
        return;
      }

      const created = newSuggestions.find(
        (item) =>
          item?.id != null &&
          (!sourceFileFilter ||
            sameProgramPath(item.source_file, sourceFileFilter))
      );
      if (created) setSelectedId(created.id);

      setNotice(
        created
          ? "A new alternative for this exact issue was created. The previous suggestion and its history remain unchanged."
          : response.data?.message || "No new alternative was created."
      );
    } catch (err) {
      setError(messageOf(err, "Could not generate an alternative for this issue."));
    } finally {
      setGenerating(false);
    }
  }

  const counts = useMemo(
    () =>
      filteredSuggestions.reduce((acc, item) => {
        const key = String(
          item.status || "pending"
        ).toLowerCase();

        acc[key] = (acc[key] || 0) + 1;
        return acc;
      }, {}),
    [filteredSuggestions]
  );

  const validationState = String(
    selected?.validation_status || "not_checked"
  ).toLowerCase();

  const approvalValidated = validationState === "verified";

  if (loading) {
    return (
      <main className="min-h-full flex items-center justify-center">
        <LoaderCircle className="animate-spin" />
        <span className="ml-2">Loading AI review…</span>
      </main>
    );
  }

  if (error && !review) {
    return (
      <main className="ai-review-page p-8">
        <Link
          to="/documentation"
          className="inline-flex items-center gap-2"
        >
          <ArrowLeft size={16} />
          Documentation
        </Link>

        <div className="mt-6 rounded-xl border border-red-300 p-4 text-red-700">
          {error}
        </div>
      </main>
    );
  }

  return (
    <>
      <style>{theme}</style>

      <main className="ai-review-page w-full px-4 py-5 sm:px-6 lg:px-8">
        <div className="mx-auto w-full max-w-[1400px]">

          {/* Page heading */}
          <header className="flex flex-col justify-between gap-4 lg:flex-row lg:items-end">
            <div className="min-w-0">
              <div className="flex items-center gap-2 text-sm font-semibold text-teal-700 dark:text-teal-300">
                <ShieldCheck size={17} />
                AI documentation review
              </div>

              <h1 className="mt-2 text-3xl font-bold">
                {review?.title || `Review #${reviewId}`}
              </h1>

              <p className="muted mt-2 max-w-3xl text-sm leading-6">
                Inspect evidence-backed suggestions, edit proposed
                documentation, make review decisions, and audit every
                recorded change.
              </p>

              <div className="soft mt-4 rounded-xl p-3">
                <label
                  htmlFor="review-program-file"
                  className="block text-xs font-semibold uppercase tracking-wide"
                >
                  Select program file
                </label>
                <select
                  id="review-program-file"
                  value={sourceFileFilter}
                  onChange={handleProgramFileChange}
                  className="mt-2 w-full max-w-2xl rounded-lg border px-3 py-2 text-sm"
                >
                  <option value="">All review suggestions</option>
                  {programFileOptions.map((filePath) => (
                    <option key={filePath} value={filePath}>
                      {filePath}
                    </option>
                  ))}
                </select>
                {sourceFileFilter && (
                  <p className="muted mt-2 break-all font-mono text-xs">
                    Showing suggestions associated with {sourceFileFilter}
                  </p>
                )}
                {!analysedProgramFiles.length && (
                  <p className="muted mt-2 text-xs">
                    The complete analysed-file inventory is not available in this browser session. Files represented by saved suggestions are shown.
                  </p>
                )}
              </div>
            </div>

            <button
              onClick={() => loadReview(true)}
              disabled={generating || saving || publishing}
              className="inline-flex shrink-0 items-center justify-center gap-2 rounded-xl border px-4 py-2.5 text-sm font-semibold disabled:opacity-50"
            >
              <RefreshCw size={15} />
              Refresh review
            </button>
          </header>

          {error && (
            <div
              role="alert"
              className="mt-5 rounded-xl border border-red-300 bg-red-50 p-3 text-sm text-red-800"
            >
              {error}
            </div>
          )}

          {notice && (
            <div
              role="status"
              className="mt-5 rounded-xl border border-emerald-300 bg-emerald-50 p-3 text-sm text-emerald-800"
            >
              {notice}
            </div>
          )}

          {/* Review statistics */}
          <AccordionSection
            className="mt-6"
            title="Review Statistics"
            description="Review status and suggestion counts."
          >
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <div className="panel review-stat p-5">
                <p className="muted text-xs font-semibold uppercase">
                  Review status
                </p>
                <p className="mt-2 text-2xl font-bold capitalize">
                  {pretty(status?.status || review?.status)}
                </p>
                <p className="muted mt-1 text-xs">
                  Live status from the review service
                </p>
              </div>

              <div className="panel review-stat p-5">
                <p className="muted text-xs font-semibold uppercase">
                  Total suggestions
                </p>
                <p className="mt-2 text-2xl font-bold">
                  {filteredSuggestions.length}
                </p>
                <p className="muted mt-1 text-xs">
                  {sourceFileFilter
                    ? "Suggestions for the selected program file"
                    : "Saved suggestions in this review"}
                </p>
              </div>

              <div className="panel review-stat p-5">
                <p className="muted text-xs font-semibold uppercase">
                  Approved
                </p>
                <p className="mt-2 text-2xl font-bold">
                  {counts.approved || 0}
                </p>
                <p className="muted mt-1 text-xs">
                  Accepted suggestions
                </p>
              </div>

              <div className="panel review-stat p-5">
                <p className="muted text-xs font-semibold uppercase">
                  Pending / rejected
                </p>
                <p className="mt-2 text-2xl font-bold">
                  {(counts.pending || 0) + (counts.rejected || 0)}
                </p>
                <p className="muted mt-1 text-xs">
                  Awaiting decision or declined
                </p>
              </div>
            </div>

            <div className="soft mt-4 rounded-xl p-4 text-sm leading-6">
              <p className="font-semibold">How review status is calculated</p>
              <p className="muted mt-1">
                Pending means at least one suggestion is still awaiting a decision.
                Approved means all suggestions are approved. Rejected means all
                suggestions are rejected. Partially Approved means the review has
                a mixture of approved and rejected suggestions and no pending
                decisions. Approved and rejected suggestions remain unchanged. Generate Again creates a new pending alternative.
              </p>
              <p className="mt-2 font-medium">
                Current counts: {counts.approved || 0} approved · {counts.pending || 0} pending · {counts.rejected || 0} rejected.
              </p>
            </div>
          </AccordionSection>

          {/* Review summary */}
          <AccordionSection
            className="mt-5"
            title="Review Summary"
            description="Analysis summary and review timestamps."
          >
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="muted mt-1 text-sm">
                  Created {date(review?.created_at)} · Updated{" "}
                  {date(review?.updated_at)}
                </p>
              </div>

              <span className="soft rounded-full px-3 py-1 text-xs font-semibold capitalize">
                {pretty(review?.status)}
              </span>
            </div>

            <p className="mt-4 whitespace-pre-wrap text-sm leading-7">
              {review?.analysis_summary ||
                "No analysis summary was saved for this review."}
            </p>
          </AccordionSection>

          {/* Suggestions */}
          <AccordionSection
            className="mt-5"
            title="Suggestions"
            description="Select a suggestion to inspect its evidence, proposed documentation, and review history."
          >
            <div className="suggestion-list">
              {filteredSuggestions.length ? (
                <div className="grid gap-0">
                  {filteredSuggestions.map((item, index) => (
                    <button
                      key={item.id}
                      onClick={() => setSelectedId(item.id)}
                      className={`w-full border-b border-slate-100 p-4 text-left transition ${
                        String(selectedId) === String(item.id)
                          ? "soft"
                          : "hover:bg-slate-50"
                      }`}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="text-xs font-bold text-teal-700 dark:text-teal-300">
                          Suggestion {index + 1}
                        </span>

                        <span
                          className={`shrink-0 rounded-full border px-3 py-1 text-xs font-bold capitalize ${
                            String(item.status).toLowerCase() === "rejected"
                              ? "border-red-400 bg-red-50 text-red-700"
                              : String(item.status).toLowerCase() === "approved"
                                ? "border-emerald-400 bg-emerald-50 text-emerald-700"
                                : "border-amber-300 bg-amber-50 text-amber-800"
                          }`}
                        >
                          {pretty(item.status)}
                        </span>
                      </div>

                      <p className="mt-2 break-words text-sm font-semibold leading-5">
                        {item.documentation_file || "Documentation file"}
                      </p>

                      <p className="muted mt-1 break-all text-xs leading-5">
                        Source file: {item.source_file || "Not associated with a program file"}
                      </p>

                      <p className="muted mt-1 line-clamp-2 text-xs leading-5">
                        {item.related_code_component ||
                          item.reason ||
                          "No component label"}
                      </p>
                    </button>
                  ))}
                </div>
              ) : (
                <p className="muted p-5 text-sm">
                  {sourceFileFilter
                    ? `No suggestions are associated with ${sourceFileFilter}. The file can still have been analysed without producing a documentation change.`
                    : "This review contains no suggestions."}
                </p>
              )}
            </div>
          </AccordionSection>

          {selected ? (
            <div className="review-detail-stack mt-5">

              {/* Selected Suggestion */}
              <AccordionSection
                title="Selected Suggestion"
                description={`Suggestion #${selected.id} · ${selected.documentation_file || "Documentation file"}`}
                icon={FileText}
                contentClassName="review-section"
              >
                <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
                  <div className="min-w-0">
                    <p className="text-xs font-bold uppercase tracking-wide text-teal-700 dark:text-teal-300">
                      Selected suggestion · #{selected.id}
                    </p>

                    <h2 className="mt-2 break-words text-xl font-bold">
                      {selected.documentation_file}
                    </h2>

                    <p className="muted mt-2 break-all text-sm">
                      Program source file:{" "}
                      {selected.source_file || "Not associated with a program file"}
                    </p>

                    <p className="muted mt-2 text-sm">
                      Related code:{" "}
                      {selected.related_code_component || "Not specified"}
                    </p>
                    {selected.documentation_file && (
                      <button
                        type="button"
                        onClick={openCurrentDocumentation}
                        disabled={currentDocumentationLoading}
                        className="mt-3 inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-sm font-semibold disabled:opacity-50"
                      >
                        <Eye size={15} />
                        Open Current Documentation
                      </button>
                    )}
                  </div>

                  <span
                    className={`w-fit shrink-0 rounded-full border px-3 py-1 text-xs font-bold capitalize ${
                      isRejected
                        ? "border-red-400 bg-red-50 text-red-700"
                        : isApproved
                          ? "border-emerald-400 bg-emerald-50 text-emerald-700"
                          : "border-amber-300 bg-amber-50 text-amber-800"
                    }`}
                  >
                    {pretty(selected.status)}
                  </span>
                </div>

                {isApproved && (
                  <div className="mt-5 rounded-xl border border-emerald-300 bg-emerald-50 p-4 text-sm text-emerald-800">
                    <p className="font-bold">
                      This suggestion has been approved.
                    </p>
                    <p className="mt-1">
                      Its decision is saved in the suggestion review history.
                    </p>
                  </div>
                )}

                <div className="review-info-grid mt-5">
                  <div className="rounded-xl bg-slate-50 p-4">
                    <p className="muted text-xs font-bold uppercase">
                      Why this change is suggested
                    </p>

                    <p className="mt-2 whitespace-pre-wrap text-sm leading-6">
                      {selected.reason || "No rationale was provided."}
                    </p>
                  </div>

                  <div className="rounded-xl bg-slate-50 p-4">
                    <p className="muted text-xs font-bold uppercase">
                      If documentation is not updated
                    </p>

                    <p className="mt-2 whitespace-pre-wrap text-sm leading-6">
                      {selected.consequence_if_not_updated ||
                        "No consequence details were provided."}
                    </p>
                  </div>
                </div>

                <div className="mt-5 rounded-xl border p-4 sm:p-5">
                  <div className="flex items-center gap-2">
                    <ShieldCheck size={18} />
                    <h3 className="font-semibold">
                      Evidence and validation
                    </h3>
                  </div>

                  <div className="mt-4 grid gap-4 sm:grid-cols-[0.7fr_1.3fr]">
                    <div>
                      <p className="muted text-xs font-semibold uppercase">
                        Validation status
                      </p>

                      <p className="mt-2 text-sm font-semibold capitalize">
                        {pretty(selected.validation_status)}
                      </p>
                    </div>

                    <div className="min-w-0">
                      <p className="muted text-xs font-semibold uppercase">
                        Validation details
                      </p>

                      <p className="mt-2 break-words text-sm leading-6">
                        {selected.validation_details ||
                          "No additional validation details."}
                      </p>
                    </div>
                  </div>

                  <div className="mt-4">
                    <p className="muted mb-2 text-xs font-semibold uppercase">
                      Matched source evidence
                    </p>

                    <pre className="review-code rounded-xl bg-slate-50 p-4 text-xs leading-5">
                      {selected.code_evidence ||
                        "No code evidence was stored for this suggestion."}
                    </pre>
                  </div>
                </div>
              </AccordionSection>

              {/* Proposed Documentation */}
              <AccordionSection
                title="Proposed Documentation"
                description="Edit, save, and review the proposed documentation."
                icon={FileText}
                contentClassName="review-section"
              >
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="muted text-xs leading-5">
                      Edit the proposed content before making a review
                      decision.
                    </p>
                  </div>

                  {!editing && selectedStatus === "pending" && (
                    <button
                      onClick={() => {
                        setEditSuccess("");
                        setEditing(true);
                      }}
                      className="shrink-0 rounded-lg border px-4 py-2 text-sm font-semibold"
                    >
                      Edit proposal
                    </button>
                  )}
                </div>

                <div className="mt-5">
                  <NestedAccordion title="Existing Content">
                    <pre className="max-h-56 overflow-auto whitespace-pre-wrap break-words rounded-xl bg-slate-50 p-4 text-sm leading-6">
                      {selected.existing_content ||
                        "No existing content was recorded."}
                    </pre>
                  </NestedAccordion>
                </div>

                {editing ? (
                  <>
                    <label
                      className="mt-5 block text-sm font-semibold"
                      htmlFor="proposal-editor"
                    >
                      Edit proposed content
                    </label>

                    <textarea
                      id="proposal-editor"
                      value={draft}
                      onChange={(event) => {
                        setDraft(event.target.value);
                        setEditSuccess("");
                      }}
                      rows={14}
                      className="mt-2 w-full rounded-xl p-4 font-mono text-sm leading-6"
                    />

                    <div className="mt-3 flex flex-wrap justify-end gap-2">
                      <button
                        onClick={() => {
                          setDraft(selected.proposed_content || "");
                          setEditing(false);
                          setEditSuccess("");
                        }}
                        className="rounded-lg border px-4 py-2 text-sm"
                      >
                        Cancel
                      </button>

                      <button
                        disabled={saving || !draft.trim()}
                        onClick={saveEdit}
                        className="inline-flex items-center gap-2 rounded-lg bg-teal-700 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50"
                      >
                        <Save size={15} />
                        {saving ? "Saving…" : "Save changes"}
                      </button>
                    </div>
                  </>
                ) : (
                  <div className="mt-5">
                    <p className="muted mb-2 text-xs font-semibold uppercase">
                      Proposed content
                    </p>

                    <pre className="max-h-[560px] overflow-auto whitespace-pre-wrap break-words rounded-xl bg-slate-50 p-4 text-sm leading-7">
                      {selected.proposed_content ||
                        "No proposed content was returned."}
                    </pre>
                  </div>
                )}

                {editSuccess && (
                  <p
                    role="status"
                    className="mt-3 text-sm font-semibold text-emerald-700 dark:text-emerald-300"
                  >
                    {editSuccess}
                  </p>
                )}

                {/* Action buttons */}
                <div className="action-row mt-6 border-t border-slate-100 pt-5">
                  {!isApproved && (
                    <button
                      disabled={generating || saving || publishing}
                      onClick={generateAgain}
                      className="inline-flex items-center gap-2 rounded-lg border border-teal-950 bg-teal-900 px-4 py-2.5 text-sm font-bold text-white hover:bg-teal-950 disabled:cursor-not-allowed disabled:opacity-50 dark:border-teal-950 dark:bg-teal-950 dark:text-white dark:hover:bg-black"
                    >
                      <RefreshCw
                        size={16}
                        className={generating ? "animate-spin" : ""}
                      />
                      {generating ? "Generating…" : "Generate Again"}
                    </button>
                  )}

                  {!isApproved && (
                    <>
                      <button
                        disabled={saving || generating || publishing}
                        onClick={() => decide("reject")}
                        className="reject-button inline-flex items-center gap-2 rounded-lg px-4 py-2.5 text-sm disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        <X size={16} />
                        {isRejected ? "Reject Again" : "Reject"}
                      </button>

                      <button
                        disabled={
                          saving ||
                          generating ||
                          publishing ||
                          !approvalValidated
                        }
                        onClick={() => decide("approve")}
                        title={
                          !approvalValidated
                            ? "Approval requires verified source validation."
                            : "Approve this validated suggestion"
                        }
                        className="inline-flex items-center gap-2 rounded-lg bg-teal-700 px-4 py-2.5 text-sm font-bold text-white hover:bg-teal-800 disabled:cursor-not-allowed disabled:opacity-40"
                      >
                        <Check size={16} />
                        {isRejected ? "Reconsider & Approve" : "Approve"}
                      </button>
                    </>
                  )}

                  {isApproved && (
                    <button
                      disabled={
                        publishing ||
                        generating ||
                        Boolean(savedDocumentationIds[String(selected.id)])
                      }
                      onClick={saveDocumentation}
                      title={
                        savedDocumentationIds[String(selected.id)]
                          ? "This documentation has already been saved to the repository."
                          : "Save the approved documentation to the project repository."
                      }
                      className="inline-flex items-center gap-2 rounded-lg bg-teal-700 px-4 py-2.5 text-sm font-bold text-white hover:bg-teal-800 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      <Save size={16} />
                      {publishing
                        ? "Saving to repository…"
                        : savedDocumentationIds[String(selected.id)]
                          ? "Documentation Saved"
                          : "Save Documentation"}
                    </button>
                  )}
                </div>

                {!approvalValidated && !isApproved && (
                  <p className="mt-3 flex items-start gap-2 text-xs text-amber-700 dark:text-amber-300">
                    <AlertTriangle size={15} className="shrink-0" />
                    Validation is{" "}
                    {pretty(selected.validation_status || "not checked")}.
                    Approval is disabled until the backend reports verified.
                    You can still edit the proposal or reject it.
                  </p>
                )}
              </AccordionSection>

              {/* Suggestion Review History */}
              <AccordionSection
                title="Suggestion Review History"
                description="View saved edits, rejection, and approval decisions."
                icon={History}
                contentClassName="review-section"
              >
                {historyLoading ? (
                  <p className="muted text-sm">
                    Loading history…
                  </p>
                ) : history.length ? (
                  <div className="space-y-5">
                    {history.map((event) => (
                      <div
                        key={event.id}
                        className="relative border-l-2 border-teal-300 pb-2 pl-4"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <p className="text-sm font-semibold capitalize">
                            {pretty(event.event_type)}
                          </p>

                          <span className="muted text-xs">
                            {date(event.created_at)}
                          </span>
                        </div>

                        {event.details && (
                          <p className="muted mt-2 text-sm leading-6">
                            {event.details}
                          </p>
                        )}

                        {event.previous_content != null && (
                          <div className="mt-3">
                            <NestedAccordion title="Previous Content">
                              <pre className="max-h-40 overflow-auto whitespace-pre-wrap rounded-lg bg-slate-50 p-3 text-xs leading-5">
                                {event.previous_content}
                              </pre>
                            </NestedAccordion>
                          </div>
                        )}

                        {event.new_content != null && (
                          <div className="mt-3">
                            <NestedAccordion title="Saved Content">
                              <pre className="max-h-40 overflow-auto whitespace-pre-wrap rounded-lg bg-slate-50 p-3 text-xs leading-5">
                                {event.new_content}
                              </pre>
                            </NestedAccordion>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="muted text-sm">
                    No history events have been recorded for this suggestion
                    yet.
                  </p>
                )}
              </AccordionSection>
            </div>
          ) : (
            <section className="panel mt-5 p-8 text-center">
              <FileText className="mx-auto" />
              <h2 className="mt-3 font-bold">
                {sourceFileFilter
                  ? "No suggestions for this program file"
                  : "No suggestion selected"}
              </h2>
              <p className="muted mt-1 text-sm">
                {sourceFileFilter
                  ? "This file may have been analysed without requiring a documentation change. You can return to the full review to see suggestions for other files."
                  : "Expand Suggestions and choose a suggestion above to inspect it."}
              </p>
            </section>
          )}

          {/* Bottom navigation */}
          <div className="mt-6 flex justify-end border-t border-slate-100 pt-5">
            <Link
              to="/documentation"
              className="inline-flex items-center gap-2 rounded-xl border px-5 py-2.5 text-sm font-semibold text-teal-700 transition hover:bg-slate-50 dark:text-teal-300"
            >
              <ArrowLeft size={16} />
              Back to Documentation
            </Link>
          </div>
        </div>

        {confirmationOpen && selected && (
          <div className="review-modal-backdrop" role="presentation">
            <section
              className="review-modal"
              role="dialog"
              aria-modal="true"
              aria-labelledby="save-documentation-title"
            >
              <div className="flex items-start justify-between gap-4 border-b p-5">
                <div>
                  <h2 id="save-documentation-title" className="text-lg font-bold">
                    Save approved documentation?
                  </h2>
                  <p className="muted mt-1 text-sm">
                    Confirm before changing the documentation file in this project.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setConfirmationOpen(false)}
                  className="rounded-lg border p-2"
                  aria-label="Close confirmation"
                >
                  <X size={18} />
                </button>
              </div>
              <div className="p-5">
                <p className="text-sm leading-6">
                  This will save the approved suggestion to:
                </p>
                <p className="soft mt-2 break-all rounded-lg p-3 font-mono text-sm">
                  {selected.documentation_file || "the project's documentation file"}
                </p>
                <p className="muted mt-3 text-sm leading-6">
                  Continue only if you want SynCode to update this file in the project repository.
                </p>
              </div>
              <div className="flex flex-wrap justify-end gap-2 border-t p-5">
                <button
                  type="button"
                  onClick={() => setConfirmationOpen(false)}
                  className="rounded-lg border px-4 py-2 text-sm font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  onClick={confirmSaveDocumentation}
                  disabled={publishing}
                  className="inline-flex items-center gap-2 rounded-lg bg-teal-700 px-4 py-2 text-sm font-bold text-white disabled:opacity-50"
                >
                  <Save size={15} />
                  {publishing ? "Saving…" : "Confirm Save"}
                </button>
              </div>
            </section>
          </div>
        )}

        {currentDocumentationOpen && (
          <div className="review-modal-backdrop" role="presentation">
            <section
              className="review-modal"
              role="dialog"
              aria-modal="true"
              aria-labelledby="current-documentation-title"
            >
              <div className="flex items-start justify-between gap-4 border-b p-5">
                <div className="min-w-0">
                  <h2 id="current-documentation-title" className="text-lg font-bold">
                    Current Documentation
                  </h2>
                  <p className="muted mt-1 break-all text-xs">
                    {currentDocumentation?.documentation_file || selected?.documentation_file}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setCurrentDocumentationOpen(false)}
                  className="rounded-lg border p-2"
                  aria-label="Close current documentation"
                >
                  <X size={18} />
                </button>
              </div>
              <div className="review-modal-body p-5">
                {currentDocumentationLoading ? (
                  <div className="muted flex items-center gap-2 text-sm">
                    <LoaderCircle size={17} className="animate-spin" />
                    Loading current documentation…
                  </div>
                ) : currentDocumentationError ? (
                  <p role="alert" className="text-sm text-red-700">
                    {currentDocumentationError}
                  </p>
                ) : (
                  <pre className="whitespace-pre-wrap break-words rounded-xl bg-slate-50 p-4 font-mono text-xs leading-6">
                    {currentDocumentation?.content ?? "The documentation file is empty."}
                  </pre>
                )}
              </div>
              <div className="flex justify-end border-t p-5">
                <button
                  type="button"
                  onClick={() => setCurrentDocumentationOpen(false)}
                  className="rounded-lg border px-4 py-2 text-sm font-semibold"
                >
                  Close
                </button>
              </div>
            </section>
          </div>
        )}
      </main>
    </>
  );
}