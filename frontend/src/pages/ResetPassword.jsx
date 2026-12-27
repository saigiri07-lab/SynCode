
import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import {
  Code2,
  ArrowLeft,
  ArrowUpRight,
  ShieldCheck,
  KeyRound,
  LockKeyhole,
  Fingerprint,
  CheckCircle2,
  Terminal,
} from "lucide-react";
import api from "../lib/api";

export default function ResetPassword() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const token = searchParams.get("token");

  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();

    setMessage("");
    setError("");

    if (!token) {
      setError("This password-reset link is missing its token.");
      return;
    }

    if (password !== confirmPassword) {
      setError("The passwords do not match.");
      return;
    }

    if (password.length < 8) {
      setError("Your password must contain at least 8 characters.");
      return;
    }

    setLoading(true);

    try {
      const response = await api.post("/auth/reset-password", {
        token,
        new_password: password,
      });

      setMessage(response.data.message);

      setPassword("");
      setConfirmPassword("");

      setTimeout(() => {
        navigate("/login", { replace: true });
      }, 1800);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to reset your password. Please request a new link."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#080E1B] p-3 sm:p-5 lg:p-7">
      <div className="mx-auto grid min-h-[calc(100vh-24px)] max-w-[1440px] overflow-hidden rounded-[28px] border border-[#E8E5DE] bg-[#121D30] shadow-[0_24px_80px_rgba(41,43,45,0.08)] lg:min-h-[calc(100vh-56px)] lg:grid-cols-2">

        {/* LEFT: RESET FORM */}
        <section className="flex flex-col justify-between px-6 py-8 sm:px-12 sm:py-10 lg:px-16 lg:py-12">
          <div>
            <Link to="/" className="inline-flex items-center gap-2">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#F3F7FC] text-white">
                <Code2 size={19} />
              </div>
              <span className="text-xl font-extrabold tracking-tight text-[#F3F7FC]">
                Syn<span className="text-[#20BDE3]">Code</span>
              </span>
            </Link>

            <div className="mx-auto mt-12 w-full max-w-md sm:mt-16 lg:mt-20">
              <div className="mb-7 flex h-14 w-14 items-center justify-center rounded-2xl bg-[#123C55] text-[#20BDE3]">
                <KeyRound size={25} />
              </div>

              <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#20BDE3]">
                Account recovery
              </p>

              <h1 className="mt-3 text-3xl font-bold tracking-tight text-[#F3F7FC] sm:text-4xl">
                Create a new password
              </h1>

              <p className="mt-4 text-sm leading-7 text-[#9AAAC0]">
                Almost there. Choose a strong new password to secure your
                SynCode account and get back to your workspace.
              </p>

              {!token && (
                <div
                  role="alert"
                  className="mt-6 rounded-xl border border-[#E8BDB5] bg-[#3B2630] p-4 text-sm leading-6 text-[#FFB4A6]"
                >
                  This reset link is invalid or incomplete. Please request a
                  new one.
                </div>
              )}

              <form onSubmit={handleSubmit} className="mt-9 space-y-5">
                <div>
                  <label
                    htmlFor="password"
                    className="mb-2 block text-sm font-semibold text-[#E5EDF7]"
                  >
                    New password
                  </label>

                  <div className="relative">
                    <LockKeyhole
                      size={17}
                      className="absolute left-4 top-1/2 -translate-y-1/2 text-[#99958E]"
                    />
                    <input
                      id="password"
                      type="password"
                      value={password}
                      onChange={(event) => setPassword(event.target.value)}
                      placeholder="Enter new password"
                      minLength={8}
                      maxLength={128}
                      required
                      autoComplete="new-password"
                      disabled={!token || loading || Boolean(message)}
                      className="w-full rounded-xl border border-[#34465E] bg-[#0B1425] py-3.5 pl-11 pr-4 text-sm text-[#F3F7FC] outline-none transition placeholder:text-[#AAA69F] focus:border-[#20BDE3] focus:ring-4 focus:ring-[#20BDE3]/10 disabled:opacity-60"
                    />
                  </div>
                </div>

                <div>
                  <label
                    htmlFor="confirmPassword"
                    className="mb-2 block text-sm font-semibold text-[#E5EDF7]"
                  >
                    Confirm new password
                  </label>

                  <div className="relative">
                    <ShieldCheck
                      size={17}
                      className="absolute left-4 top-1/2 -translate-y-1/2 text-[#99958E]"
                    />
                    <input
                      id="confirmPassword"
                      type="password"
                      value={confirmPassword}
                      onChange={(event) =>
                        setConfirmPassword(event.target.value)
                      }
                      placeholder="Re-enter new password"
                      minLength={8}
                      maxLength={128}
                      required
                      autoComplete="new-password"
                      disabled={!token || loading || Boolean(message)}
                      className="w-full rounded-xl border border-[#34465E] bg-[#0B1425] py-3.5 pl-11 pr-4 text-sm text-[#F3F7FC] outline-none transition placeholder:text-[#AAA69F] focus:border-[#20BDE3] focus:ring-4 focus:ring-[#20BDE3]/10 disabled:opacity-60"
                    />
                  </div>
                </div>

                <div className="flex items-center gap-2 rounded-xl bg-[#172A40] px-4 py-3">
                  <Fingerprint size={17} className="shrink-0 text-[#168DBE]" />
                  <p className="text-xs leading-5 text-[#9AAAC0]">
                    Use at least 8 characters for your new password.
                  </p>
                </div>

                {message && (
                  <div
                    role="status"
                    className="rounded-xl border border-[#286052] bg-[#10352F] p-4 text-sm leading-6 text-[#286B56]"
                  >
                    <div className="flex items-start gap-2">
                      <CheckCircle2 size={18} className="mt-0.5 shrink-0" />
                      <span>{message} Redirecting you to login...</span>
                    </div>
                  </div>
                )}

                {error && (
                  <div
                    role="alert"
                    className="rounded-xl border border-[#E8BDB5] bg-[#3B2630] p-4 text-sm leading-6 text-[#FFB4A6]"
                  >
                    {error}
                  </div>
                )}

                <button
                  type="submit"
                  disabled={!token || loading || Boolean(message)}
                  className="group flex w-full items-center justify-center gap-2 rounded-xl bg-[#20BDE3] px-4 py-3.5 text-sm font-bold text-white shadow-[0_8px_20px_rgba(164,95,83,0.18)] transition hover:bg-[#8F5147] disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {loading ? "Updating password..." : "Reset password"}
                  {!loading && <ArrowUpRight size={17} />}
                </button>
              </form>

              <div className="mt-8 border-t border-[#253750] pt-6 text-center">
                <Link
                  to="/login"
                  className="inline-flex items-center gap-2 text-sm font-semibold text-[#9AAAC0] transition hover:text-[#20BDE3]"
                >
                  <ArrowLeft size={15} />
                  Back to login
                </Link>
              </div>
            </div>
          </div>

          <p className="mt-12 text-xs text-[#71839B]">
            © 2026 SynCode. Secure development, simplified.
          </p>
        </section>

        {/* RIGHT: SECURITY VISUAL */}
        <section className="relative hidden overflow-hidden bg-[#F3F7FC] p-10 text-white lg:flex lg:flex-col lg:justify-between xl:p-14">
          <div className="absolute -right-32 -top-32 h-[480px] w-[480px] rounded-full border border-white/[0.07]" />
          <div className="absolute -right-16 -top-16 h-[350px] w-[350px] rounded-full border border-white/[0.07]" />
          <div className="absolute -bottom-48 -left-32 h-[480px] w-[480px] rounded-full bg-[#168DBE]/10 blur-3xl" />

          <div className="relative z-10 flex items-center justify-between">
            <div className="flex items-center gap-2 text-sm font-semibold text-white/80">
              <ShieldCheck size={17} className="text-[#43C7A3]" />
              <span>SynCode Security</span>
            </div>
            <span className="rounded-full border border-white/15 px-3 py-1.5 text-[10px] font-bold uppercase tracking-[0.18em] text-white/50">
              Credential reset
            </span>
          </div>

          <div className="relative z-10 mx-auto w-full max-w-lg py-10">
            <div className="mb-7 flex items-center gap-2">
              <div className="h-2 w-2 rounded-full bg-[#43C7A3]" />
              <span className="text-xs font-semibold uppercase tracking-[0.2em] text-[#A9B9AE]">
                Security checkpoint
              </span>
            </div>

            <div className="rounded-2xl border border-white/10 bg-[#343738] p-6 shadow-2xl sm:p-8">
              <div className="flex items-center justify-between border-b border-white/10 pb-5">
                <div className="flex items-center gap-3">
                  <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#168DBE]/20 text-[#91B8A9]">
                    <Fingerprint size={23} />
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-white">
                      Identity verification
                    </p>
                    <p className="mt-1 text-xs text-white/40">
                      Password recovery protocol
                    </p>
                  </div>
                </div>
                <span className="rounded-lg bg-[#168DBE]/15 px-2.5 py-1 text-[10px] font-bold text-[#91B8A9]">
                  ACTIVE
                </span>
              </div>

              <div className="py-7">
                <div className="mx-auto flex h-28 w-28 items-center justify-center rounded-full border border-[#43C7A3]/30 bg-[#168DBE]/10">
                  <div className="flex h-20 w-20 items-center justify-center rounded-full border border-[#43C7A3]/40 bg-[#168DBE]/15">
                    <KeyRound size={34} className="text-[#A8C5B8]" />
                  </div>
                </div>

                <div className="mt-7 text-center">
                  <p className="text-lg font-semibold text-white">
                    New credentials
                  </p>
                  <p className="mt-2 text-xs leading-6 text-white/45">
                    Replace your old password with a new one to restore secure
                    access to your development workspace.
                  </p>
                </div>
              </div>

              <div className="space-y-3 border-t border-white/10 pt-5">
                <div className="flex items-center justify-between text-xs">
                  <span className="text-white/45">Password requirements</span>
                  <span className="font-semibold text-[#A8C5B8]">
                    Minimum 8 characters
                  </span>
                </div>
                <div className="h-1.5 overflow-hidden rounded-full bg-[#121D30]/10">
                  <div className="h-full w-2/3 rounded-full bg-[#43C7A3]" />
                </div>
                <div className="flex items-center gap-2 pt-1 text-xs text-white/50">
                  <ShieldCheck size={14} className="text-[#43C7A3]" />
                  Your reset request is handled securely.
                </div>
              </div>
            </div>

            <div className="mt-5 grid grid-cols-2 gap-3">
              <div className="rounded-xl border border-white/10 bg-[#121D30]/[0.04] p-4">
                <LockKeyhole size={17} className="text-[#D9B66F]" />
                <p className="mt-3 text-xs font-semibold text-white/80">
                  Protected access
                </p>
                <p className="mt-1 text-[10px] text-white/40">
                  Account credentials
                </p>
              </div>
              <div className="rounded-xl border border-white/10 bg-[#121D30]/[0.04] p-4">
                <Terminal size={17} className="text-[#91B8A9]" />
                <p className="mt-3 text-xs font-semibold text-white/80">
                  Back to building
                </p>
                <p className="mt-1 text-[10px] text-white/40">
                  Your workspace awaits
                </p>
              </div>
            </div>
          </div>

          <div className="relative z-10 flex items-end justify-between border-t border-white/10 pt-6">
            <div>
              <p className="text-sm font-semibold text-white/80">
                Your code. Your workspace. Your control.
              </p>
              <p className="mt-1 text-xs text-white/35">
                Security is part of the development experience.
              </p>
            </div>
            <Code2 size={24} className="text-[#D9B66F]" />
          </div>
        </section>
      </div>
    </div>
  );
}
