import { useEffect, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  ExternalLink,
  FileUp,
  FileText,
  GitBranch,
  LoaderCircle,
  RefreshCw,
  Trash2,
  Upload,
} from "lucide-react";

import api from "../lib/api";

function getErrorMessage(error) {
  const detail = error.response?.data?.detail;

  if (typeof detail === "string") return detail;

  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).filter(Boolean).join(", ");
  }

  return error.message || "Something went wrong. Please try again.";
}

function StatusMessage({ type = "info", children, className = "", style = {} }) {
  const styles = {
    info: "border-teal-500/20 bg-teal-500/10 text-teal-800 dark:text-teal-200",
    success:
      "border-emerald-500/20 bg-emerald-500/10 text-emerald-800 dark:text-emerald-200",
    error:
      "border-red-300 bg-red-50 text-red-700 dark:border-red-900 dark:bg-red-950/30 dark:text-red-300",
  };

  const Icon = type === "success" ? CheckCircle2 : AlertCircle;

  return (
    <div
      className={`flex items-start gap-3 rounded-xl border px-4 py-3 text-sm ${styles[type]} ${className}`}
      style={style}
    >
      <Icon size={18} className="mt-0.5 shrink-0" />
      <div>{children}</div>
    </div>
  );
}

function SectionCard({ icon: Icon, title, description, children }) {
  return (
    <section className="sc-surface rounded-2xl border p-5 shadow-sm transition-colors sm:p-6">
      <div className="mb-5 flex items-start gap-3">
        <div className="rounded-xl bg-teal-500/10 p-3 text-teal-600 dark:text-teal-300">
          <Icon size={21} />
        </div>

        <div>
          <h2 className="sc-text font-bold">{title}</h2>
          <p className="sc-muted text-slate-700 dark:text-slate-300 mt-1 text-sm leading-6">
            {description}
          </p>
        </div>
      </div>

      {children}
    </section>
  );
}

