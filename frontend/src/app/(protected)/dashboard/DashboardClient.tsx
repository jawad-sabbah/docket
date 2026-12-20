"use client";

import { useCallback, useEffect } from "react";
import Link from "next/link";

import DocketLogo from "@/features/authentication/components/DocketLogo";
import LogoutButton from "@/features/authentication/components/LogoutButton";

import { useAuth } from "@/features/authentication/providers/AuthProvider";

import {
  useOrganization,
} from "@/features/organizations/contexts/OrganizationProvider";

import InvitationManagement from "@/features/organizations/components/InvitationManagement";

import {
  useOrganizationMembers,
} from "@/features/organizations/hooks/useOrganizationMembers";

import {
  canViewOrganizationMembers,
} from "@/features/organizations/utils/membershipPermissions";

import {
  getDashboardConfig,
} from "@/features/organizations/utils/dashboardConfig";

import {
  MEMBERSHIP_ROLE_LABELS,
  type MembershipRole,
} from "@/features/organizations/types/membership.types";

// =========================================================
// SHARED DASHBOARD CARD
// =========================================================

function WorkspaceCard({
  title,
  value,
  description,
  variant = "default",
}: {
  title: string;
  value: string | number;
  description: string;
  variant?: "primary" | "default" | "role";
}) {
  const styles = {
    primary: {
      card: "bg-[#173e30] border-[#173e30]",
      title: "text-[#dbe7db]",
      value: "text-white",
      description: "text-[#c3d5cb]",
    },

    default: {
      card: "bg-white border-[#e6dfd3]",
      title: "text-[#706f65]",
      value: "text-[#173e30]",
      description: "text-[#827d73]",
    },

    role: {
      card: "bg-[#e8eee4] border-[#d4dfd1]",
      title: "text-[#52644b]",
      value: "text-[#173e30]",
      description: "text-[#52644b]",
    },
  };

  const current = styles[variant];

  return (
    <article
      className={`
        flex min-h-[160px] flex-col
        justify-between rounded-2xl border
        p-6 transition-all duration-200
        hover:-translate-y-0.5 hover:shadow-md
        motion-reduce:transform-none
        ${current.card}
      `}
    >
      <p
        className={`
          font-sans text-[13px]
          font-medium tracking-wide
          ${current.title}
        `}
      >
        {title}
      </p>

      <p
        className={`
          mt-4 font-sans font-semibold
          tracking-tight break-words
          ${
            variant === "role"
              ? "text-xl"
              : "text-4xl tabular-nums"
          }
          ${current.value}
        `}
      >
        {value}
      </p>

      <p
        className={`
          mt-3 font-sans text-xs
          leading-relaxed
          ${current.description}
        `}
      >
        {description}
      </p>
    </article>
  );
}

// =========================================================
// LIVE ORGANIZATION MANAGEMENT OVERVIEW
// =========================================================

