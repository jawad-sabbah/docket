
import type { Metadata } from "next";

import ForgotPasswordForm from "@/features/authentication/components/ForgotPasswordForm";
import LoginBranding from "@/features/authentication/components/LoginBranding";

export const metadata: Metadata = {
  title: "Forgot password | Docket",
  description: "Recover access to your Docket account.",
};

export default function ForgotPasswordPage() {
  return (
    <main className="grid min-h-screen grid-cols-1 bg-[#fcf7f0] lg:grid-cols-[56%_44%]">

      {/* LEFT: Forgot password form */}
      <section className="flex min-h-screen w-full items-center justify-center bg-[#fcf7f0] px-6 py-10 sm:px-10 lg:px-16 xl:px-20">

        <div className="mx-auto w-full max-w-none lg:max-w-125">
          <ForgotPasswordForm />
        </div>

      </section>

      {/* RIGHT: Existing Docket branding */}
      <LoginBranding />

    </main>
  );
}
