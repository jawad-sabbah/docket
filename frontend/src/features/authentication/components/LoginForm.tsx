
"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";

import DocketLogo from "./DocketLogo";

function EyeIcon({ visible }: { visible: boolean }) {
  return visible ? (
    <svg
      width="22"
      height="22"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12Z" />
      <circle cx="12" cy="12" r="3" />
    </svg>
  ) : (
    <svg
      width="22"
      height="22"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="m3 3 18 18" />
      <path d="M10.6 10.6a2 2 0 0 0 2.8 2.8" />
      <path d="M9.9 5.2A10.8 10.8 0 0 1 12 5c6.4 0 10 7 10 7a16 16 0 0 1-4 4.8" />
      <path d="M6.2 6.2C3.5 8.1 2 12 2 12s3.6 7 10 7c1.1 0 2.1-.2 3-.5" />
    </svg>
  );
}

function ArrowRightIcon() {
  return (
    <svg
      width="17"
      height="17"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M5 12h14" />
      <path d="m13 5 7 7-7 7" />
    </svg>
  );
}

export default function LoginForm() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    // Login API integration comes in the next phase.
  }

  return (
    <section className="flex min-h-screen w-full items-center justify-center bg-[#fcf7f0] px-6 py-10 sm:px-10 lg:px-16 xl:px-20">

      <div className="mx-auto w-full max-w-none lg:max-w-125">

        {/* Docket logo */}
        <div className="mb-7">
          <DocketLogo variant="dark" size="lg" />
        </div>

        {/* Heading */}
        <header className="mb-7">
          <h1 className="font-serif text-[30px] font-bold leading-tight tracking-[-0.035em] text-[#263e31] sm:text-[34px]">
            Welcome{" "}
            <span className="text-[#c49a55]">back</span>
          </h1>

          <p className="mt-2 font-sans text-[16px] text-[#827d73]">
            Sign in to your{" "}
            <span className="font-semibold text-[#304633]">
              Docket
            </span>{" "}
            account.
          </p>

          <div className="mt-4 h-[2px] w-12 rounded-full bg-[#c49a55]" />
        </header>

        {/* Login form */}
        <form
          onSubmit={handleSubmit}
          className="flex flex-col gap-[19px]"
        >

          {/* Email */}
          <div className="min-w-0 space-y-2">
            <label
              htmlFor="login-email"
              className="block font-sans text-[14px] font-semibold text-[#263e31]"
            >
              Email
            </label>

            <input
              id="login-email"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="Enter your email"
              autoComplete="username"
              maxLength={255}
              required
              className="h-[48px] w-full rounded-[12px] border border-[#e1ddd6] bg-white px-4 font-sans text-[16px] text-[#292929] outline-none transition-all placeholder:text-[#99938c] focus:border-[#304633] focus:ring-2 focus:ring-[#304633]/10"
            />
          </div>

          {/* Password */}
          <div className="min-w-0 space-y-2">
            <label
              htmlFor="login-password"
              className="block font-sans text-[14px] font-semibold text-[#263e31]"
            >
              Password
            </label>

            <div className="relative">
              <input
                id="login-password"
                type={showPassword ? "text" : "password"}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="Enter your password"
                autoComplete="current-password"
                required
                className="h-[48px] w-full rounded-[12px] border border-[#e1ddd6] bg-white px-4 pr-12 font-sans text-[16px] text-[#292929] outline-none transition-all placeholder:text-[#99938c] focus:border-[#304633] focus:ring-2 focus:ring-[#304633]/10"
              />

              <button
                type="button"
                onClick={() => setShowPassword((previous) => !previous)}
                aria-label={showPassword ? "Hide password" : "Show password"}
                aria-pressed={showPassword}
                className="absolute right-4 top-1/2 -translate-y-1/2 text-[#929292] transition-colors hover:text-[#304633]"
              >
                <EyeIcon visible={showPassword} />
              </button>
            </div>
          </div>

          {/* Forgot password */}
          <div className="-mt-1 flex justify-end">
            <Link
              href="/forgot-password"
              className="font-sans text-[14px] font-semibold text-[#304633] underline underline-offset-4 transition-colors hover:text-[#c49a55]"
            >
              Forgot password?
            </Link>
          </div>

          {/* Sign in button */}
          <button
            type="submit"
            className="mt-1 flex h-[48px] w-full items-center justify-center gap-2 rounded-[11px] bg-[#304633] px-6 font-sans text-[15px] font-semibold text-white transition-all duration-200 hover:bg-[#24392a] active:scale-[0.99] focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#304633]"
          >
            Sign in
            <ArrowRightIcon />
          </button>

        </form>

        {/* Create account */}
        <p className="mt-7 text-center font-sans text-[14px] text-[#827d73]">
          Don&apos;t have an account?{" "}
          <Link
            href="/register"
            className="font-semibold text-[#304633] hover:text-[#c49a55]"
          >
            Create account
          </Link>
        </p>

      </div>
    </section>
  );
}
