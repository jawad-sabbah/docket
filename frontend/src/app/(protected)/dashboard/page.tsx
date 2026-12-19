"use client";

import LogoutButton from "@/features/authentication/components/LogoutButton";

import { useOrganization } from "@/features/organizations/contexts/OrganizationProvider";

export default function DashboardPage() {
  const { organization } = useOrganization();

  return (
    <main className="min-h-screen bg-[#fcf7f0] px-6 py-10 sm:px-8 sm:py-12">

      <div className="mx-auto max-w-7xl">

        {/* Dashboard Header */}

        <header className="flex flex-col gap-6 sm:flex-row sm:items-center sm:justify-between">

          <div>
            <h1 className="font-serif text-3xl font-bold tracking-tight text-[#173e30] sm:text-4xl">
              Welcome to Docket
            </h1>

            <p className="mt-2 font-sans text-[15px] text-[#827d73]">
              Your workspace is ready.
            </p>
          </div>

          <LogoutButton />

        </header>

        {/* Active Organization */}

        {organization ? (
          <section className="mt-10 rounded-2xl border border-[#eee4d8] bg-white p-6 shadow-sm sm:p-8">

            <p className="text-sm font-semibold text-[#827d73]">
              YOUR ACTIVE WORKSPACE
            </p>

            <h2 className="mt-3 font-serif text-2xl font-bold text-[#075037]">
              {organization.name ?? "Organization workspace"}
            </h2>

            <div className="mt-5 grid gap-4 sm:grid-cols-2">

              <div>
                <p className="text-xs font-semibold text-[#827d73]">
                  Workspace identifier
                </p>

                <p className="mt-1 break-all text-sm text-[#173e30]">
                  {organization.slug ?? organization.id}
                </p>
              </div>

              <div>
                <p className="text-xs font-semibold text-[#827d73]">
                  Your role
                </p>

                <p className="mt-1 text-sm capitalize text-[#173e30]">
                  {organization.role}
                </p>
              </div>

            </div>

          </section>
        ) : (
          <section className="mt-10 rounded-2xl border border-[#eee4d8] bg-white p-6">
            <p className="text-sm text-[#827d73]">
              No active workspace is currently loaded.
            </p>
          </section>
        )}

      </div>

    </main>
  );
}
