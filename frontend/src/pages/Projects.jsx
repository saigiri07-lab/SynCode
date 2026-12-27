
import { useEffect, useRef, useState } from "react";
import api from "../lib/api";

const MAX_ZIP_SIZE = 50 * 1024 * 1024;

const initialForm = {
  name: "",
  description: "",
  source_type: "github",
  repository_url: "",
};

const themeStyles = `
.projects-page { color: #252f35; }
.projects-page .surface { background: #ffffff; border: 1px solid #e2e7e9; color: #252f35; }
.projects-page .muted { color: #68777e; }
.projects-page .accent { color: #168b91; }
.projects-page .accent-bg { background: #e8f4f4; color: #167d83; }
.projects-page .field { background: #ffffff; border: 1px solid #dce3e6; color: #252f35; }
.projects-page .field:focus { outline: none; border-color: #48a9ad; box-shadow: 0 0 0 3px rgb(72 169 173 / 13%); }
.projects-page .primary { background: #218e94; color: #ffffff; }
.projects-page .primary:hover { background: #18777d; }
.projects-page .hero { background: #f4f8f9; color: #252f35; border: 1px solid #e3eaec; }
.projects-page .divider { border-color: #e7ecee; }
.projects-page .modal { background: #ffffff; color: #252f35; border: 1px solid #e2e7e9; }
.projects-page .modal label { color: #34434a; }
.projects-page .modal input, .projects-page .modal textarea { background: #ffffff; color: #252f35; border-color: #dce3e6; }
.projects-page .modal input::placeholder, .projects-page .modal textarea::placeholder { color: #89959a; }
.projects-page .modal option { background: #ffffff; color: #252f35; }

[data-theme="dark"] .projects-page { color: #e7eeee; }
[data-theme="dark"] .projects-page .surface { background: #222c30; border-color: #3b484d; color: #edf3f4; }
[data-theme="dark"] .projects-page .muted { color: #aab8bc; }
[data-theme="dark"] .projects-page .accent { color: #78c6c8; }
[data-theme="dark"] .projects-page .accent-bg { background: #263d40; color: #8bd1d1; }
[data-theme="dark"] .projects-page .field { background: #1c272b; color: #e7eeee; border-color: #405057; }
[data-theme="dark"] .projects-page .field option { background: #222c30; color: #e7eeee; }
[data-theme="dark"] .projects-page .primary { background: #237f83; color: #ffffff; }
[data-theme="dark"] .projects-page .primary:hover { background: #29969a; }
[data-theme="dark"] .projects-page .hero { background: #202c30; color: #edf3f4; border-color: #3b484d; }
[data-theme="dark"] .projects-page .divider { border-color: #3b484d; }
[data-theme="dark"] .projects-page .modal { background: #222c30; color: #edf3f4; border-color: #3b484d; }
[data-theme="dark"] .projects-page .modal label { color: #d9e4e6; }
[data-theme="dark"] .projects-page .modal input, [data-theme="dark"] .projects-page .modal textarea { background: #1c272b; color: #e7eeee; border-color: #405057; }
[data-theme="dark"] .projects-page .modal input::placeholder, [data-theme="dark"] .projects-page .modal textarea::placeholder { color: #899da2; }
[data-theme="dark"] .projects-page .modal option { background: #222c30; color: #e7eeee; }
`;

function getErrorMessage(error) {
  const detail = error.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((item) => item.msg).join(", ");
  return error.message || "Something went wrong. Please try again.";
}

