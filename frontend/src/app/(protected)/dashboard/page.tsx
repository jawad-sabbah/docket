
import LogoutButton from "@/features/authentication/components/LogoutButton";

export default function DashboardPage() {
  return (
    <main className="min-h-screen bg-[#fcf7f0] px-6 py-10 sm:px-8 sm:py-12">
      <div className="mx-auto max-w-7xl">

        {/* Dashboard header */}
        <header className="flex flex-col gap-6 sm:flex-row sm:items-center sm:justify-between">

          <div>
            <h1 className="font-serif text-3xl font-bold tracking-tight text-[#173e30] sm:text-4xl">
              Welcome to Docket
            </h1>

            <p className="mt-2 font-sans text-[15px] text-[#827d73]">
              Your workspace is ready.
            </p>
          </div>

          {/* Logout */}
          <LogoutButton />

        </header>

      </div>
    </main>
  );
}
