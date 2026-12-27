
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  ArrowUpRight,
  Boxes,
  CheckCircle2,
  FileText,
  GitBranch,
  Layers3,
  ScanSearch,
  Sparkles,
} from "lucide-react";
import api from "../lib/api";

const workflow = [
  {
    number: "01",
    title: "Import your repository",
    description:
      "Upload a ZIP archive or connect your GitHub repository.",
    icon: GitBranch,
    tone: "sc-tone-teal",
    path: "/projects",
  },
  {
    number: "02",
    title: "Analyse your codebase",
    description:
      "Explore files, dependencies and repository changes.",
    icon: ScanSearch,
    tone: "sc-tone-sky",
    path: "/documentation",
  },
  {
    number: "03",
    title: "Review documentation",
    description:
      "Generate and review intelligent documentation suggestions.",
    icon: FileText,
    tone: "sc-tone-amber",
    path: "/documentation",
  },
  {
    number: "04",
    title: "Track performance",
    description:
      "Compare versions and identify performance regressions.",
    icon: Activity,
    tone: "sc-tone-rose",
    path: "/performance",
  },
];

const quickLinks = [
  {
    title: "Projects",
    description: "Explore your repositories",
    path: "/projects",
    icon: Boxes,
    tone: "sc-tone-teal",
  },
  {
    title: "Documentation",
    description: "Review documentation intelligence",
    path: "/documentation",
    icon: FileText,
    tone: "sc-tone-amber",
  },
  {
    title: "Performance",
    description: "Explore performance insights",
    path: "/performance",
    icon: Activity,
    tone: "sc-tone-rose",
  },
  {
    title: "GitHub",
    description: "Manage your GitHub integration",
    path: "/github",
    icon: GitBranch,
    tone: "sc-tone-sky",
  },
];

const initialStats = [
  {
    label: "Projects",
    value: "—",
    description: "Your repositories",
    icon: Boxes,
    tone: "sc-tone-teal",
  },
  {
    label: "Analyzed versions",
    value: "—",
    description: "Uploaded repository versions",
    icon: ScanSearch,
    tone: "sc-tone-sky",
  },
  {
    label: "Documentation reviews",
    value: "—",
    description: "Generated review records",
    icon: FileText,
    tone: "sc-tone-amber",
  },
  {
    label: "Performance",
    value: "—",
    description: "Versions with saved benchmarks",
    icon: Activity,
    tone: "sc-tone-rose",
  },
];

function SectionHeading({ eyebrow, title, description }) {
  return (
    <div>
      <p className="sc-accent mb-1.5 text-[11px] font-bold uppercase tracking-[0.17em]">
        {eyebrow}
      </p>

      <h3 className="sc-text text-lg font-bold tracking-tight">
        {title}
      </h3>

      {description && (
        <p className="sc-muted mt-1 text-sm leading-6">
          {description}
        </p>
      )}
    </div>
  );
}

function CodePreview() {
  return (
    <div className="pointer-events-none absolute bottom-8 right-9 hidden w-56 rotate-[-4deg] rounded-2xl border border-[var(--sc-border)] bg-white p-4 shadow-lg lg:block">
      <div className="mb-4 flex items-center justify-between">
        <div className="flex gap-1.5">
          <span className="h-2 w-2 rounded-full bg-rose-300" />
          <span className="h-2 w-2 rounded-full bg-amber-300" />
          <span className="h-2 w-2 rounded-full bg-teal-400" />
        </div>

        <Layers3 size={17} className="text-teal-600" />
      </div>

      <div className="space-y-2.5">
        <div className="h-2 w-3/4 rounded-full bg-teal-500/70" />
        <div className="h-2 w-full rounded-full bg-slate-200" />
        <div className="h-2 w-2/3 rounded-full bg-amber-400/70" />
        <div className="h-2 w-5/6 rounded-full bg-slate-200" />
        <div className="h-2 w-1/2 rounded-full bg-sky-400/70" />
      </div>

      <div className="sc-text mt-5 flex items-center gap-2 border-t border-[var(--sc-border)] pt-3 text-xs">
        <CheckCircle2 size={14} className="text-teal-600" />
        Repository insights
      </div>
    </div>
  );
}

