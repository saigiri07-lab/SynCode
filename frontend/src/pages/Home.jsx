
import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  ArrowUpRight,
  CheckCircle2,
  Code2,
  FileText,
  GitBranch,
  Layers3,
  Menu,
  Network,
  ShieldCheck,
  Sparkles,
  X,
  Gauge,
  Terminal,
} from "lucide-react";

const features = [
  {
    title: "Repository Intelligence",
    description:
      "Explore repository structure, understand project organisation and discover how your codebase fits together.",
    image:
      "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?w=900&q=85",
    icon: Layers3,
    accent: "plum",
    tag: "REPOSITORY",
  },
  {
    title: "Intelligent Code Review",
    description:
      "Examine code changes, validate suggestions against code evidence and make informed review decisions.",
    image:
      "https://images.unsplash.com/photo-1555066931-4365d14bab8c?w=900&q=85",
    icon: Code2,
    accent: "coral",
    tag: "CODE ANALYSIS",
  },
  {
    title: "Documentation Intelligence",
    description:
      "Trace code changes through dependencies to the documentation sections that need attention.",
    image:
      "https://images.unsplash.com/photo-1456324504439-367cee3b3c32?w=900&q=85",
    icon: FileText,
    accent: "lavender",
    tag: "DOCUMENTATION",
  },
  {
    title: "Performance Intelligence",
    description:
      "Compare performance across versions, examine benchmarks and identify potential regressions.",
    image:
      "https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=900&q=85",
    icon: Gauge,
    accent: "mustard",
    tag: "PERFORMANCE",
  },
  {
    title: "GitHub Integration",
    description:
      "Connect your repositories and bring your development workflow into one workspace.",
    image:
      "https://images.unsplash.com/photo-1518770660439-4636190af475?w=900&q=85",
    icon: GitBranch,
    accent: "peach",
    tag: "INTEGRATION",
  },
];

const workflow = [
  {
    title: "Connect your repository",
    description:
      "Bring your codebase into SynCode and organise your repository projects.",
    icon: GitBranch,
    accent: "plum",
  },
  {
    title: "Explore connected insights",
    description:
      "Understand code changes, dependencies, documentation and performance.",
    icon: Network,
    accent: "coral",
  },
  {
    title: "Make informed decisions",
    description:
      "Review evidence-backed insights and understand the impact of changes.",
    icon: Sparkles,
    accent: "mustard",
  },
];

const accents = {
  plum: {
    icon: "bg-[#EDE1F6] text-[#70469A]",
    tag: "bg-[#EDE1F6] text-[#563078]",
    line: "bg-[#70469A]",
  },
  lavender: {
    icon: "bg-[#F0EAF7] text-[#9675AD]",
    tag: "bg-[#F0EAF7] text-[#74568A]",
    line: "bg-[#9675AD]",
  },
  coral: {
    icon: "bg-[#FBE9ED] text-[#C96C83]",
    tag: "bg-[#FBE9ED] text-[#A84E67]",
    line: "bg-[#D96C8A]",
  },
  mustard: {
    icon: "bg-[#F8F0D9] text-[#A98227]",
    tag: "bg-[#F8F0D9] text-[#8E6D1D]",
    line: "bg-[#D6A84B]",
  },
  peach: {
    icon: "bg-[#F8E9E1] text-[#B97962]",
    tag: "bg-[#F8E9E1] text-[#995B48]",
    line: "bg-[#D89C83]",
  },
};

function Brand({ light = false }) {
  return (
    <Link to="/" className="flex items-center gap-3">
      <div
        className={`flex h-10 w-10 items-center justify-center rounded-xl ${
          light
            ? "bg-white/15 text-white"
            : "bg-[#EDE1F6] text-[#70469A]"
        }`}
      >
        <Code2 size={23} />
      </div>

      <div>
        <p
          className={`text-xl font-extrabold tracking-tight ${
            light ? "text-white" : "text-[#292432]"
          }`}
        >
          SynCode
        </p>

        <p
          className={`text-[9px] font-semibold tracking-[0.2em] ${
            light ? "text-white/60" : "text-[#92918F]"
          }`}
        >
          REPOSITORY INTELLIGENCE
        </p>
      </div>
    </Link>
  );
}

