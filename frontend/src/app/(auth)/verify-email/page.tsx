
import type { Metadata } from "next";
import { Suspense } from "react";
import { redirect } from "next/navigation";

import AuthBranding from "@/features/authentication/components/AuthBranding";
import VerificationEmailSent from "@/features/authentication/components/VerificationEmailSent";

export const metadata: Metadata = {
  title: "Verify your email | Docket",
  description: "Check your inbox to verify your Docket account.",
};

interface VerifyEmailPageProps {
  searchParams: Promise<{
    email?: string;
    sent?: string;
    reason?: string;
  }>;
}

// Reads request-specific search parameters.
async function VerificationContent({
  searchParams,
}: VerifyEmailPageProps) {
  const params = await searchParams;

  const email = params.email?.trim();

  if (!email) {
    redirect("/register");
  }

  // Whether the verification email was successfully sent.
  const emailSent = params.sent !== "0";

  // Whether the user already has an account.
  const isExistingAccount = params.reason === "existing";

  return (
    <VerificationEmailSent
      email={email}
      emailSent={emailSent}
      isExistingAccount={isExistingAccount}
    />
  );
}

// Loading fallback.
function VerificationFallback() {
  return (
    <div
      className="flex min-h-[300px] w-full items-center justify-center"
      role="status"
      aria-live="polite"
    >
      <div className="flex flex-col items-center gap-4">
        <div className="h-8 w-8 animate-spin rounded-full border-[3px] border-[#e5d6bd] border-t-[#304633]" />

        <p className="font-sans text-[13px] font-normal leading-5 text-[#5f6b66]">
          Loading verification details...
        </p>
      </div>
    </div>
  );
}

export default function VerifyEmailPage({
  searchParams,
}: VerifyEmailPageProps) {
  return (
    <main className="grid min-h-screen grid-cols-1 bg-[#fcf7f0] lg:grid-cols-[44%_56%]">

      <AuthBranding />

      <section className="flex min-h-screen items-center justify-center bg-[#fcf7f0] px-5 py-10 sm:px-8 lg:px-12 lg:py-12 xl:px-16">

        <Suspense fallback={<VerificationFallback />}>
          <VerificationContent searchParams={searchParams} />
        </Suspense>

      </section>

    </main>
  );
}
