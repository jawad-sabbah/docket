
import type { Metadata } from "next";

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

export default async function ResetPasswordPage({
  searchParams,
}: ResetPasswordPageProps) {
  const params = await searchParams;

  return (
    <main className="grid min-h-screen grid-cols-1 bg-[#fcf7f0] lg:grid-cols-[56%_44%]">

      {/* LEFT: Reset password form */}
      <section className="flex min-h-screen w-full items-center justify-center bg-[#fcf7f0] px-6 py-10 sm:px-10 lg:px-16 xl:px-20">

        <div className="mx-auto w-full max-w-none lg:max-w-125">
          <ResetPasswordForm token={params.token ?? ""} />
        </div>

      </section>

      {/* RIGHT: Existing Docket branding */}
      <LoginBranding />

    </main>
  );
}