function Navbar() {
  const [menuOpen, setMenuOpen] = useState(false);

  function closeMenu() {
    setMenuOpen(false);
  }

  return (
    <nav className="sticky top-0 z-50 border-b border-[#EAE2F0] bg-white/95 backdrop-blur-xl">
      <div className="mx-auto flex h-[76px] max-w-7xl items-center justify-between px-5 md:px-8">
        <Brand />

        <div className="hidden items-center gap-9 md:flex">
          <a
            href="#features"
            className="text-sm font-medium text-[#64615D] transition hover:text-[#70469A]"
          >
            Features
          </a>

          <a
            href="#how-it-works"
            className="text-sm font-medium text-[#64615D] transition hover:text-[#70469A]"
          >
            How it works
          </a>

          <a
            href="#about"
            className="text-sm font-medium text-[#64615D] transition hover:text-[#70469A]"
          >
            About
          </a>
        </div>

        <div className="hidden items-center gap-3 md:flex">
          <Link
            to="/login"
            className="rounded-xl px-5 py-2.5 text-sm font-semibold text-[#42413F] transition hover:bg-[#F4EFF8]"
          >
            Login
          </Link>

          <Link
            to="/register"
            className="flex items-center gap-2 rounded-xl bg-[#70469A] px-5 py-3 text-sm font-semibold shadow-lg shadow-[#70469A]/20 transition hover:-translate-y-0.5 hover:bg-[#563078]"
            style={{
              color: "#FFFFFF",
              WebkitTextFillColor: "#FFFFFF",
            }}
          >
            <span
              style={{
                color: "#FFFFFF",
                WebkitTextFillColor: "#FFFFFF",
              }}
            >
              Get Started
            </span>

            <ArrowUpRight size={16} color="#FFFFFF" />
          </Link>
        </div>

        <button
          onClick={() => setMenuOpen(!menuOpen)}
          className="rounded-lg p-2 text-[#42413F] hover:bg-[#F4EFF8] md:hidden"
          aria-label="Toggle navigation"
        >
          {menuOpen ? <X size={23} /> : <Menu size={23} />}
        </button>
      </div>

      {menuOpen && (
        <div className="border-t border-[#EAE2F0] bg-white p-5 shadow-lg md:hidden">
          <div className="flex flex-col gap-4">
            <a
              href="#features"
              onClick={closeMenu}
              className="text-sm font-medium text-[#64615D]"
            >
              Features
            </a>

            <a
              href="#how-it-works"
              onClick={closeMenu}
              className="text-sm font-medium text-[#64615D]"
            >
              How it works
            </a>

            <a
              href="#about"
              onClick={closeMenu}
              className="text-sm font-medium text-[#64615D]"
            >
              About
            </a>

            <Link
              to="/login"
              onClick={closeMenu}
              className="text-sm font-semibold text-[#70469A]"
            >
              Login
            </Link>

            <Link
              to="/register"
              onClick={closeMenu}
              className="rounded-xl bg-[#70469A] px-5 py-3 text-center text-sm font-semibold"
              style={{
                color: "#FFFFFF",
                WebkitTextFillColor: "#FFFFFF",
              }}
            >
              Get Started
            </Link>
          </div>
        </div>
      )}
    </nav>
  );
}

