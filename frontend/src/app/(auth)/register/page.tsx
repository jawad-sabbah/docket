
import type { Metadata } from "next";

import AuthBranding from "@/features/authentication/components/AuthBranding";
import RegisterForm from "@/features/authentication/components/RegisterForm";
import PublicOnlyRoute from "@/features/authentication/components/PublicOnlyRoute";

export const metadata: Metadata = {
  title: "Create your account | Docket",
  description: "Create your Docket account.",
};

export default function RegisterPage() {
  return (
    <PublicOnlyRoute>
      <main className="grid min-h-screen grid-cols-1 bg-[#fcf7f0] lg:grid-cols-[44%_56%]">

        {/* Left: Docket branding */}
        <AuthBranding />

        {/* Right: Registration form */}
        <section className="flex min-h-screen items-start justify-center bg-[#fcf7f0] px-4 py-9 sm:px-6 sm:py-12 lg:items-center lg:px-12 lg:py-12 xl:px-16">
          <RegisterForm />
        </section>

      </main>
    </PublicOnlyRoute>
  );
}