function formatDate(date) {
  if (!date) return "Date unavailable";
  return new Date(date).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

function formatFileSize(bytes) {
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function validateZipFile(file) {
  if (!file) return "";
  if (!file.name.toLowerCase().endsWith(".zip")) return "Only ZIP archives are accepted.";
  if (file.size > MAX_ZIP_SIZE) return "The ZIP archive must not exceed 50 MB.";
  return "";
}

function ProjectModal({ project, onClose, onSubmit, saving, error }) {
  const [form, setForm] = useState(
    project
      ? {
          name: project.name || "",
          description: project.description || "",
          source_type: project.source_type,
          repository_url: project.repository_url || "",
        }
      : initialForm
  );

  const [zipFile, setZipFile] = useState(null);
  const [fileError, setFileError] = useState("");

  function updateField(event) {
    const { name, value } = event.target;
    setForm((previous) => ({ ...previous, [name]: value }));
  }

  function handleSubmit(event) {
    event.preventDefault();

    const zipError =
      form.source_type === "zip" && !project ? validateZipFile(zipFile) : "";

    if (zipError) {
      setFileError(zipError);
      return;
    }

    if (!form.name.trim()) return;
    if (form.source_type === "github" && !form.repository_url.trim()) return;

    onSubmit(form, zipFile);
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-sm"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !saving) onClose();
      }}
    >
      <div className="modal max-h-[90vh] w-full max-w-xl overflow-y-auto rounded-3xl p-6 shadow-2xl sm:p-8">
        <div className="mb-7 flex items-start justify-between gap-4">
          <div>
            <p className="accent mb-2 text-xs font-bold uppercase tracking-[0.2em]">
              {project ? "Project settings" : "New workspace"}
            </p>
            <h2 className="text-2xl font-bold tracking-tight">
              {project ? "Edit project" : "Create a project"}
            </h2>
            <p className="muted mt-2 text-sm leading-6">
              {project
                ? "Update your project's information."
                : "Connect a GitHub repository or upload your code as a ZIP archive."}
            </p>
          </div>
          <button type="button" onClick={onClose} disabled={saving}
            aria-label="Close dialog" className="rounded-xl p-2 transition hover:bg-slate-100 disabled:opacity-50">
            ✕
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-5">
          <div>
            <label className="mb-2 block text-sm font-semibold">Project name</label>
            <input required maxLength={100} name="name" value={form.name}
              onChange={updateField} placeholder="e.g. Smart Code Analyzer"
              className="field w-full rounded-xl px-4 py-3 text-sm outline-none" />
          </div>

          <div>
            <label className="mb-2 block text-sm font-semibold">
              Description <span className="muted ml-2 font-normal">(Optional)</span>
            </label>
            <textarea name="description" value={form.description} onChange={updateField}
              rows={3} placeholder="What does this project do?"
              className="field w-full resize-none rounded-xl px-4 py-3 text-sm outline-none" />
          </div>

          <div>
            <label className="mb-3 block text-sm font-semibold">Project source</label>
            <div className="grid grid-cols-2 gap-3">
              {[
                { value: "github", title: "GitHub", description: "Connect a repository" },
                { value: "zip", title: "ZIP archive", description: "Upload your code" },
              ].map((option) => (
                <button key={option.value} type="button" disabled={Boolean(project)}
                  onClick={() => setForm((previous) => ({
                    ...previous, source_type: option.value, repository_url: "",
                  }))}
                  className={`surface rounded-2xl border p-4 text-left transition ${
                    form.source_type === option.value
                      ? "border-teal-400 bg-teal-50"
                      : "hover:border-teal-300"
                  } ${project ? "cursor-not-allowed opacity-70" : ""}`}>
                  <span className="block text-sm font-bold">{option.title}</span>
                  <span className="muted mt-1 block text-xs">{option.description}</span>
                </button>
              ))}
            </div>
            {project && <p className="muted mt-2 text-xs">The project source type cannot be changed.</p>}
          </div>

          {form.source_type === "github" && (
            <div>
              <label className="mb-2 block text-sm font-semibold">GitHub repository URL</label>
              <input required type="url" name="repository_url" value={form.repository_url}
                onChange={updateField} placeholder="https://github.com/username/repository"
                className="field w-full rounded-xl px-4 py-3 text-sm outline-none" />
            </div>
          )}

          {form.source_type === "zip" && !project && (
            <div>
              <label className="mb-2 block text-sm font-semibold">
                Initial ZIP upload <span className="muted ml-2 font-normal">(Optional)</span>
              </label>
              <label className="flex cursor-pointer flex-col items-center rounded-2xl border-2 border-dashed border-slate-300 bg-slate-50 px-4 py-6 text-center transition hover:bg-slate-100">
                <span className="accent mb-2 text-2xl">↑</span>
                <span className="text-sm font-semibold">{zipFile ? zipFile.name : "Choose a ZIP file"}</span>
                <span className="muted mt-1 text-xs">ZIP archives only · Maximum 50 MB</span>
                <input type="file" accept=".zip,application/zip" className="hidden"
                  onChange={(event) => {
                    const file = event.target.files?.[0] || null;
                    setZipFile(file);
                    setFileError(validateZipFile(file));
                  }} />
              </label>
              {zipFile && <p className="muted mt-2 text-xs">Selected: {formatFileSize(zipFile.size)}</p>}
              {fileError && <p className="mt-2 text-sm text-rose-600">{fileError}</p>}
            </div>
          )}

          {error && <div className="rounded-xl border border-rose-300 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div>}

          <div className="flex flex-col-reverse gap-3 pt-2 sm:flex-row sm:justify-end">
            <button type="button" onClick={onClose} disabled={saving}
              className="surface rounded-xl px-5 py-3 text-sm font-semibold transition hover:opacity-80 disabled:opacity-50">
              Cancel
            </button>
            <button type="submit" disabled={saving || Boolean(fileError)}
              className="primary rounded-xl px-6 py-3 text-sm font-semibold shadow-sm transition disabled:cursor-not-allowed disabled:opacity-60">
              {saving ? "Saving..." : project ? "Save changes" : "Create project"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

function DeleteConfirmationModal({
  title, message, details, confirmLabel = "Delete",
  deleting = false, error = "", onClose, onConfirm,
}) {
  return (
    <div className="fixed inset-0 z-[70] flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-sm"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !deleting) onClose();
      }}>
      <div className="modal w-full max-w-md rounded-3xl p-6 shadow-2xl sm:p-7"
        role="dialog" aria-modal="true" aria-labelledby="delete-dialog-title"
        aria-describedby="delete-dialog-message">
        <div className="flex items-start gap-4">
          <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-rose-100 text-rose-600">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
              strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"
              className="h-6 w-6" aria-hidden="true">
              <path d="M3 6h18" /><path d="M8 6V4h8v2" />
              <path d="m19 6-1 14H6L5 6" /><path d="M10 11v5M14 11v5" />
            </svg>
          </div>
          <div className="min-w-0 flex-1">
            <h2 id="delete-dialog-title" className="text-xl font-bold tracking-tight">{title}</h2>
            <p id="delete-dialog-message" className="muted mt-2 text-sm leading-6">{message}</p>
          </div>
          <button type="button" onClick={onClose} disabled={deleting}
            aria-label="Close confirmation dialog" className="rounded-xl p-2 transition hover:bg-slate-100 disabled:opacity-50">✕</button>
        </div>
        {details && <div className="mt-5 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs leading-5 text-amber-900">{details}</div>}
        {error && <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div>}
        <div className="mt-7 flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
          <button type="button" onClick={onClose} disabled={deleting}
            className="surface rounded-xl px-5 py-3 text-sm font-semibold transition hover:opacity-80 disabled:opacity-50">Cancel</button>
          <button type="button" onClick={onConfirm} disabled={deleting}
            className="rounded-xl bg-rose-600 px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-rose-700 disabled:opacity-60">
            {deleting ? "Deleting..." : confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}

function VersionPanel({ project, onClose }) {
  const [versions, setVersions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState("");
  const [selectedFile, setSelectedFile] = useState(null);
  const [success, setSuccess] = useState("");
  const [pendingVersionDelete, setPendingVersionDelete] = useState(null);
  const [deletingVersionId, setDeletingVersionId] = useState(null);
  const [deleteVersionError, setDeleteVersionError] = useState("");
  const fileInputRef = useRef(null);

  async function loadVersions() {
    try {
      setError("");
      const response = await api.get(`/projects/${project.id}/versions`);
      setVersions(response.data);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadVersions(); }, [project.id]);

  async function handleUpload(event) {
    event.preventDefault();
    if (!selectedFile) {
      setUploadError("Please select a ZIP archive first.");
      return;
    }
    const validationError = validateZipFile(selectedFile);
    if (validationError) {
      setUploadError(validationError);
      return;
    }

    setUploading(true);
    setUploadError("");
    setSuccess("");

    try {
      const formData = new FormData();
      formData.append("file", selectedFile);
      const response = await api.post(`/uploads/${project.id}/zip`, formData);
      setSuccess(`Version ${response.data.version_number} uploaded successfully.`);
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
      setLoading(true);
      await loadVersions();
    } catch (err) {
      setUploadError(getErrorMessage(err));
    } finally {
      setUploading(false);
    }
  }

  async function confirmDeleteVersion() {
    if (!pendingVersionDelete) return;
    const version = pendingVersionDelete;
    setDeletingVersionId(version.id);
    setDeleteVersionError("");
    setSuccess("");

    try {
      await api.delete(`/projects/${project.id}/versions/${version.id}`);
      setPendingVersionDelete(null);
      setSuccess(`Version ${version.version_number} deleted successfully.`);
      setLoading(true);
      await loadVersions();
    } catch (err) {
      setDeleteVersionError(getErrorMessage(err));
    } finally {
      setDeletingVersionId(null);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-sm">
      <div className="surface max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-3xl p-6 shadow-2xl sm:p-8">
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="accent text-xs font-bold uppercase tracking-[0.2em]">Project history</p>
            <h2 className="mt-2 text-2xl font-bold">Versions</h2>
            <p className="muted mt-1 text-sm">{project.name}</p>
          </div>
          <button type="button" onClick={onClose} aria-label="Close version history"
            className="rounded-xl p-2 transition hover:bg-slate-100">✕</button>
        </div>

        {project.source_type === "zip" && (
          <form onSubmit={handleUpload} className="mt-7 rounded-2xl border border-slate-200 bg-slate-50 p-5">
            <h3 className="font-semibold">Upload a new version</h3>
            <p className="muted mt-1 text-xs">Upload another ZIP archive to create the next version.</p>
            <input ref={fileInputRef} type="file" accept=".zip,application/zip"
              onChange={(event) => {
                const file = event.target.files?.[0] || null;
                setSelectedFile(file);
                setUploadError(validateZipFile(file));
                setSuccess("");
              }}
              className="muted mt-4 block w-full text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-slate-200 file:px-4 file:py-2 file:text-sm file:font-semibold file:text-slate-700" />
            {selectedFile && <p className="muted mt-2 text-xs">{selectedFile.name} · {formatFileSize(selectedFile.size)}</p>}
            {uploadError && <p className="mt-3 text-sm text-rose-600">{uploadError}</p>}
            {success && <p className="mt-3 text-sm text-teal-700">{success}</p>}
            <button type="submit" disabled={uploading || !selectedFile || Boolean(uploadError)}
              className="primary mt-4 rounded-xl px-5 py-2.5 text-sm font-semibold transition disabled:opacity-50">
              {uploading ? "Uploading..." : "Upload new version"}
            </button>
          </form>
        )}

        {project.source_type === "github" && (
          <div className="surface muted mt-6 rounded-xl p-4 text-sm">
            GitHub versions are created when the repository is imported.
          </div>
        )}

        <div className="mt-7">
          <div className="mb-4 flex items-center justify-between">
            <h3 className="font-semibold">Version history</h3>
            <span className="accent-bg rounded-full px-3 py-1 text-xs font-semibold">{versions.length} versions</span>
          </div>
          {loading ? (
            <p className="muted py-8 text-center text-sm">Loading version history...</p>
          ) : error ? (
            <div className="rounded-xl bg-rose-50 p-4 text-sm text-rose-700">
              {error}
              <button type="button" onClick={() => { setLoading(true); loadVersions(); }}
                className="ml-2 font-semibold underline">Retry</button>
            </div>
          ) : versions.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-slate-300 px-5 py-9 text-center">
              <p className="font-medium">No versions yet</p>
              <p className="muted mt-1 text-sm">
                {project.source_type === "zip"
                  ? "Upload a ZIP archive to create your first version."
                  : "No version records are available for this project yet."}
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              {versions.map((version) => (
                <div key={version.id} className="surface flex items-center justify-between gap-4 rounded-2xl p-4">
                  <div className="flex items-center gap-3">
                    <div className="accent-bg flex h-10 w-10 shrink-0 items-center justify-center rounded-xl text-sm font-bold">v{version.version_number}</div>
                    <div>
                      <p className="text-sm font-semibold">Version {version.version_number}</p>
                      <p className="muted mt-1 text-xs">{formatDate(version.created_at)}</p>
                    </div>
                  </div>
                  <div className="flex shrink-0 items-center gap-2">
                    <span className="accent-bg rounded-full px-3 py-1 text-xs font-medium">{version.source_type.toUpperCase()}</span>
                    <button type="button" onClick={() => {
                      setDeleteVersionError("");
                      setPendingVersionDelete(version);
                    }} disabled={deletingVersionId === version.id}
                      aria-label={`Delete version ${version.version_number}`}
                      title={`Delete version ${version.version_number}`}
                      className="rounded-xl border border-rose-200 p-2 text-rose-600 transition hover:bg-rose-50 disabled:opacity-50">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
                        strokeLinecap="round" strokeLinejoin="round" className="h-4 w-4" aria-hidden="true">
                        <path d="M3 6h18" /><path d="M8 6V4h8v2" />
                        <path d="m19 6-1 14H6L5 6" /><path d="M10 11v5M14 11v5" />
                      </svg>
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="mt-7 flex justify-end">
          <button type="button" onClick={onClose}
            className="surface rounded-xl px-5 py-2.5 text-sm font-semibold transition hover:opacity-80">Close</button>
        </div>
      </div>

      {pendingVersionDelete && (
        <DeleteConfirmationModal
          title="Delete this version?"
          message={`Are you sure you want to delete Version ${pendingVersionDelete.version_number} of ${project.name}?`}
          details="This permanently deletes this version, its documentation reviews, suggestions, review history, and performance records. Other project versions will remain unaffected. This action cannot be undone."
          confirmLabel="Delete version"
          deleting={deletingVersionId === pendingVersionDelete.id}
          error={deleteVersionError}
          onClose={() => {
            if (!deletingVersionId) {
              setPendingVersionDelete(null);
              setDeleteVersionError("");
            }
          }}
          onConfirm={confirmDeleteVersion}
        />
      )}
    </div>
  );
}

export default function Projects() {
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [pageError, setPageError] = useState("");
  const [modalError, setModalError] = useState("");
  const [saving, setSaving] = useState(false);
  const [showModal, setShowModal] = useState(false);
  const [editingProject, setEditingProject] = useState(null);
  const [selectedProject, setSelectedProject] = useState(null);
  const [deletingId, setDeletingId] = useState(null);
  const [pendingProjectDelete, setPendingProjectDelete] = useState(null);
  const [projectDeleteError, setProjectDeleteError] = useState("");
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("all");
  const [notice, setNotice] = useState("");

  async function loadProjects() {
    try {
      setPageError("");
      const response = await api.get("/projects/");
      setProjects(response.data);
    } catch (err) {
      setPageError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadProjects(); }, []);

  function openCreateModal() {
    setEditingProject(null);
    setModalError("");
    setShowModal(true);
  }

  function openEditModal(project) {
    setEditingProject(project);
    setModalError("");
    setShowModal(true);
  }

  function closeModal() {
    if (saving) return;
    setShowModal(false);
    setEditingProject(null);
    setModalError("");
  }

  async function handleSave(form, zipFile) {
    if (!editingProject && form.source_type === "zip" && zipFile) {
      const validationError = validateZipFile(zipFile);
      if (validationError) {
        setModalError(validationError);
        return;
      }
    }

    if (!form.name.trim()) {
      setModalError("Project name is required.");
      return;
    }

    if (form.source_type === "github" && !form.repository_url.trim()) {
      setModalError("GitHub repository URL is required.");
      return;
    }

    setSaving(true);
    setModalError("");
    setNotice("");

    const payload = {
      name: form.name.trim(),
      description: form.description.trim() || null,
      source_type: form.source_type,
      repository_url: form.source_type === "github" ? form.repository_url.trim() : null,
    };

    try {
      if (editingProject) {
        await api.put(`/projects/${editingProject.id}`, payload);
        setNotice("Project updated successfully.");
      } else {
        const response = await api.post("/projects/", payload);
        const createdProject = response.data;

        if (createdProject.source_type === "github") {
          try {
            const importResponse = await api.post(
              `/github/${createdProject.id}/import`,
              { repository_url: payload.repository_url }
            );

            setNotice(
              `Project created and GitHub repository imported successfully. Version ${importResponse.data.version_number} created.`
            );
          } catch (importError) {
            setNotice(
              `Project was created, but GitHub import failed: ${getErrorMessage(importError)}. Open this project and retry after checking the repository connection.`
            );
          }
        } else if (zipFile) {
          const formData = new FormData();
          formData.append("file", zipFile);

          try {
            const uploadResponse = await api.post(
              `/uploads/${createdProject.id}/zip`,
              formData
            );
            setNotice(
              `Project created and ZIP archive uploaded successfully. Version ${uploadResponse.data.version_number} created.`
            );
          } catch (uploadError) {
            setNotice(
              `Project created, but its ZIP upload failed: ${getErrorMessage(uploadError)}. You can retry from Version History.`
            );
          }
        } else {
          setNotice("Project created successfully.");
        }
      }

      setShowModal(false);
      setEditingProject(null);
      await loadProjects();
    } catch (err) {
      setModalError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  function handleDelete(project) {
    setProjectDeleteError("");
    setPendingProjectDelete(project);
  }

  async function confirmDeleteProject() {
    if (!pendingProjectDelete) return;
    const project = pendingProjectDelete;
    setDeletingId(project.id);
    setProjectDeleteError("");
    setNotice("");

    try {
      await api.delete(`/projects/${project.id}`);
      setProjects((previous) => previous.filter((item) => item.id !== project.id));
      setPendingProjectDelete(null);
      setNotice(`"${project.name}" was deleted successfully.`);
    } catch (err) {
      setProjectDeleteError(getErrorMessage(err));
    } finally {
      setDeletingId(null);
    }
  }

  const filteredProjects = projects.filter((project) => {
    const matchesSearch = [project.name, project.description || "", project.repository_url || ""]
      .join(" ").toLowerCase().includes(search.toLowerCase());
    const matchesFilter = filter === "all" || project.source_type === filter;
    return matchesSearch && matchesFilter;
  });

  const githubCount = projects.filter((project) => project.source_type === "github").length;
  const zipCount = projects.filter((project) => project.source_type === "zip").length;

  return (
    <>
      <style>{themeStyles}</style>
      <div className="projects-page mx-auto w-full max-w-7xl space-y-8 pb-10">
        <section className="hero relative overflow-hidden rounded-3xl p-7 sm:p-10">
          <div className="relative flex flex-col justify-between gap-7 sm:flex-row sm:items-center">
            <div className="max-w-2xl">
              <span className="accent-bg inline-flex rounded-full px-4 py-1.5 text-xs font-semibold">Your development workspace</span>
              <h1 className="mt-5 text-3xl font-bold tracking-tight sm:text-4xl">
                Your projects,<br /><span className="accent">all in one place.</span>
              </h1>
              <p className="muted mt-4 max-w-xl text-sm leading-7 sm:text-base">
                Connect your repositories, upload your code and manage every project through SynCode.
              </p>
            </div>
            <button type="button" onClick={openCreateModal}
              className="primary shrink-0 rounded-2xl px-6 py-4 text-sm font-bold shadow-sm transition hover:-translate-y-0.5">+ Create project</button>
          </div>
        </section>

        {notice && (
          <div className="flex items-start justify-between gap-4 rounded-2xl border border-teal-200 bg-teal-50 px-5 py-4 text-sm text-teal-800">
            <p>{notice}</p>
            <button type="button" onClick={() => setNotice("")} className="shrink-0 font-semibold">✕</button>
          </div>
        )}

        {pageError && (
          <div className="flex items-start justify-between gap-4 rounded-2xl border border-rose-300 bg-rose-50 px-5 py-4 text-sm text-rose-700">
            <p>{pageError}</p>
            <button type="button" onClick={() => { setLoading(true); loadProjects(); }}
              className="shrink-0 font-semibold underline">Retry</button>
          </div>
        )}

        <section className="grid gap-4 sm:grid-cols-3">
          {[
            { label: "Total projects", value: projects.length, detail: "Your workspaces", symbol: "▦", style: "accent-bg" },
            { label: "GitHub repositories", value: githubCount, detail: "Connected repositories", symbol: "⌘", style: "bg-slate-100 text-slate-700" },
            { label: "ZIP projects", value: zipCount, detail: "Uploaded workspaces", symbol: "⇧", style: "bg-cyan-50 text-cyan-800" },
          ].map((stat) => (
            <div key={stat.label} className="surface rounded-2xl p-5 shadow-sm">
              <div className="flex items-center justify-between">
                <p className="muted text-sm font-medium">{stat.label}</p>
                <span className={`flex h-10 w-10 items-center justify-center rounded-xl text-lg ${stat.style}`}>{stat.symbol}</span>
              </div>
              <p className="mt-4 text-3xl font-bold tracking-tight">{loading ? "—" : stat.value}</p>
              <p className="muted mt-1 text-xs">{stat.detail}</p>
            </div>
          ))}
        </section>

        <section>
          <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
            <div>
              <p className="accent text-xs font-bold uppercase tracking-[0.2em]">Workspace</p>
              <h2 className="mt-2 text-2xl font-bold">Your projects</h2>
              <p className="muted mt-2 text-sm">Manage your repositories and uploaded code.</p>
            </div>
            <button type="button" onClick={openCreateModal}
              className="surface rounded-xl px-5 py-3 text-sm font-semibold transition hover:border-teal-400 hover:bg-slate-50">+ Add project</button>
          </div>

          <div className="mt-6 flex flex-col gap-3 sm:flex-row">
            <div className="relative flex-1">
              <span className="muted pointer-events-none absolute left-4 top-1/2 -translate-y-1/2">⌕</span>
              <input value={search} onChange={(event) => setSearch(event.target.value)}
                placeholder="Search projects..." className="field w-full rounded-xl py-3 pl-10 pr-4 text-sm outline-none" />
            </div>
            <select value={filter} onChange={(event) => setFilter(event.target.value)}
              className="field rounded-xl px-4 py-3 text-sm outline-none">
              <option value="all">All projects</option>
              <option value="github">GitHub</option>
              <option value="zip">ZIP uploads</option>
            </select>
          </div>

          {loading ? (
            <div className="mt-8 grid gap-5 md:grid-cols-2 xl:grid-cols-3">
              {[1, 2, 3].map((item) => <div key={item} className="surface h-64 animate-pulse rounded-2xl" />)}
            </div>
          ) : filteredProjects.length === 0 ? (
            <div className="surface mt-8 rounded-3xl border-dashed px-6 py-16 text-center">
              <div className="accent-bg mx-auto flex h-16 w-16 items-center justify-center rounded-2xl text-2xl">{projects.length === 0 ? "＋" : "⌕"}</div>
              <h3 className="mt-5 text-lg font-bold">{projects.length === 0 ? "Your workspace is waiting" : "No matching projects"}</h3>
              <p className="muted mx-auto mt-2 max-w-md text-sm leading-6">
                {projects.length === 0 ? "Create your first project by connecting a GitHub repository or uploading a ZIP archive." : "Try another search term or change the project filter."}
              </p>
              {projects.length === 0 && <button type="button" onClick={openCreateModal} className="primary mt-6 rounded-xl px-6 py-3 text-sm font-semibold">Create your first project</button>}
            </div>
          ) : (
            <div className="mt-8 grid gap-5 md:grid-cols-2 xl:grid-cols-3">
              {filteredProjects.map((project) => (
                <article key={project.id} className="surface group flex flex-col rounded-2xl p-5 shadow-sm transition duration-300 hover:-translate-y-1 hover:border-teal-300 hover:shadow-lg">
                  <div className="flex items-start justify-between gap-3">
                    <div className={`flex h-12 w-12 items-center justify-center rounded-2xl text-lg font-bold ${project.source_type === "github" ? "bg-slate-100 text-slate-700" : "accent-bg"}`}>{project.source_type === "github" ? "GH" : "ZIP"}</div>
                    <span className={`rounded-full px-3 py-1 text-[11px] font-bold uppercase tracking-wide ${project.source_type === "github" ? "bg-slate-100 text-slate-700" : "accent-bg"}`}>{project.source_type}</span>
                  </div>
                  <div className="mt-5 flex-1">
                    <h3 className="break-words text-lg font-bold">{project.name}</h3>
                    <p className="muted mt-2 min-h-[48px] text-sm leading-6">{project.description || "No description has been added for this project."}</p>
                    {project.repository_url && <a href={project.repository_url} target="_blank" rel="noreferrer" className="accent mt-4 block truncate text-xs font-medium hover:underline">{project.repository_url}</a>}
                  </div>
                  <div className="divider mt-5 border-t pt-4">
                    <p className="muted text-xs">Created {formatDate(project.created_at)}</p>
                    <div className="mt-4 flex flex-wrap gap-2">
                      <button type="button" onClick={() => setSelectedProject(project)}
                        className="accent-bg flex-1 rounded-xl px-3 py-2.5 text-xs font-semibold transition hover:opacity-80">Version history</button>
                      <button type="button" onClick={() => openEditModal(project)}
                        className="surface rounded-xl px-3 py-2.5 text-xs font-semibold transition hover:border-teal-400 hover:bg-slate-50">Edit</button>
                      <button type="button" disabled={deletingId === project.id} onClick={() => handleDelete(project)}
                        className="rounded-xl border border-rose-300 px-3 py-2.5 text-xs font-semibold text-rose-600 transition hover:bg-rose-50 disabled:opacity-50">
                        {deletingId === project.id ? "..." : "Delete"}
                      </button>
                    </div>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>

        {showModal && (
          <ProjectModal project={editingProject} onClose={closeModal} onSubmit={handleSave}
            saving={saving} error={modalError} />
        )}

        {selectedProject && <VersionPanel project={selectedProject} onClose={() => setSelectedProject(null)} />}

        {pendingProjectDelete && (
          <DeleteConfirmationModal
            title="Delete this project?"
            message={`Are you sure you want to delete ${pendingProjectDelete.name}?`}
            details="This permanently deletes the project and its associated versions, documentation reviews, suggestions, review history, and performance records. SynCode will also attempt to remove the project's stored files and temporary extraction folders. Files shared with other projects will be preserved. If storage cleanup fails, some files may remain. This action cannot be undone."
            confirmLabel="Delete project"
            deleting={deletingId === pendingProjectDelete.id}
            error={projectDeleteError}
            onClose={() => {
              if (!deletingId) {
                setPendingProjectDelete(null);
                setProjectDeleteError("");
              }
            }}
            onConfirm={confirmDeleteProject}
          />
        )}
      </div>
    </>
  );
}
