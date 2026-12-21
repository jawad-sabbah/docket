import type { Metadata } from "next";
import { Suspense } from "react";

import AuthBranding from "@/features/authentication/components/AuthBranding";
import EmailVerificationConfirmation from "@/features/authentication/components/EmailVerificationConfirmation";

export const metadata: Metadata = {
  title: "Confirm your email | Docket",
  description: "Verify your email address to activate your Docket account.",
};

interface ConfirmationPageProps {
  searchParams: Promise<{
    token?: string;
    email?: string;
  }>;
}

async function ConfirmationContent({
  searchParams,
}: ConfirmationPageProps) {
  const params = await searchParams;

  const token = params.token?.trim() ?? "";
  const email = params.email?.trim();

  return (
    <EmailVerificationConfirmation
      token={token}
      email={email}
    />
  );
}

function ConfirmationFallback() {
  return (
    <div className="flex min-h-[300px] w-full items-center justify-center">
      <div className="flex flex-col items-center gap-4">
        <div className="h-8 w-8 animate-spin rounded-full border-[3px] border-[#e5d6bd] border-t-[#304633]" />

        <p className="font-sans text-[13px] font-normal leading-5 text-[#5f6b66]">
          Loading verification...
        </p>
      </div>
    </div>
  );
}

export default function ConfirmationPage({
  searchParams,
}: ConfirmationPageProps) {
  return (
    <main className="grid min-h-screen grid-cols-1 bg-[#fcf7f0] lg:grid-cols-[44%_56%]">

      <AuthBranding />

      <section className="flex min-h-screen items-center justify-center bg-[#fcf7f0] px-5 py-10 sm:px-8 lg:px-12 lg:py-12 xl:px-16">

        <Suspense fallback={<ConfirmationFallback />}>
          <ConfirmationContent searchParams={searchParams} />
        </Suspense>

      </section>
    </main>
  );
}
