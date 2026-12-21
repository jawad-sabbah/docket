import type { Metadata } from "next";
import { Suspense, type ReactNode } from "react";

import ResetPasswordForm from "@/features/authentication/components/ResetPasswordForm";
import LoginBranding from "@/features/authentication/components/LoginBranding";

export const metadata: Metadata = {
  title: "Reset password | Docket",
  description: "Choose a new password for your Docket account.",
};

interface ResetPasswordPageProps {
  searchParams: Promise<{
    token?: string;
  }>;
}

interface PageShellProps {
  children: ReactNode;
}

/**
 * Shared layout using the existing Docket login design.
 */
function ResetPasswordPageShell({
  children,
}: PageShellProps) {
  return (
    <main className="grid min-h-screen grid-cols-1 bg-[#fcf7f0] lg:grid-cols-[56%_44%]">

      {/* LEFT: Reset password content */}
      <section className="flex min-h-screen w-full items-center justify-center bg-[#fcf7f0] px-6 py-10 sm:px-10 lg:px-16 xl:px-20">
        <div className="mx-auto w-full max-w-none lg:max-w-125">
          {children}
        </div>
      </section>

      {/* RIGHT: Existing Docket branding */}
      <LoginBranding />

    </main>
  );
}

/**
 * Async component that reads the reset token.
 * It is rendered inside Suspense.
 */
async function ResetPasswordContent({
  searchParams,
}: ResetPasswordPageProps) {
  const params = await searchParams;

  return (
    <ResetPasswordPageShell>
      <ResetPasswordForm token={params.token ?? ""} />
    </ResetPasswordPageShell>
  );
}

/**
 * Loading fallback while Next.js resolves searchParams.
 */
function ResetPasswordFallback() {
  return (
    <ResetPasswordPageShell>
      <div
        className="flex min-h-[400px] flex-col items-center justify-center gap-4"
        role="status"
        aria-live="polite"
      >
        <div className="h-10 w-10 animate-spin rounded-full border-[3px] border-[#e5d6bd] border-t-[#304633]" />

        <p className="font-sans text-[13px] font-normal leading-5 text-[#5f6b66]">
          Loading password reset...
        </p>
      </div>
    </ResetPasswordPageShell>
  );
}

export default function ResetPasswordPage({
  searchParams,
}: ResetPasswordPageProps) {
  return (
    <Suspense fallback={<ResetPasswordFallback />}>
      <ResetPasswordContent searchParams={searchParams} />
    </Suspense>
  );
}