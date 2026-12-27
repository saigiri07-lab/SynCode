
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Code2,
  LockKeyhole,
  ArrowLeft,
  ArrowUpRight,
  ShieldCheck,
  Eye,
  EyeOff,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

function Brand() {
  return (
    <Link to="/" className="flex items-center gap-3">
      <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#E5F0FF] text-[#2459B8]">
        <Code2 size={24} />
      </div>

      <div>
        <p className="text-xl font-extrabold tracking-tight text-[#172B4D]">
          SynCode
        </p>
        <p className="text-[9px] font-bold tracking-[0.2em] text-[#71829B]">
          REPOSITORY INTELLIGENCE
        </p>
      </div>
    </Link>
  );
}

function LoginVisual() {
  return (
    <section className="relative hidden min-h-screen overflow-hidden lg:flex lg:items-end">
      <img
        src="https://images.unsplash.com/photo-1521737711867-e3b97375f902?auto=format&fit=crop&w=1800&q=90"
        alt="Creative team collaborating in a workspace"
        className="absolute inset-0 h-full w-full object-cover"
      />

      <div className="absolute inset-0 bg-gradient-to-t from-[#102B40]/90 via-[#102B40]/25 to-transparent" />

      <div className="relative z-10 w-full p-10 xl:p-14">
        <div className="mb-8 inline-flex items-center gap-3 rounded-2xl border border-white/30 bg-white/90 px-4 py-3 shadow-lg backdrop-blur-md">
          <Code2 size={27} className="text-[#168F9B]" />
          <div>
            <p className="text-lg font-extrabold text-[#172B4D]">
              SynCode
            </p>
            <p className="text-[9px] font-bold tracking-[0.2em] text-[#71829B]">
              REPOSITORY INTELLIGENCE
            </p>
          </div>
        </div>

        <div className="max-w-xl">
          <p className="text-xs font-bold uppercase tracking-[0.24em] text-[#8CE9E1]">
            Welcome back
          </p>

          <h1 className="mt-4 text-4xl font-extrabold leading-tight text-white xl:text-5xl">
            Beyond code.
            <span className="block text-[#8CE9E1]">
              Into intelligence.
            </span>
          </h1>

          <p className="mt-5 max-w-lg text-sm leading-7 text-white/90">
            Connect code, documentation and performance insights
            in one intelligent development workspace.
          </p>

          <div className="mt-7 flex flex-wrap gap-3">
            {[
              "Code analysis",
              "Documentation sync",
              "Impact analysis",
            ].map((item) => (
              <span
                key={item}
                className="rounded-full border border-white/30 bg-white/15 px-4 py-2 text-xs font-semibold text-white backdrop-blur-md"
              >
                {item}
              </span>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSubmitting(true);

    try {
      await login(email, password);
      navigate("/dashboard");
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.message ||
          "Unable to log in."
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="min-h-screen bg-[#F3F7FC] lg:grid lg:grid-cols-[1.08fr_0.92fr]">
      <LoginVisual />

      <section className="relative flex min-h-screen items-center justify-center overflow-hidden bg-[#F3F7FC] px-5 py-8 sm:px-10">
        <div className="absolute -right-24 -top-24 h-80 w-80 rounded-full bg-[#DCEBFF]/70 blur-3xl" />
        <div className="absolute -bottom-24 -left-20 h-80 w-80 rounded-full bg-[#D9F5F2]/60 blur-3xl" />

        <div className="relative z-10 w-full max-w-md">
          <div className="mb-6 flex items-center justify-between lg:hidden">
            <Brand />
            <span className="text-[10px] font-bold tracking-wider text-[#2459B8]">
              DEVELOPER WORKSPACE
            </span>
          </div>

          <div className="rounded-[28px] border border-[#DFE8F2] bg-white p-7 shadow-[0_25px_75px_rgba(31,65,112,0.10)] sm:p-9">
            <div className="mb-7">
              <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-2xl bg-[#E5F0FF] text-[#2459B8]">
                <LockKeyhole size={24} />
              </div>

              <p className="text-xs font-extrabold uppercase tracking-[0.2em] text-[#168F9B]">
                Welcome back
              </p>

              <h2 className="mt-3 text-3xl font-extrabold tracking-tight text-[#172B4D]">
                Sign in to SynCode
              </h2>

              <p className="mt-3 text-sm leading-7 text-[#71829B]">
                Access your repositories and continue building with
                intelligent code insights.
              </p>
            </div>

            <form onSubmit={handleSubmit} className="space-y-5">
              <div>
                <label
                  htmlFor="email"
                  className="mb-2 block text-sm font-bold text-[#263B59]"
                >
                  Email address
                </label>

                <input
                  id="email"
                  type="email"
                  required
                  autoComplete="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="you@example.com"
                  className="w-full rounded-xl border border-[#DCE5EF] bg-[#F8FAFD] px-4 py-3.5 text-sm text-[#172B4D] outline-none transition placeholder:text-[#9AA9BC] focus:border-[#3285D5] focus:ring-4 focus:ring-[#3285D5]/10"
                />
              </div>

              <div>
                <label
                  htmlFor="password"
                  className="mb-2 block text-sm font-bold text-[#263B59]"
                >
                  Password
                </label>

                <div className="relative">
                  <input
                    id="password"
                    type={showPassword ? "text" : "password"}
                    required
                    autoComplete="current-password"
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                    placeholder="Enter your password"
                    className="w-full rounded-xl border border-[#DCE5EF] bg-[#F8FAFD] px-4 py-3.5 pr-12 text-sm text-[#172B4D] outline-none transition placeholder:text-[#9AA9BC] focus:border-[#3285D5] focus:ring-4 focus:ring-[#3285D5]/10"
                  />

                  <button
                    type="button"
                    onClick={() =>
                      setShowPassword((previous) => !previous)
                    }
                    aria-label={
                      showPassword ? "Hide password" : "Show password"
                    }
                    aria-pressed={showPassword}
                    className="absolute right-4 top-1/2 -translate-y-1/2 rounded-md text-[#71829B] transition hover:text-[#168F9B] focus:outline-none focus:ring-2 focus:ring-[#3285D5]"
                  >
                    {showPassword ? (
                      <EyeOff size={19} />
                    ) : (
                      <Eye size={19} />
                    )}
                  </button>
                </div>

                {/* Plain Forgot Password link */}
                <div className="mt-3 flex justify-end">
                  <Link
                    to="/forgot-password"
                    className="text-sm font-normal !text-[#563078] underline decoration-[#B9A3CC] underline-offset-4 transition hover:!text-[#40205F]"
                  >
                    Forgot password?
                    <ArrowUpRight size={13} className="ml-1 inline" />
                  </Link>
                </div>
              </div>

              {error && (
                <p
                  role="alert"
                  className="rounded-xl border border-[#F0C5C5] bg-[#FFF1F1] p-3 text-sm text-[#B13D3D]"
                >
                  {error}
                </p>
              )}

              <button
                type="submit"
                disabled={submitting}
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-[#2459B8] to-[#168F9B] px-4 py-3.5 text-sm font-bold text-white shadow-lg shadow-[#2459B8]/20 transition hover:-translate-y-0.5 hover:from-[#1D4D9F] hover:to-[#117D88] disabled:cursor-not-allowed disabled:opacity-50"
              >
                {submitting ? "Signing in..." : "Sign in to SynCode"}
                {!submitting && <ArrowUpRight size={17} />}
              </button>
            </form>

            <div className="my-6 flex items-center gap-3">
              <div className="h-px flex-1 bg-[#E5EBF2]" />
              <span className="text-[10px] font-bold uppercase tracking-widest text-[#8A9AAF]">
                New here?
              </span>
              <div className="h-px flex-1 bg-[#E5EBF2]" />
            </div>

            <Link
              to="/register"
              className="flex min-h-[52px] w-full items-center justify-center gap-2 rounded-xl border-2 border-[#C9DDF4] bg-[#EAF3FF] px-4 py-3.5 text-sm font-extrabold !text-[#2459B8] transition hover:border-[#8CBCEB] hover:bg-[#DDEEFF]"
            >
              Create an account
              <ArrowUpRight size={16} />
            </Link>

            <div className="mt-6 flex items-center justify-center gap-2 text-xs text-[#71829B]">
              <ShieldCheck size={15} className="text-[#168F9B]" />
              Your workspace is protected.
            </div>
          </div>

          <div className="mt-5 flex items-center justify-center">
            <Link
              to="/"
              className="flex items-center gap-2 text-xs font-semibold text-[#71829B] transition hover:text-[#2459B8]"
            >
              <ArrowLeft size={14} />
              Back to homepage
            </Link>
          </div>

          <p className="mt-4 text-center text-[10px] text-[#8A9AAF]">
            © {new Date().getFullYear()} SynCode. All rights reserved.
          </p>
        </div>
      </section>
    </main>
  );
}
