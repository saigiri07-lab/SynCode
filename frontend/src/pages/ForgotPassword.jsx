
import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Code2,
  ArrowLeft,
  ArrowUpRight,
  ShieldCheck,
  KeyRound,
  LockKeyhole,
  Mail,
  CheckCircle2,
  Fingerprint,
} from "lucide-react";

import api from "../lib/api";

export default function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();

    setLoading(true);
    setMessage("");
    setError("");

    try {
      const response = await api.post("/auth/forgot-password", {
        email,
      });

      setMessage(response.data.message);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to process your request. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen bg-[#080E1B] lg:grid lg:grid-cols-2">

      {/* LEFT: RECOVERY FORM */}
      <section className="relative flex min-h-screen flex-col justify-between px-6 py-7 sm:px-12 lg:px-16 xl:px-24">

        {/* BRAND */}
        <Link to="/" className="inline-flex w-fit items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#121D30] text-[#43D5F2]">
            <Code2 size={24} />
          </div>

          <div>
            <span className="text-xl font-extrabold tracking-tight text-white">
              SynCode
            </span>
            <p className="text-[10px] font-semibold tracking-[0.18em] text-[#B5C5D9]">
              REPOSITORY INTELLIGENCE
            </p>
          </div>
        </Link>

        <div className="mx-auto w-full max-w-md py-14">

          {/* BACK TO LOGIN */}
          <Link
            to="/login"
            style={{
              color: "#5CE1FA",
              WebkitTextFillColor: "#5CE1FA",
              opacity: 1,
              textShadow: "0 0 10px rgba(92, 225, 250, 0.25)",
            }}
            className="mb-10 inline-flex items-center gap-2 text-sm font-extrabold"
          >
            <ArrowLeft size={18} />
            Back to login
          </Link>

          {/* HEADING */}
          <div className="mb-8">

            <div className="mb-7 flex h-14 w-14 items-center justify-center rounded-2xl border border-[#F0B8A8]/30 bg-[#F0B8A8]/10 text-[#FFC4B3]">
              <KeyRound size={26} />
            </div>

            <p className="mb-3 text-xs font-extrabold uppercase tracking-[0.2em] text-[#54D9F1]">
              Account recovery
            </p>

            <h1 className="text-4xl font-extrabold leading-tight tracking-tight text-white sm:text-5xl">
              Forgot your password?
            </h1>

            <p className="mt-5 text-base leading-7 text-[#C4D0DF]">
              It happens. Enter the email address associated with your
              SynCode account and we'll help you get back into your workspace.
            </p>
          </div>

          {/* RECOVERY FORM */}
          <form onSubmit={handleSubmit} className="space-y-5">

            <div>
              <label
                htmlFor="email"
                className="mb-2 block text-sm font-bold text-white"
              >
                Email address
              </label>

              <div className="relative">
                <Mail
                  size={18}
                  className="absolute left-4 top-1/2 -translate-y-1/2 text-[#AFC2D8]"
                />

                <input
                  id="email"
                  type="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="you@example.com"
                  required
                  autoComplete="email"
                  className="w-full rounded-xl border border-[#71839C] bg-[#121D30] py-4 pl-11 pr-4 text-base font-medium text-white outline-none transition placeholder:text-[#AAB9CB] focus:border-[#54D9F1] focus:ring-4 focus:ring-[#54D9F1]/15"
                />
              </div>
            </div>

            {/* SUCCESS MESSAGE */}
            {message && (
              <div
                role="status"
                className="flex gap-3 rounded-xl border border-[#43C7A3]/40 bg-[#12352F] p-4 text-sm leading-6 text-[#C4F8E5]"
              >
                <CheckCircle2
                  size={19}
                  className="mt-0.5 shrink-0 text-[#65E2B9]"
                />
                <p>{message}</p>
              </div>
            )}

            {/* ERROR MESSAGE */}
            {error && (
              <div
                role="alert"
                className="rounded-xl border border-[#FF8C8C]/40 bg-[#451F2A] p-4 text-sm leading-6 text-[#FFD0D0]"
              >
                {error}
              </div>
            )}

            {/* SUBMIT BUTTON */}
            <button
              type="submit"
              disabled={loading}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#20BDE3] px-4 py-4 text-sm font-extrabold text-[#071522] shadow-lg shadow-[#20BDE3]/20 transition hover:-translate-y-0.5 hover:bg-[#62DDF5] disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Mail size={17} />
              {loading ? "Sending request..." : "Send reset link"}
            </button>
          </form>

          {/* SECURITY NOTE */}
          <div className="mt-8 rounded-xl border border-[#71839C]/50 bg-[#121D30] p-4">
            <div className="flex items-start gap-3">
              <ShieldCheck
                size={19}
                className="mt-0.5 shrink-0 text-[#58DDF5]"
              />
              <p className="text-sm leading-6 text-[#D0DCEB]">
                For your security, we'll show the same confirmation message
                whether or not an active account exists for the email address.
              </p>
            </div>
          </div>
        </div>

        {/* FOOTER */}
        <p className="text-center text-xs text-[#AAB9CB]">
          © {new Date().getFullYear()} SynCode. All rights reserved.
        </p>
      </section>

      {/* RIGHT: SECURITY VISUAL */}
      <section className="relative hidden min-h-screen overflow-hidden bg-[#202B35] lg:block">

        <img
          src="https://images.unsplash.com/photo-1510511459019-5dda7724fd87?w=1800&q=90"
          alt="Secure digital workspace with computer equipment"
          className="absolute inset-0 h-full w-full object-cover opacity-30"
        />

        <div className="absolute inset-0 bg-gradient-to-br from-[#172F3A]/95 via-[#24333D]/90 to-[#352C40]/95" />

        <div className="absolute -right-24 -top-24 h-96 w-96 rounded-full border border-white/20" />
        <div className="absolute -right-12 -top-12 h-72 w-72 rounded-full border border-white/20" />
        <div className="absolute -bottom-40 -left-28 h-96 w-96 rounded-full border border-[#D9B66F]/20" />

        <div className="relative z-10 flex min-h-screen flex-col justify-between p-12 xl:p-16">

          {/* TOP LABEL */}
          <div className="flex items-center justify-between">
            <span className="rounded-full border border-white/30 bg-[#121D30]/40 px-4 py-2 text-xs font-bold tracking-wider text-white">
              SECURITY & ACCESS
            </span>

            <ShieldCheck size={25} className="text-[#F4CE76]" />
          </div>

          <div className="mx-auto w-full max-w-xl">

            <p className="mb-4 text-xs font-extrabold uppercase tracking-[0.2em] text-[#A8E9DC]">
              Your workspace matters
            </p>

            <h2 className="text-3xl font-extrabold leading-tight text-white xl:text-4xl">
              Your projects.
              <span className="mt-2 block text-[#FFD778]">
                Your access. Protected.
              </span>
            </h2>

            <p className="mt-5 max-w-lg text-base leading-7 text-[#E0EAF2]">
              SynCode brings your repository intelligence into one
              workspace. Account recovery helps you regain access securely.
            </p>

            {/* SECURITY CARD */}
            <div className="mt-10 overflow-hidden rounded-2xl border border-white/20 bg-[#142832]/95 p-7 shadow-2xl backdrop-blur-xl">

              <div className="mb-8 flex items-center justify-between">
                <div>
                  <p className="text-base font-bold text-white">
                    Account security
                  </p>
                  <p className="mt-1 text-sm text-[#C5D4E1]">
                    Recovery process overview
                  </p>
                </div>

                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#F4CE76]/15 text-[#FFD778]">
                  <Fingerprint size={24} />
                </div>
              </div>

              <div className="space-y-5">

                {/* STEP 1 */}
                <div className="flex items-center gap-4">
                  <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#43C7A3]/20 text-[#8CF0D0]">
                    <Mail size={20} />
                  </div>

                  <div>
                    <p className="text-sm font-bold text-white">
                      Verify your email
                    </p>
                    <p className="mt-1 text-sm text-[#C5D4E1]">
                      Request a recovery link
                    </p>
                  </div>

                  <CheckCircle2
                    size={18}
                    className="ml-auto text-[#8CF0D0]"
                  />
                </div>

                <div className="ml-5 h-7 border-l border-dashed border-[#A8E9DC]/50" />

                {/* STEP 2 */}
                <div className="flex items-center gap-4">
                  <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#F4CE76]/20 text-[#FFD778]">
                    <LockKeyhole size={20} />
                  </div>

                  <div>
                    <p className="text-sm font-bold text-white">
                      Open recovery link
                    </p>
                    <p className="mt-1 text-sm text-[#C5D4E1]">
                      Use your time-limited link
                    </p>
                  </div>
                </div>

                <div className="ml-5 h-7 border-l border-dashed border-[#A8E9DC]/50" />

                {/* STEP 3 */}
                <div className="flex items-center gap-4">
                  <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#43C7A3]/20 text-[#8CF0D0]">
                    <KeyRound size={20} />
                  </div>

                  <div>
                    <p className="text-sm font-bold text-white">
                      Set a new password
                    </p>
                    <p className="mt-1 text-sm text-[#C5D4E1]">
                      Return to your workspace
                    </p>
                  </div>
                </div>
              </div>

              {/* SECURITY MESSAGE */}
              <div className="mt-8 rounded-xl border border-[#43C7A3]/30 bg-[#43C7A3]/15 p-4">
                <div className="flex items-center gap-2 text-[#A8F1D9]">
                  <ShieldCheck size={17} />
                  <span className="text-sm font-bold">
                    Secure recovery
                  </span>
                </div>

                <p className="mt-2 text-sm leading-6 text-[#E0EAF2]">
                  Recovery links expire automatically to help protect your account.
                </p>
              </div>
            </div>
          </div>

          {/* BOTTOM FOOTER */}
          <div className="flex items-center justify-between border-t border-white/20 pt-6">
            <p className="text-sm text-[#D0DCE8]">
              Secure access to your development workspace.
            </p>

            <Link
              to="/"
              className="flex items-center gap-2 text-sm font-bold text-[#FFD778] transition hover:text-white"
            >
              Explore SynCode <ArrowUpRight size={15} />
            </Link>
          </div>
        </div>
      </section>
    </main>
  );
}