export default function Dashboard() {
  const [stats, setStats] = useState(initialStats);

  useEffect(() => {
    let cancelled = false;

    async function loadDashboardStats() {
      try {
        const projectsResponse = await api.get("/projects/");
        const projects = Array.isArray(projectsResponse.data)
          ? projectsResponse.data
          : [];

        let totalVersions = 0;
        let totalReviews = 0;
        let totalBenchmarks = 0;

        const projectResults = await Promise.allSettled(
          projects.map(async (project) => {
            const [versionsResult, reviewsResult] =
              await Promise.allSettled([
                api.get(`/projects/${project.id}/versions`),
                api.get(
                  `/documentation/projects/${project.id}/reviews`
                ),
              ]);

            const versions =
              versionsResult.status === "fulfilled" &&
              Array.isArray(versionsResult.value.data)
                ? versionsResult.value.data
                : [];

            const reviews =
              reviewsResult.status === "fulfilled" &&
              Array.isArray(reviewsResult.value.data)
                ? reviewsResult.value.data
                : [];

            let benchmarks = 0;

            // Performance history is available only when versions exist.
            if (versions.length > 0) {
              try {
                const historyResponse = await api.get(
                  `/performance/projects/${project.id}/history`
                );

                const timeline =
                  historyResponse.data?.timeline || [];

                benchmarks = timeline.filter(
                  (item) =>
                    item.benchmark_available && item.performance
                ).length;
              } catch {
                // A project without saved performance history
                // should not prevent the other dashboard stats loading.
              }
            }

            return {
              versions: versions.length,
              reviews: reviews.length,
              benchmarks,
            };
          })
        );

        projectResults.forEach((result) => {
          if (result.status === "fulfilled") {
            totalVersions += result.value.versions;
            totalReviews += result.value.reviews;
            totalBenchmarks += result.value.benchmarks;
          }
        });

        if (cancelled) return;

        setStats([
          {
            label: "Projects",
            value: projects.length,
            description: "Your repositories",
            icon: Boxes,
            tone: "sc-tone-teal",
          },
          {
            label: "Analyzed versions",
            value: totalVersions,
            description: "Uploaded repository versions",
            icon: ScanSearch,
            tone: "sc-tone-sky",
          },
          {
            label: "Documentation reviews",
            value: totalReviews,
            description: "Generated review records",
            icon: FileText,
            tone: "sc-tone-amber",
          },
          {
            label: "Performance",
            value: totalBenchmarks,
            description: "Versions with saved benchmarks",
            icon: Activity,
            tone: "sc-tone-rose",
          },
        ]);
      } catch (error) {
        console.error("Unable to load dashboard statistics:", error);
      }
    }

    loadDashboardStats();

    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="space-y-9">
      {/* Welcome section */}
      <section className="sc-surface relative isolate overflow-hidden rounded-3xl border p-6 shadow-sm md:p-9">
        <div className="pointer-events-none absolute -right-16 -top-24 -z-10 h-72 w-72 rounded-full border-[35px] border-teal-500/5" />

        <div className="pointer-events-none absolute -bottom-24 right-40 -z-10 h-56 w-56 rounded-full bg-teal-400/10 blur-3xl" />

        <div className="relative max-w-2xl">
          <div className="sc-tone-teal mb-5 inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-bold">
            <Sparkles size={14} />
            YOUR REPOSITORY INTELLIGENCE HUB
          </div>

          <h2 className="sc-text text-3xl font-extrabold leading-tight tracking-tight md:text-4xl">
            Welcome to SynCode
            <span className="text-teal-600">.</span>
          </h2>

          <p className="sc-muted mt-3 max-w-xl text-sm leading-7 md:text-base">
            Understand your codebase, analyse repository changes,
            improve documentation and track performance — all from
            one workspace.
          </p>

          <div className="mt-7 flex flex-wrap gap-3">
            <Link
              to="/projects"
              style={{
                backgroundColor: "#0D9488",
                color: "#FFFFFF",
                WebkitTextFillColor: "#FFFFFF",
              }}
              className="inline-flex items-center gap-2 rounded-xl px-5 py-3 text-sm font-bold shadow-sm transition hover:-translate-y-0.5 hover:shadow-md"
            >
              <span
                style={{
                  color: "#FFFFFF",
                  WebkitTextFillColor: "#FFFFFF",
                }}
              >
                Explore Projects
              </span>

              <ArrowRight size={17} color="#FFFFFF" />
            </Link>

            <Link
              to="/github"
              className="sc-soft sc-text inline-flex items-center gap-2 rounded-xl border px-5 py-3 text-sm font-semibold transition hover:-translate-y-0.5 hover:shadow-sm"
            >
              <GitBranch size={16} className="sc-accent" />
              GitHub integration
            </Link>
          </div>
        </div>

        <CodePreview />
      </section>

      {/* Workspace overview */}
      <section className="space-y-4">
        <SectionHeading
          eyebrow="At a glance"
          title="Workspace overview"
          description="A snapshot of your repository intelligence activity."
        />

        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {stats.map(
            ({ label, value, description, icon: Icon, tone }) => (
              <div
                key={label}
                className="sc-surface group rounded-2xl border p-5 transition duration-200 hover:-translate-y-1 hover:shadow-lg"
              >
                <div className="flex items-center justify-between">
                  <p className="sc-muted text-sm font-semibold">
                    {label}
                  </p>

                  <div
                    className={`rounded-xl p-2.5 transition group-hover:scale-105 ${tone}`}
                  >
                    <Icon size={19} />
                  </div>
                </div>

                <p className="sc-text mt-5 text-3xl font-extrabold tracking-tight">
                  {value}
                </p>

                <p className="sc-subtle mt-1.5 text-xs">
                  {description}
                </p>
              </div>
            )
          )}
        </div>
      </section>

      {/* Getting started workflow */}
      <section className="space-y-4">
        <div className="sc-surface rounded-2xl border p-6 md:p-7">
          <div className="mb-6">
            <SectionHeading
              eyebrow="Getting started"
              title="Your analysis workflow"
              description="Four stages to turn repository data into actionable insights."
            />
          </div>

          <div className="grid gap-3 md:grid-cols-2">
            {workflow.map(
              (
                {
                  number,
                  title,
                  description,
                  icon: Icon,
                  tone,
                  path,
                },
                index
              ) => (
                <Link
                  key={number}
                  to={path}
                  className="sc-soft group flex items-start gap-4 rounded-2xl border p-4 transition duration-200 hover:-translate-y-0.5 hover:border-teal-400/50 hover:shadow-md focus:outline-none focus:ring-2 focus:ring-teal-500 focus:ring-offset-2"
                >
                  <div
                    className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${tone}`}
                  >
                    <Icon size={20} />
                  </div>

                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="sc-subtle font-mono text-[10px] font-bold tracking-wider">
                        STEP {number}
                      </span>

                      {index === 0 && (
                        <span className="sc-tone-teal rounded-full px-2 py-0.5 text-[9px] font-bold uppercase tracking-wide">
                          Start here
                        </span>
                      )}
                    </div>

                    <h4 className="sc-text mt-1 text-sm font-bold">
                      {title}
                    </h4>

                    <p className="sc-muted mt-1 text-xs leading-5">
                      {description}
                    </p>
                  </div>

                  <ArrowUpRight
                    size={17}
                    className="sc-subtle mt-1 shrink-0 transition group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-teal-500"
                  />
                </Link>
              )
            )}
          </div>
        </div>
      </section>

      {/* Quick access */}
      <section className="space-y-4">
        <SectionHeading
          eyebrow="Navigate"
          title="Quick access"
          description="Jump directly into a SynCode workspace."
        />

        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {quickLinks.map(
            ({ title, description, path, icon: Icon, tone }) => (
              <Link
                key={path}
                to={path}
                className="sc-surface group flex items-center gap-3 rounded-2xl border p-4 transition duration-200 hover:-translate-y-1 hover:shadow-lg"
              >
                <div
                  className={`rounded-xl p-3 transition group-hover:scale-105 ${tone}`}
                >
                  <Icon size={20} />
                </div>

                <div className="min-w-0 flex-1">
                  <h4 className="sc-text text-sm font-bold">
                    {title}
                  </h4>

                  <p className="sc-muted mt-1 text-xs">
                    {description}
                  </p>
                </div>

                <ArrowRight
                  size={16}
                  className="sc-subtle shrink-0 transition group-hover:translate-x-1 group-hover:text-teal-500"
                />
              </Link>
            )
          )}
        </div>
      </section>
    </div>
  );
}