function CodePreview() {
  return (
    <div className="relative mx-auto w-full max-w-[590px]">
      <div className="absolute -left-16 top-10 h-56 w-56 rounded-full bg-[#CBA9E5]/45 blur-3xl" />
      <div className="absolute -right-10 bottom-0 h-52 w-52 rounded-full bg-[#E7B7CE]/45 blur-3xl" />

      <div className="relative rounded-[26px] border border-white/30 bg-white/95 p-3 shadow-[0_28px_80px_rgba(42,24,57,0.22)]">
        <div className="overflow-hidden rounded-[18px] border border-[#E9E0EF]">
          <div className="flex items-center justify-between border-b border-[#E9E0EF] bg-[#F8F4FB] px-5 py-4">
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#EDE1F6] text-[#70469A]">
                <Code2 size={19} />
              </div>

              <div>
                <p className="text-sm font-bold text-[#292432]">
                  SynCode Analysis
                </p>
                <p className="text-[10px] text-[#92918F]">
                  Repository overview
                </p>
              </div>
            </div>

            <span className="rounded-full bg-[#F8F0D9] px-3 py-1.5 text-[10px] font-bold text-[#8E6D1D]">
              Analysis ready
            </span>
          </div>

          <div className="grid grid-cols-2 gap-3 bg-[#F5F0F8] p-4">
            <div className="rounded-xl border border-[#E8DCEC] bg-white p-4">
              <GitBranch size={19} className="mb-3 text-[#70469A]" />
              <p className="text-[11px] text-[#92918F]">Repository</p>
              <p className="mt-1 text-sm font-bold text-[#30302E]">
                Connected
              </p>

              <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-[#EDE1F6]">
                <div className="h-full w-[85%] rounded-full bg-[#70469A]" />
              </div>
            </div>

            <div className="rounded-xl border border-[#E9DDEB] bg-white p-4">
              <FileText size={19} className="mb-3 text-[#C96C83]" />
              <p className="text-[11px] text-[#92918F]">Documentation</p>
              <p className="mt-1 text-sm font-bold text-[#30302E]">
                Mapped
              </p>

              <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-[#FBE9ED]">
                <div className="h-full w-[72%] rounded-full bg-[#C96C83]" />
              </div>
            </div>
          </div>

          <div className="mx-4 mb-4 overflow-hidden rounded-xl border border-[#45403B] bg-[#292432]">
            <div className="flex items-center justify-between border-b border-white/10 px-4 py-3">
              <div className="flex items-center gap-2">
                <Terminal size={15} className="text-[#D6A84B]" />
                <span className="text-xs font-semibold text-white">
                  Code intelligence
                </span>
              </div>

              <Activity size={16} className="text-[#CBA9E5]" />
            </div>

            <div className="space-y-3 p-4 font-mono text-[11px] sm:text-xs">
              <p>
                <span className="text-[#D6A84B]">function</span>{" "}
                <span className="text-[#E8B3D0]">
                  analyseRepository
                </span>
                <span className="text-white/70">()</span>
              </p>

              <p className="pl-4 text-white/65">
                const insights = await
              </p>

              <p className="pl-4 text-[#CBA9E5]">
                reviewChanges();
              </p>

              <p>
                <span className="text-[#D6A84B]">return</span>{" "}
                <span className="text-white/75">insights;</span>
              </p>
            </div>
          </div>

          <div className="mx-4 mb-4 flex items-center gap-3 rounded-xl border border-[#E7D8EE] bg-[#F4EDF8] p-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-white text-[#70469A] shadow-sm">
              <ShieldCheck size={19} />
            </div>

            <div>
              <p className="text-xs font-bold text-[#40362E]">
                Evidence-backed insights
              </p>
              <p className="text-[10px] text-[#8D8177]">
                Understand changes with confidence
              </p>
            </div>

            <CheckCircle2 size={18} className="ml-auto text-[#70469A]" />
          </div>
        </div>
      </div>

      <div className="absolute -left-5 top-[38%] hidden items-center gap-2 rounded-xl border border-[#E7DCEC] bg-white px-4 py-3 shadow-xl sm:flex">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#EDE1F6] text-[#70469A]">
          <Network size={17} />
        </div>

        <div>
          <p className="text-[10px] font-bold text-[#30302E]">
            Dependency graph
          </p>
          <p className="text-[9px] text-[#92918F]">
            Connected components
          </p>
        </div>
      </div>

      <div className="absolute -right-3 bottom-[17%] hidden items-center gap-2 rounded-xl border border-[#EEE3D8] bg-white px-4 py-3 shadow-xl sm:flex">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#F8F0D9] text-[#A98227]">
          <Activity size={17} />
        </div>

        <div>
          <p className="text-[10px] font-bold text-[#30302E]">
            Performance insights
          </p>
          <p className="text-[9px] text-[#92918F]">
            Version comparison
          </p>
        </div>
      </div>
    </div>
  );
}

function FeatureCard({ feature }) {
  const Icon = feature.icon;
  const style = accents[feature.accent];

  return (
    <article className="group overflow-hidden rounded-2xl border border-[#EAE2F0] bg-white transition duration-300 hover:-translate-y-1 hover:shadow-[0_18px_45px_rgba(55,35,75,0.12)]">
      <div className="relative h-48 overflow-hidden bg-[#F1EFEB]">
        <img
          src={feature.image}
          alt=""
          loading="lazy"
          className="h-full w-full object-cover transition duration-700 group-hover:scale-105"
        />

        <div className="absolute inset-0 bg-gradient-to-t from-[#292432]/70 to-transparent" />

        <span className="absolute bottom-4 left-5 rounded-full border border-white/30 bg-black/20 px-3 py-1.5 text-[9px] font-bold tracking-[0.16em] text-white backdrop-blur">
          {feature.tag}
        </span>
      </div>

      <div className="p-6">
        <div className={`mb-5 flex h-12 w-12 items-center justify-center rounded-xl ${style.icon}`}>
          <Icon size={23} />
        </div>

        <h3 className="text-xl font-bold text-[#292432]">
          {feature.title}
        </h3>

        <p className="mt-3 text-sm leading-7 text-[#73716D]">
          {feature.description}
        </p>
      </div>
    </article>
  );
}

function WorkflowCard({ item }) {
  const Icon = item.icon;
  const style = accents[item.accent];

  return (
    <div className="rounded-2xl border border-[#EAE2F0] bg-white p-7 transition hover:-translate-y-1 hover:shadow-lg">
      <div className={`flex h-14 w-14 items-center justify-center rounded-2xl ${style.icon}`}>
        <Icon size={26} />
      </div>

      <h3 className="mt-6 text-lg font-bold text-[#30302E]">
        {item.title}
      </h3>

      <p className="mt-3 text-sm leading-7 text-[#73716D]">
        {item.description}
      </p>
    </div>
  );
}

export default function Home() {
  return (
    <div className="min-h-screen bg-white font-sans text-[#292432]">
      <Navbar />

      <main>
        {/* HERO SECTION */}
        <section className="relative overflow-hidden bg-[#563078] px-5 py-20 text-white md:px-8 md:py-28">
          <div className="absolute -left-40 top-10 h-96 w-96 rounded-full bg-[#A77BC8]/45 blur-3xl" />
          <div className="absolute -right-32 bottom-0 h-96 w-96 rounded-full bg-[#C96C83]/30 blur-3xl" />

          <div
            className="absolute inset-0 opacity-[0.08]"
            style={{
              backgroundImage:
                "linear-gradient(rgba(255,255,255,0.4) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,0.4) 1px,transparent 1px)",
              backgroundSize: "42px 42px",
            }}
          />

          <div className="relative mx-auto grid max-w-7xl items-center gap-16 lg:grid-cols-[0.95fr_1.05fr]">
            <div className="max-w-xl">
              <div className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-4 py-2 text-xs font-semibold text-[#F0D9F7] shadow-sm">
                <Sparkles size={15} />
                A smarter way to understand your code
              </div>

              <h1 className="mt-8 text-5xl font-extrabold leading-[1.08] tracking-tight sm:text-6xl xl:text-[68px]">
                Understand your code.

                <span className="mt-2 block text-[#E9BBD7]">
                  Evolve your repository.
                </span>
              </h1>

              <p className="mt-7 max-w-lg text-base leading-8 text-white/75 sm:text-lg">
                Meet SynCode — your repository intelligence workspace for
                understanding code changes, reviewing documentation and
                making better development decisions.
              </p>

              <div className="mt-9 flex flex-wrap items-center gap-4">
                {/* GET STARTED BUTTON */}
                <Link
                  to="/register"
                  className="inline-flex items-center gap-3 rounded-xl bg-white px-7 py-4 text-sm font-bold shadow-lg transition hover:-translate-y-0.5 hover:bg-[#F4EAF9]"
                  style={{
                    color: "#563078",
                    WebkitTextFillColor: "#563078",
                  }}
                >
                  <span
                    style={{
                      color: "#563078",
                      WebkitTextFillColor: "#563078",
                    }}
                  >
                    Get Started
                  </span>

                  <ArrowRight size={17} color="#563078" />
                </Link>

                <a
                  href="#features"
                  className="inline-flex items-center gap-2 rounded-xl border border-white/30 bg-white/10 px-6 py-4 text-sm font-semibold text-white transition hover:bg-white/20"
                >
                  Explore features
                </a>
              </div>

              <div className="mt-10 flex flex-wrap items-center gap-x-7 gap-y-3 text-xs font-medium text-white/75">
                <span className="flex items-center gap-2">
                  <CheckCircle2 size={15} className="text-[#E9BBD7]" />
                  Repository-focused
                </span>

                <span className="flex items-center gap-2">
                  <CheckCircle2 size={15} className="text-[#F1D58C]" />
                  Evidence-backed insights
                </span>
              </div>
            </div>

            <CodePreview />
          </div>
        </section>

        {/* ABOUT SECTION */}
        <section
          id="about"
          className="bg-[#F8F5FA] px-5 py-20 md:px-8"
        >
          <div className="mx-auto grid max-w-7xl gap-12 md:grid-cols-[0.8fr_1.2fr] md:items-center">
            <div>
              <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#9675AD]">
                A connected development workspace
              </p>

              <h2 className="mt-4 text-3xl font-extrabold leading-tight tracking-tight text-[#292432] md:text-4xl">
                Your repository is more than just files.
              </h2>
            </div>

            <p className="text-base leading-8 text-[#73716D]">
              Understanding a codebase means understanding how its components
              connect. SynCode brings repository structure, code changes,
              documentation impact and performance insights into one
              connected experience.
            </p>
          </div>
        </section>

        {/* FEATURES SECTION */}
        <section
          id="features"
          className="bg-[#EDE4F4] px-5 py-24 md:px-8"
        >
          <div className="mx-auto max-w-7xl">
            <div className="mb-14 max-w-2xl">
              <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#70469A]">
                Explore SynCode
              </p>

              <h2 className="mt-4 text-3xl font-extrabold tracking-tight text-[#292432] md:text-4xl">
                Everything connected to your codebase.
              </h2>

              <p className="mt-5 leading-7 text-[#706779]">
                Intelligent capabilities designed to help you understand,
                review and improve your repository.
              </p>
            </div>

            <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {features.map((feature) => (
                <FeatureCard
                  key={feature.title}
                  feature={feature}
                />
              ))}
            </div>
          </div>
        </section>

        {/* HOW IT WORKS */}
        <section
          id="how-it-works"
          className="bg-white px-5 py-24 md:px-8"
        >
          <div className="mx-auto max-w-7xl">
            <div className="mx-auto mb-14 max-w-2xl text-center">
              <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#C96C83]">
                A clear development workflow
              </p>

              <h2 className="mt-4 text-3xl font-extrabold tracking-tight text-[#292432] md:text-4xl">
                From repository to understanding.
              </h2>

              <p className="mt-5 leading-7 text-[#73716D]">
                Connect your project, explore meaningful insights and make
                informed decisions about your code.
              </p>
            </div>

            <div className="grid gap-6 md:grid-cols-3">
              {workflow.map((item) => (
                <WorkflowCard
                  key={item.title}
                  item={item}
                />
              ))}
            </div>
          </div>
        </section>

        {/* FINAL CALL TO ACTION */}
        <section className="px-5 pb-24 md:px-8">
          <div className="relative mx-auto max-w-7xl overflow-hidden rounded-[30px] bg-[#292432] px-8 py-16 text-white md:px-16 md:py-20">
            <div className="absolute -right-16 -top-24 h-72 w-72 rounded-full border-[42px] border-[#9675AD]/30" />

            <div className="absolute -bottom-36 right-1/3 h-72 w-72 rounded-full border-[40px] border-[#C96C83]/20" />

            <div className="relative max-w-2xl">
              <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-4 py-2 text-xs font-semibold text-[#E9BBD7]">
                <Sparkles size={15} />
                Built for evolving codebases
              </div>

              <h2 className="text-3xl font-extrabold leading-tight md:text-5xl">
                Your codebase has a story. Understand every change.
              </h2>

              <p className="mt-6 max-w-xl leading-8 text-white/70">
                Bring repository understanding, code review, documentation
                intelligence and performance insights into one connected
                development experience.
              </p>

              <Link
                to="/register"
                className="mt-9 inline-flex items-center gap-2 rounded-xl bg-[#DCC5EB] px-7 py-4 text-sm font-bold text-[#563078] shadow-lg transition hover:-translate-y-1 hover:bg-white"
              >
                Start with SynCode
                <ArrowRight size={17} />
              </Link>
            </div>
          </div>
        </section>
      </main>

      {/* FOOTER */}
      <footer className="border-t border-[#EAE2F0] bg-[#F8F5FA] px-5 py-12 md:px-8">
        <div className="mx-auto flex max-w-7xl flex-col justify-between gap-10 md:flex-row">
          <div className="max-w-sm">
            <Brand />

            <p className="mt-4 text-sm leading-7 text-[#73716D]">
              Repository intelligence for developers who want to understand
              their code and build better software.
            </p>
          </div>

          <div className="flex flex-wrap gap-14">
            <div>
              <h4 className="mb-4 text-sm font-bold text-[#30302E]">
                Explore
              </h4>

              <div className="flex flex-col gap-3 text-sm text-[#73716D]">
                <a
                  href="#features"
                  className="transition hover:text-[#70469A]"
                >
                  Features
                </a>

                <a
                  href="#how-it-works"
                  className="transition hover:text-[#70469A]"
                >
                  How it works
                </a>

                <a
                  href="#about"
                  className="transition hover:text-[#70469A]"
                >
                  About
                </a>
              </div>
            </div>

            <div>
              <h4 className="mb-4 text-sm font-bold text-[#30302E]">
                Account
              </h4>

              <div className="flex flex-col gap-3 text-sm text-[#73716D]">
                <Link
                  to="/login"
                  className="transition hover:text-[#70469A]"
                >
                  Login
                </Link>

                <Link
                  to="/register"
                  className="transition hover:text-[#70469A]"
                >
                  Create account
                </Link>
              </div>
            </div>
          </div>
        </div>

        <div className="mx-auto mt-12 max-w-7xl border-t border-[#E6DDEB] pt-6 text-center text-xs text-[#92918F]">
          © {new Date().getFullYear()} SynCode. All rights reserved.
        </div>
      </footer>
    </div>
  );
}