export default function GitHub() {
  const [projects, setProjects] = useState([]);
  const [loadingProjects, setLoadingProjects] = useState(true);
  const [projectError, setProjectError] = useState("");

  const [installationStatus, setInstallationStatus] = useState(null);
  const [loadingInstallation, setLoadingInstallation] = useState(true);
  const [installationError, setInstallationError] = useState("");
  const [deletingInstallationId, setDeletingInstallationId] = useState(null);

  const [selectedProjectId, setSelectedProjectId] = useState("");
  const [repositoryUrl, setRepositoryUrl] = useState("");

  const [connecting, setConnecting] = useState(false);
  const [importing, setImporting] = useState(false);
  const [publishing, setPublishing] = useState(false);

  const [reviews, setReviews] = useState([]);
  const [loadingReviews, setLoadingReviews] = useState(false);
  const [reviewError, setReviewError] = useState("");
  const [reviewId, setReviewId] = useState("");
  const [reviewSuggestions, setReviewSuggestions] = useState([]);
  const [loadingSuggestions, setLoadingSuggestions] = useState(false);
  const [suggestionError, setSuggestionError] = useState("");
  const [showPublishConfirmation, setShowPublishConfirmation] = useState(false);
  const [importResult, setImportResult] = useState(null);
  const [publishResult, setPublishResult] = useState(null);

  const [error, setError] = useState("");

  const githubProjects = projects.filter(
    (project) => project.source_type === "github"
  );

  const selectedReview = reviews.find(
    (review) => String(review.id) === String(reviewId)
  );

  const approvedDocumentation = reviewSuggestions.filter(
    (suggestion) => String(suggestion.status || "").toLowerCase() === "approved"
  );

  async function loadInstallationStatus() {
    setLoadingInstallation(true);
    setInstallationError("");

    try {
      const response = await api.get("/github-app/status");
      const data = response.data;

      if (
        !data ||
        typeof data.connected !== "boolean" ||
        !Array.isArray(data.installations)
      ) {
        throw new Error("Unexpected GitHub installation-status response from the server.");
      }

      setInstallationStatus(data);
    } catch (err) {
      setInstallationStatus(null);
      setInstallationError(getErrorMessage(err));
    } finally {
      setLoadingInstallation(false);
    }
  }

  async function handleDeleteInstallation(installation) {
    const account = installation.account_login || "this GitHub account";
    const confirmed = window.confirm(
      `Disconnect ${account} from SynCode? This removes the saved installation connection.`
    );

    if (!confirmed) return;

    setDeletingInstallationId(installation.installation_id);
    setError("");

    try {
      await api.delete(
        `/github-app/installations/${installation.installation_id}`
      );
      await loadInstallationStatus();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setDeletingInstallationId(null);
    }
  }

  async function loadProjects() {
    setLoadingProjects(true);
    setProjectError("");

    try {
      const response = await api.get("/projects/");
      const projectList = response.data;

      if (!Array.isArray(projectList)) {
        throw new Error("Unexpected project-list response from the server.");
      }

      setProjects(projectList);

      const availableProjects = projectList.filter(
        (project) => project.source_type === "github"
      );

      setSelectedProjectId((current) => {
        if (
          current &&
          availableProjects.some(
            (project) => String(project.id) === String(current)
          )
        ) {
          return current;
        }

        return availableProjects.length
          ? String(availableProjects[0].id)
          : "";
      });
    } catch (err) {
      setProjectError(getErrorMessage(err));
    } finally {
      setLoadingProjects(false);
    }
  }

  useEffect(() => {
    loadProjects();
    loadInstallationStatus();
  }, []);

  useEffect(() => {
    let active = true;

    async function loadProjectReviews() {
      if (!selectedProjectId) {
        setReviews([]);
        setReviewId("");
        setReviewError("");
        return;
      }

      setLoadingReviews(true);
      setReviewError("");
      setReviews([]);
      setReviewId("");

      try {
        const response = await api.get(
          `/documentation/projects/${selectedProjectId}/reviews`
        );

        if (!Array.isArray(response.data)) {
          throw new Error("Unexpected documentation-review response from the server.");
        }

        if (active) {
          const eligibleReviews = response.data.filter((review) =>
            ["approved", "partially_approved"].includes(
              String(review.status || "").toLowerCase()
            )
          );
          setReviews(eligibleReviews);
          setReviewId(eligibleReviews.length ? String(eligibleReviews[0].id) : "");
        }
      } catch (err) {
        if (active) {
          setReviewError(getErrorMessage(err));
        }
      } finally {
        if (active) setLoadingReviews(false);
      }
    }

    loadProjectReviews();

    return () => {
      active = false;
    };
  }, [selectedProjectId]);

  useEffect(() => {
    let active = true;

    async function loadReviewSuggestions() {
      if (!reviewId) {
        setReviewSuggestions([]);
        setSuggestionError("");
        return;
      }

      setLoadingSuggestions(true);
      setSuggestionError("");
      setReviewSuggestions([]);

      try {
        const response = await api.get(
          `/documentation/reviews/${reviewId}/suggestions`
        );

        if (!Array.isArray(response.data)) {
          throw new Error("Unexpected documentation-suggestions response from the server.");
        }

        if (active) setReviewSuggestions(response.data);
      } catch (err) {
        if (active) setSuggestionError(getErrorMessage(err));
      } finally {
        if (active) setLoadingSuggestions(false);
      }
    }

    loadReviewSuggestions();

    return () => {
      active = false;
    };
  }, [reviewId]);

  async function handleConnect() {
    setConnecting(true);
    setError("");

    try {
      const response = await api.get("/github-app/install");
      const installationUrl = response.data?.installation_url;

      if (!installationUrl) {
        throw new Error("The server did not return an installation URL.");
      }

      window.location.assign(installationUrl);
    } catch (err) {
      setError(getErrorMessage(err));
      setConnecting(false);
    }
  }

  async function handleImport(event) {
    event.preventDefault();
    setError("");
    setImportResult(null);

    if (!selectedProjectId) {
      setError("Select a GitHub-backed project first.");
      return;
    }

    const trimmedUrl = repositoryUrl.trim();

    if (
      !/^https:\/\/github\.com\/[^/]+\/[^/]+\/?$/.test(
        trimmedUrl.replace(/\.git$/, "")
      )
    ) {
      setError("Enter a valid GitHub repository URL.");
      return;
    }

    setImporting(true);

    try {
      const response = await api.post(
        `/github/${selectedProjectId}/import`,
        {
          repository_url: trimmedUrl,
        }
      );

      setImportResult(response.data);
      setRepositoryUrl("");
      await loadProjects();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setImporting(false);
    }
  }

  function handlePublish(event) {
    event.preventDefault();
    setError("");
    setPublishResult(null);

    const id = Number(reviewId);

    if (!Number.isInteger(id) || id <= 0) {
      setError("Select an eligible documentation review first.");
      return;
    }

    if (loadingSuggestions) {
      setError("Please wait until the selected documentation has loaded.");
      return;
    }

    if (suggestionError) {
      setError("The selected documentation could not be loaded. Refresh the review preview and try again.");
      return;
    }

    if (approvedDocumentation.length === 0) {
      setError("The selected review has no approved documentation available for publishing.");
      return;
    }

    setShowPublishConfirmation(true);
  }

  async function confirmPublish() {
    const id = Number(reviewId);

    if (!Number.isInteger(id) || id <= 0 || approvedDocumentation.length === 0) {
      setShowPublishConfirmation(false);
      setError("The selected documentation is no longer available. Please select the review again.");
      return;
    }

    setShowPublishConfirmation(false);
    setPublishing(true);
    setError("");
    setPublishResult(null);

    try {
      const response = await api.post(
        `/github-publishing/reviews/${id}/publish`
      );

      setPublishResult(response.data);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setPublishing(false);
    }
  }

  const inputClass =
    "sc-surface sc-text w-full rounded-xl border px-4 py-3 text-sm outline-none transition placeholder:text-slate-400 focus:border-teal-500 focus:ring-2 focus:ring-teal-500/20";

  const buttonClass =
    "inline-flex items-center justify-center gap-2 rounded-xl bg-teal-600 px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-teal-700 focus:outline-none focus:ring-2 focus:ring-teal-500 focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60 dark:bg-teal-500 dark:hover:bg-teal-400";

  const secondaryButtonClass =
    "sc-surface sc-text inline-flex items-center justify-center gap-2 rounded-xl border px-4 py-3 text-sm font-semibold transition hover:border-teal-500/40 hover:bg-teal-500/10 disabled:cursor-not-allowed disabled:opacity-60";

  return (
    <div className="space-y-7 pb-10">

      {/* Page heading */}
      <section className="relative overflow-hidden rounded-3xl border border-teal-500/20 bg-gradient-to-br from-teal-500/10 via-cyan-500/5 to-transparent p-6 md:p-8">
        <div className="absolute -right-10 -top-16 h-48 w-48 rounded-full bg-teal-500/10 blur-3xl" />

        <div className="relative flex flex-col justify-between gap-5 sm:flex-row sm:items-end">
          <div>
            <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-teal-500/20 bg-teal-500/10 px-3 py-1.5 text-xs font-bold uppercase tracking-wider text-teal-700 dark:text-teal-300">
              <GitBranch size={15} />
              Workspace Integration
            </div>

            <h1 className="sc-text text-3xl font-black tracking-tight md:text-4xl">
              GitHub Integration
            </h1>

            <p className="sc-muted text-slate-700 dark:text-slate-300 mt-3 max-w-2xl text-sm leading-7">
              Connect your GitHub account, import repositories into SynCode,
              and publish approved documentation changes.
            </p>
          </div>

          <button
            onClick={loadProjects}
            disabled={loadingProjects}
            className={secondaryButtonClass}
          >
            <RefreshCw
              size={16}
              className={loadingProjects ? "animate-spin" : ""}
            />
            Refresh projects
          </button>
        </div>
      </section>

      {/* Errors */}
      {error && (
        <StatusMessage type="error">{error}</StatusMessage>
      )}

      {/* GitHub connection and repository import */}
      <div className="grid gap-6 lg:grid-cols-2">

        <SectionCard
          icon={GitBranch}
          title="GitHub App connection"
          description="Authorize SynCode through the configured GitHub App installation flow."
        >
          <div className="sc-soft rounded-xl border border-[var(--sc-border)] p-4">
            {loadingInstallation ? (
              <div className="flex items-center gap-2">
                <LoaderCircle size={17} className="animate-spin text-teal-600" />
                <p className="sc-muted text-slate-700 dark:text-slate-300 text-sm">Checking GitHub installation...</p>
              </div>
            ) : installationError ? (
              <div className="space-y-3">
                <StatusMessage type="error">
                  Unable to load GitHub installation status: {installationError}
                </StatusMessage>
                <button
                  type="button"
                  onClick={loadInstallationStatus}
                  className={secondaryButtonClass}
                >
                  <RefreshCw size={16} />
                  Retry status check
                </button>
              </div>
            ) : installationStatus?.connected ? (
              <div className="space-y-4">
                <StatusMessage
                  type="success"
                  className="font-semibold shadow-sm"
                  style={{ backgroundColor: "#166534", color: "#ffffff", borderColor: "#14532d" }}
                >
                  GitHub App is connected. {installationStatus.installations.length} installation
                  {installationStatus.installations.length === 1 ? "" : "s"} available.
                </StatusMessage>
                {installationStatus.installations.map((installation) => (
                  <div
                    key={installation.installation_id}
                    className="rounded-lg border border-[var(--sc-border)] p-3"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="sc-text font-semibold">
                        {installation.account_login || "GitHub account"}
                      </p>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded-full bg-emerald-500/10 px-2.5 py-1 text-xs font-semibold text-emerald-700 dark:text-emerald-300">
                          Connected
                        </span>
                        <button
                          type="button"
                          onClick={() => handleDeleteInstallation(installation)}
                          disabled={deletingInstallationId === installation.installation_id}
                          className="inline-flex items-center gap-1.5 rounded-lg border border-red-300 px-3 py-1.5 text-xs font-semibold text-red-700 transition hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-60 dark:border-red-900 dark:text-red-300 dark:hover:bg-red-950/40"
                        >
                          {deletingInstallationId === installation.installation_id ? (
                            <LoaderCircle size={14} className="animate-spin" />
                          ) : (
                            <Trash2 size={14} />
                          )}
                          Disconnect
                        </button>
                      </div>
                    </div>
                    <dl className="sc-muted text-slate-700 dark:text-slate-300 mt-3 grid gap-2 text-xs sm:grid-cols-2">
                      <div>
                        <dt className="font-semibold">Installation ID</dt>
                        <dd className="mt-0.5">{installation.installation_id}</dd>
                      </div>
                      <div>
                        <dt className="font-semibold">Account type</dt>
                        <dd className="mt-0.5">{installation.account_type || "—"}</dd>
                      </div>
                      <div>
                        <dt className="font-semibold">Repository access</dt>
                        <dd className="mt-0.5">
                          {installation.repository_selection || "—"}
                        </dd>
                      </div>
                      <div>
                        <dt className="font-semibold">Connected</dt>
                        <dd className="mt-0.5">
                          {installation.connected_at
                            ? new Date(installation.connected_at).toLocaleString()
                            : "Date unavailable"}
                        </dd>
                      </div>
                    </dl>
                  </div>
                ))}
              </div>
            ) : (
              <div className="space-y-2">
                <p className="sc-text text-sm font-semibold">GitHub App is not connected.</p>
                <p className="sc-muted text-slate-700 dark:text-slate-300 text-xs leading-5">
                  Install the SynCode GitHub App to connect an account and import repositories.
                </p>
              </div>
            )}
          </div>

          <div className="mt-5 grid gap-3 sm:grid-cols-2">
            <button
              type="button"
              onClick={handleConnect}
              disabled={connecting}
              className={buttonClass}
            >
            {connecting ? (
              <LoaderCircle size={17} className="animate-spin" />
            ) : (
              <ExternalLink size={17} />
            )}
              Continue to GitHub installation
            </button>
            <button
              type="button"
              onClick={loadInstallationStatus}
              disabled={loadingInstallation}
              className={secondaryButtonClass}
            >
              <RefreshCw size={16} className={loadingInstallation ? "animate-spin" : ""} />
              Refresh installation status
            </button>
          </div>
        </SectionCard>

        <SectionCard
          icon={Upload}
          title="Import a repository"
          description="Import a GitHub repository as a new version of an existing GitHub-backed SynCode project."
        >
          {loadingProjects ? (
            <div className="sc-soft flex items-center gap-2 rounded-xl p-4">
              <LoaderCircle size={17} className="animate-spin text-teal-600" />
              <p className="sc-muted text-slate-700 dark:text-slate-300 text-sm">Loading projects...</p>
            </div>
          ) : projectError ? (
            <StatusMessage type="error">{projectError}</StatusMessage>
          ) : githubProjects.length === 0 ? (
            <StatusMessage>
              No GitHub-backed projects found. Create a project with source
              type GitHub in the Projects section first.
            </StatusMessage>
          ) : (
            <form onSubmit={handleImport} className="space-y-4">
              <div>
                <label className="sc-muted text-slate-700 dark:text-slate-300 mb-2 block text-sm font-semibold">
                  SynCode project
                </label>

                <select
                  value={selectedProjectId}
                  onChange={(event) =>
                    setSelectedProjectId(event.target.value)
                  }
                  className={inputClass}
                >
                  {githubProjects.map((project) => (
                    <option key={project.id} value={project.id}>
                      {project.name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="sc-muted text-slate-700 dark:text-slate-300 mb-2 block text-sm font-semibold">
                  GitHub repository URL
                </label>

                <input
                  type="url"
                  value={repositoryUrl}
                  onChange={(event) =>
                    setRepositoryUrl(event.target.value)
                  }
                  placeholder="https://github.com/owner/repository"
                  className={inputClass}
                  required
                />
              </div>

              <button
                type="submit"
                disabled={importing}
                className={`${buttonClass} w-full`}
              >
                {importing ? (
                  <LoaderCircle size={17} className="animate-spin" />
                ) : (
                  <FileUp size={17} />
                )}
                Import repository
              </button>
            </form>
          )}

          {importResult && (
            <div className="mt-4">
              <StatusMessage type="success">
                Repository import completed. Created version{" "}
                <strong>{importResult.version_number ?? "—"}</strong>.
              </StatusMessage>
            </div>
          )}
        </SectionCard>

        {/* Documentation publishing */}
        <div className="lg:col-span-2">
          <SectionCard
            icon={FileUp}
            title="Publish approved documentation"
            description="Publish approved documentation associated with a saved documentation review."
          >
            <form
              onSubmit={handlePublish}
              className="grid gap-4 sm:grid-cols-[1fr_auto] sm:items-end"
            >
              <div>
                <label className="sc-muted text-slate-700 dark:text-slate-300 mb-2 block text-sm font-semibold">
                  Approved documentation review
                </label>

                <select
                  value={reviewId}
                  onChange={(event) => {
                    setReviewId(event.target.value);
                    setPublishResult(null);
                    setError("");
                  }}
                  className={inputClass}
                  disabled={!selectedProjectId || loadingReviews || reviews.length === 0}
                  required
                >
                  {loadingReviews ? (
                    <option value="">Loading eligible reviews...</option>
                  ) : reviews.length === 0 ? (
                    <option value="">No eligible reviews available</option>
                  ) : (
                    reviews.map((review) => {
                      const createdAt = review.created_at
                        ? new Date(review.created_at).toLocaleString()
                        : "Date unavailable";
                      const readableStatus = String(review.status || "")
                        .replaceAll("_", " ")
                        .replace(/\b\w/g, (character) => character.toUpperCase());

                      return (
                        <option key={review.id} value={review.id}>
                          #{review.id} — {review.title} — {readableStatus} — {createdAt}
                        </option>
                      );
                    })
                  )}
                </select>

                <p className="sc-muted text-slate-700 dark:text-slate-300 mt-2 text-xs">
                  Only approved and partially approved reviews for this GitHub project are listed.
                  The selected review determines exactly which approved documentation files are published.
                </p>

                <div className="sc-soft mt-4 rounded-xl border border-[var(--sc-border)] p-4">
                  <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <FileText size={17} className="text-teal-600 dark:text-teal-300" />
                      <h3 className="sc-text text-sm font-bold">Documentation to be published</h3>
                    </div>
                    {selectedReview && (
                      <span className="sc-muted text-xs">Review #{selectedReview.id}</span>
                    )}
                  </div>

                  {loadingSuggestions ? (
                    <div className="sc-muted flex items-center gap-2 py-3 text-sm">
                      <LoaderCircle size={16} className="animate-spin" />
                      Loading documentation preview...
                    </div>
                  ) : suggestionError ? (
                    <StatusMessage type="error">{suggestionError}</StatusMessage>
                  ) : !reviewId ? (
                    <p className="sc-muted text-sm">Select a review to preview its approved documentation.</p>
                  ) : approvedDocumentation.length === 0 ? (
                    <p className="sc-muted text-sm">
                      This review has no approved documentation files available to publish.
                    </p>
                  ) : (
                    <div className="space-y-4">
                      <p className="sc-muted text-xs">
                        {approvedDocumentation.length} approved file
                        {approvedDocumentation.length === 1 ? "" : "s"} will be sent to the connected GitHub repository.
                      </p>
                      {approvedDocumentation.map((document) => (
                        <article key={document.id} className="overflow-hidden rounded-xl border border-[var(--sc-border)]">
                          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--sc-border)] px-3 py-2.5">
                            <p className="sc-text break-all text-sm font-semibold">{document.documentation_file}</p>
                            <span className="rounded-full bg-emerald-500/10 px-2.5 py-1 text-xs font-semibold text-emerald-700 dark:text-emerald-300">
                              Approved
                            </span>
                          </div>
                          <pre className="sc-text max-h-80 overflow-auto whitespace-pre-wrap break-words px-3 py-3 text-xs leading-6">
                            {document.proposed_content}
                          </pre>
                        </article>
                      ))}
                    </div>
                  )}
                </div>

                {reviewError && (
                  <div className="mt-3">
                    <StatusMessage type="error">{reviewError}</StatusMessage>
                  </div>
                )}

                {!loadingReviews && !reviewError && reviews.length === 0 && selectedProjectId && (
                  <p className="sc-muted text-slate-700 dark:text-slate-300 mt-2 text-xs">
                    Approve at least one documentation suggestion in Documentation Intelligence,
                    then refresh this page to load an eligible review.
                  </p>
                )}
              </div>

              <button
                type="submit"
                disabled={publishing || loadingReviews || !reviewId}
                className={buttonClass}
              >
                {publishing ? (
                  <LoaderCircle size={17} className="animate-spin" />
                ) : (
                  <Upload size={17} />
                )}
                Publish documentation
              </button>
            </form>

            {publishResult && (
              <div className="mt-5">
                <StatusMessage type="success">
                  The publishing endpoint returned a response.
                </StatusMessage>

                <pre className="sc-soft sc-text mt-3 max-h-72 overflow-auto rounded-xl border border-[var(--sc-border)] p-4 text-xs">
                  {JSON.stringify(publishResult, null, 2)}
                </pre>
              </div>
            )}
          </SectionCard>
        </div>
      </div>

      {showPublishConfirmation && (
        <div
          className="fixed inset-0 z-[100] flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm"
          role="presentation"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) setShowPublishConfirmation(false);
          }}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="publish-confirmation-title"
            className="sc-surface w-full max-w-xl rounded-2xl border border-[var(--sc-border)] p-5 shadow-2xl sm:p-6"
          >
            <div className="mb-4 flex items-start gap-3">
              <div className="rounded-xl bg-amber-500/10 p-3 text-amber-600 dark:text-amber-300">
                <AlertCircle size={22} />
              </div>
              <div className="min-w-0 flex-1">
                <h2 id="publish-confirmation-title" className="sc-text text-lg font-bold">
                  Publish documentation to GitHub?
                </h2>
                <p className="sc-muted mt-1 text-sm leading-6">
                  This action will directly create or update files in your connected GitHub repository.
                  The repository contents will change when you confirm.
                </p>
              </div>
            </div>

            <div className="sc-soft mb-5 rounded-xl border border-[var(--sc-border)] p-4">
              <p className="sc-text text-sm font-semibold">
                {selectedReview?.title || "Selected documentation review"}
                {selectedReview ? ` — Review #${selectedReview.id}` : ""}
              </p>
              <p className="sc-muted mt-1 text-xs">
                The following {approvedDocumentation.length} approved file
                {approvedDocumentation.length === 1 ? "" : "s"} will be published:
              </p>
              <ul className="mt-3 space-y-2">
                {approvedDocumentation.map((document) => (
                  <li key={document.id} className="flex items-start gap-2 text-sm">
                    <FileText size={15} className="mt-0.5 shrink-0 text-teal-600 dark:text-teal-300" />
                    <span className="sc-text break-all">{document.documentation_file}</span>
                  </li>
                ))}
              </ul>
            </div>

            <StatusMessage type="error" className="mb-5">
              Please verify the preview before continuing. Confirming will send these approved
              documentation changes to GitHub; this is not just a local SynCode save.
            </StatusMessage>

            <div className="flex flex-col-reverse justify-end gap-3 sm:flex-row">
              <button
                type="button"
                onClick={() => setShowPublishConfirmation(false)}
                className={secondaryButtonClass}
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={confirmPublish}
                disabled={publishing || loadingSuggestions || approvedDocumentation.length === 0}
                className={buttonClass}
              >
                <Upload size={16} />
                Confirm &amp; publish to GitHub
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}