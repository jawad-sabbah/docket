
import type { Metadata } from "next";

import LoginForm from "@/features/authentication/components/LoginForm";
import LoginBranding from "@/features/authentication/components/LoginBranding";

export const metadata: Metadata = {
  title: "Sign in | Docket",
  description: "Sign in to your Docket account.",
};

export default function LoginPage() {
  return (
    <main className="grid min-h-screen grid-cols-1 bg-[#fcf7f0] lg:grid-cols-[56%_44%]">

      {/* LEFT: Bigger login form */}
      <LoginForm />

      {/* RIGHT: Docket branding */}
      <LoginBranding />

    </main>
  );
}