function ManagementOverview({
  organizationId,
  currentUserId,
  organizationRole,
  onVerifiedRole,
}: {
  organizationId: string;
  currentUserId: string;
  organizationRole: string;
  onVerifiedRole: (role: MembershipRole) => void;
}) {
  const membership = useOrganizationMembers(
    organizationId,
    currentUserId,
  );

  const verifiedRole = membership.currentMember?.role;

  useEffect(() => {
    if (
      verifiedRole &&
      verifiedRole !== organizationRole
    ) {
      onVerifiedRole(verifiedRole);
    }
  }, [
    verifiedRole,
    organizationRole,
    onVerifiedRole,
  ]);

  return (
    <section
      id="workspace-management"
      className="scroll-mt-6"
    >
      <div
          className="
            flex flex-wrap items-center
            justify-between gap-4
          "
        >
          <h2
            className="
              font-sans text-[24px]
              font-semibold tracking-tight
              text-[#173e30]
            "
          >
            Workspace management
          </h2>

          <Link
            href="/dashboard/members"
            className="
              inline-flex items-center gap-2
              rounded-lg border border-[#d4dfd1]
              bg-[#e8eee4] px-4 py-2
              text-sm font-medium text-[#075037]
              transition-colors hover:bg-[#dce6d8]
            "
          >
            Manage members →
          </Link>
        </div>

      {membership.isLoading ? (
        <p role="status" className="mt-6 text-sm text-[#827d73]">
          Loading workspace information...
        </p>
      ) : membership.error ? (
        <div
          role="alert"
          className="mt-6 rounded-xl bg-red-50 p-4 text-sm text-red-700"
        >
          <p>{membership.error}</p>

          <button
            type="button"
            onClick={membership.refreshMembers}
            className="mt-3 font-semibold underline"
          >
            Try again
          </button>
        </div>
      ) : membership.currentMember ? (
        <>
          <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <WorkspaceCard
            title="Total memberships"
            value={membership.totalItems}
            description="Active and inactive members"
            variant="primary"
          />

          <WorkspaceCard
            title="Active owners"
            value={membership.activeOwnerCount ?? "—"}
            description="Organization ownership"
            variant="default"
          />

          <WorkspaceCard
            title="Your current role"
            value={
              MEMBERSHIP_ROLE_LABELS[
                membership.currentMember.role
              ]
            }
            description="Verified organization membership"
            variant="role"
          />
        </div>

          <div className="mt-8">
            <InvitationManagement
              key={`${organizationId}:${membership.currentMember.role}`}
              organizationId={organizationId}
              role={membership.currentMember.role}
            />
          </div>
        </>
      ) : (
        <p className="mt-6 text-sm text-[#827d73]">
          Membership information is unavailable.
        </p>
      )}
    </section>
  );
}

// =========================================================
// DASHBOARD CLIENT
// =========================================================

export default function DashboardClient() {
  const { user } = useAuth();

  const {
    organization,
    isOrganizationLoading,
    setOrganization,
  } = useOrganization();

  const synchronizeRole = useCallback(
    (role: MembershipRole) => {
      if (
        organization &&
        organization.role !== role
      ) {
        setOrganization({
          ...organization,
          role,
        });
      }
    },
    [organization, setOrganization],
  );

  const firstName =
    user?.full_name?.trim().split(/\s+/)[0]
    || "there";

  const initials =
    user?.full_name
      ?.trim()
      .split(/\s+/)
      .slice(0, 2)
      .map((part) => part.charAt(0))
      .join("")
      .toUpperCase()
    || user?.email?.charAt(0).toUpperCase()
    || "U";

  const config = organization
    ? getDashboardConfig(organization.role)
    : null;

  const canManageWorkspace =
    organization !== null &&
    canViewOrganizationMembers(organization.role);

  return (
    <div className="min-h-screen bg-[#fcf7f0]">

      {/* =================================================
    MAIN NAVIGATION
================================================= */}

<header className="sticky top-0 z-50 border-b border-[#eee4d8] bg-white">
  <div
    className="
      mx-auto grid w-full max-w-[1600px]
      grid-cols-[1fr_auto_1fr]
      items-center gap-4
      px-4 py-3
      sm:px-6 lg:px-8
    "
  >
    {/* LEFT: LOGO */}

    <Link
      href="/dashboard"
      className="justify-self-start"
      aria-label="Docket home"
    >
      <DocketLogo variant="dark" size="sm" />
    </Link>

    {/* CENTER: NAVIGATION */}

    <nav
      aria-label="Main navigation"
      className="hidden items-center gap-8 md:flex"
    >
      <Link
        href="/dashboard"
        aria-current="page"
        className="
          border-b-2 border-[#075037]
          py-3 text-sm font-semibold
          text-[#173e30]
        "
      >
        Overview
      </Link>

      {canManageWorkspace && (
        <Link
          href="/dashboard/members"
          className="
            border-b-2 border-transparent
            py-3 text-sm font-medium
            text-[#827d73]
            transition-colors
            hover:border-[#075037]
            hover:text-[#075037]
          "
        >
          Members
        </Link>
      )}
    </nav>

    {/* RIGHT: ORGANIZATION, PROFILE AND LOGOUT */}

    <div
      className="
        flex min-w-0 items-center
        justify-self-end gap-3
      "
    >
      <span
        className="
          hidden max-w-40 truncate
          text-sm font-medium text-[#173e30]
          lg:block
        "
      >
        {organization?.name ?? "Workspace"}
      </span>

      {/* PROFILE */}

      <div
        title={user?.full_name || "Profile"}
        className="
          flex h-10 w-10 shrink-0
          items-center justify-center
          rounded-full bg-[#173e30]
          text-sm font-semibold text-white
        "
      >
        {initials}
      </div>

      {/* SIGN OUT */}

      <LogoutButton />
    </div>
  </div>
</header>

      <main
          className="
            mx-auto w-full max-w-[1600px]
            px-4 py-8
            sm:px-6
            lg:px-8
            2xl:px-10
          "
        >

        {/* ORGANIZATION LOADING */}

        {isOrganizationLoading ? (
          <p role="status" className="py-12 text-center text-[#827d73]">
            Loading your workspace...
          </p>
        ) : !organization ? (
          <section className="rounded-2xl border border-[#eee4d8] bg-white p-8">
            <h1 className="font-serif text-3xl font-bold text-[#173e30]">
              Welcome back, {firstName}
            </h1>

            <p className="mt-3 text-[#827d73]">
              You do not currently have an active workspace.
            </p>

            <Link
              href="/onboarding/create-organization"
              className="
                mt-6 inline-flex rounded-xl
                bg-[#075037] px-5 py-3 text-white
              "
            >
              Create organization
            </Link>
          </section>
        ) : (
          <>
            {/* ROLE-BASED HERO */}

            <section
              className="
                relative isolate overflow-hidden
                rounded-2xl bg-[#eee5d6]
              "
            >
              <div
                aria-hidden="true"
                className="
                  absolute inset-0 -z-20
                  bg-[url('/images/docket-dashboard-hero.png')]
                  bg-cover bg-right bg-no-repeat
                "
              />

              <div
                aria-hidden="true"
                className="
                  absolute inset-0 -z-10
                  bg-gradient-to-r
                  from-[#fcf7f0]/95
                  via-[#fcf7f0]/85
                  to-[#fcf7f0]/20
                  md:from-[#fcf7f0]/90
                  md:via-[#fcf7f0]/40
                  md:to-transparent
                "
              />

              <div className="max-w-2xl px-6 py-12 sm:px-10 sm:py-16">
                <p className="text-sm font-semibold text-[#075037]">
                  {MEMBERSHIP_ROLE_LABELS[
                    organization.role as MembershipRole
                  ] ?? "Unverified organization role"}
                </p>

                <h1
                  className="
                    mt-4 font-serif text-4xl
                    font-bold tracking-tight
                    text-[#173e30]
                    sm:text-5xl
                  "
                >
                  Welcome back, {firstName}
                </h1>

                <p className="mt-4 max-w-lg text-base leading-relaxed text-[#4c5148]">
                  {config?.description
                    ?? "Your organization role could not be identified."}
                </p>

                <div className="mt-7 flex flex-col gap-3 sm:flex-row">

                  {canManageWorkspace ? (
                    <>
                      <Link
                        href="/dashboard/members"
                        className="
                          inline-flex items-center justify-center
                          rounded-xl px-5 py-3
                          text-sm font-semibold text-white
                        "
                        style={{
                          backgroundColor: config?.accent,
                        }}
                      >
                        Manage members →
                      </Link>

                      <a
                        href="#workspace-management"
                        className="
                          inline-flex items-center justify-center
                          rounded-xl border border-[#ded8ce]
                          bg-white px-5 py-3
                          text-sm font-semibold text-[#173e30]
                        "
                      >
                        {organization.role === "owner"
                          ? "Employee invitations"
                          : "Pending invitations"}
                      </a>
                    </>
                  ) : config ? (
                    <a
                      href="#workspace-capabilities"
                      className="
                        inline-flex items-center justify-center
                        rounded-xl px-5 py-3
                        text-sm font-semibold text-white
                      "
                      style={{
                        backgroundColor: config.accent,
                      }}
                    >
                      Workspace capabilities →
                    </a>
                  ) : null}
                </div>
              </div>
            </section>

            {/* REAL ORGANIZATION MANAGEMENT DATA */}

            {canManageWorkspace && user && (
              <div className="mt-10">
                <ManagementOverview
                  key={`${organization.id}:${user.id}`}
                  organizationId={organization.id}
                  currentUserId={user.id}
                  organizationRole={organization.role}
                  onVerifiedRole={synchronizeRole}
                />
              </div>
            )}

            {/* ROLE-BASED FUTURE WORKSPACE FEATURES */}

            {config && (
              <section
                id="workspace-capabilities"
                className="mt-10 scroll-mt-6"
              >
                <h2 className="font-serif text-2xl font-bold text-[#173e30]">
                  Workspace capabilities
                </h2>

                <p className="mt-2 text-sm text-[#827d73]">
                  Upcoming document intelligence features
                  available to your assigned role when implemented.
                </p>

                <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                  {config.features.map((feature) => (
                    <article
                      key={feature.title}
                      className="
                        rounded-2xl border border-[#eee4d8]
                        bg-white p-6 shadow-sm
                      "
                    >
                      <div
                        aria-hidden="true"
                        className="mb-4 h-1 w-10 rounded-full"
                        style={{
                          backgroundColor: config.accent,
                        }}
                      />

                      <h3 className="font-semibold text-[#173e30]">
                        {feature.title}
                      </h3>

                      <p className="mt-2 text-sm leading-relaxed text-[#827d73]">
                        {feature.description}
                      </p>

                      <span
                        className="
                          mt-4 inline-flex rounded-full
                          bg-[#f5eee3] px-3 py-1
                          text-xs font-medium text-[#72552c]
                        "
                      >
                        In development
                      </span>
                    </article>
                  ))}
                </div>
              </section>
            )}
          </>
        )}
      </main>
    </div>
  );
}