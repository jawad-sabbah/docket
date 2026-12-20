"use client";

import { useCallback } from "react";

import Link from "next/link";

import { useRouter } from "next/navigation";

import {
  useAuth,
} from "@/features/authentication/providers/AuthProvider";

import {
  useOrganization,
} from "@/features/organizations/contexts/OrganizationProvider";

import MembersManagement from "@/features/organizations/components/MembersManagement";

import {
  canViewOrganizationMembers,
} from "@/features/organizations/utils/membershipPermissions";

import type {
  MembershipRole,
} from "@/features/organizations/types/membership.types";
import WorkspaceNavbar from "@/components/layout/WorkspaceNavbar";

// =========================================================
// ORGANIZATION MEMBERS PAGE
// =========================================================

export default function OrganizationMembersPage() {
  const router = useRouter();

  // =======================================================
  // AUTHENTICATION CONTEXT
  // =======================================================

  const { user } = useAuth();

  // =======================================================
  // ORGANIZATION CONTEXT
  // =======================================================

  const {
    organization,
    isOrganizationLoading,
    setOrganization,
    clearOrganization,
  } = useOrganization();

  // =======================================================
  // HANDLE CURRENT USER ROLE CHANGE
  // =======================================================

  const handleCurrentRoleChanged = useCallback(
    (role: MembershipRole) => {
      if (!organization) return;

      if (organization.role !== role) {
        setOrganization({
          ...organization,
          role,
        });
      }

      // If the new role cannot view members, return to
      // the main dashboard.

      if (!canViewOrganizationMembers(role)) {
        router.replace("/dashboard");
      }
    },
    [
      organization,
      setOrganization,
      router,
    ],
  );

  // =======================================================
  // HANDLE SUCCESSFUL SELF-REMOVAL
  // =======================================================

  const handleCurrentMembershipRemoved = useCallback(
    () => {
      clearOrganization();

      router.replace("/dashboard");
    },
    [clearOrganization, router],
  );

  // =======================================================
  // ORGANIZATION LOADING STATE
  // =======================================================

  if (isOrganizationLoading || !user) {
    return (
      <main
        className="
          flex min-h-screen items-center justify-center
          bg-[#fcf7f0] p-6
        "
      >
        <p role="status" className="text-sm text-[#827d73]">
          Loading your organization...
        </p>
      </main>
    );
  }

  // =======================================================
  // NO ACTIVE ORGANIZATION
  // =======================================================

  if (!organization) {
    return (
      <main className="min-h-screen bg-[#fcf7f0] p-6">
        <section
          className="
            mx-auto mt-12 max-w-lg
            rounded-2xl border border-[#eee4d8]
            bg-white p-8 text-center shadow-sm
          "
        >
          <h1 className="font-serif text-2xl font-bold text-[#173e30]">
            No active workspace
          </h1>

          <p className="mt-3 text-sm text-[#827d73]">
            An active organization workspace is required
            to manage organization members.
          </p>

          <Link
            href="/dashboard"
            className="
              mt-6 inline-flex rounded-lg
              bg-[#075037] px-5 py-3
              text-sm font-medium text-white
            "
          >
            Back to dashboard
          </Link>
        </section>
      </main>
    );
  }

  // =======================================================
  // MAIN RENDER
  // =======================================================

  return (
  <>
    {/* ================================================
        SHARED WORKSPACE NAVBAR
    ================================================ */}

    <WorkspaceNavbar
      activePage="members"
      organizationName={organization.name ?? "Workspace"}
      userName={user.full_name ?? user.email}
      userEmail={user.email}
      canViewMembers={canViewOrganizationMembers(
        organization.role,
      )}
    />

    {/* ================================================
        MEMBERS PAGE
    ================================================ */}

    <main
      className="
        min-h-screen bg-[#fcf7f0]
        px-4 py-8
        sm:px-6 sm:py-10
        lg:px-8
        2xl:px-10
      "
    >
      <div className="mx-auto w-full max-w-[1600px]">

        {/* PAGE HEADER */}

                
        <header className="mb-8 mt-8">
          <div className="flex flex-wrap items-center gap-3">
            <span
              className="
                inline-flex items-center gap-2
                rounded-full bg-[#e8eee4]
                px-3 py-1.5 text-xs
                font-semibold text-[#075037]
              "
            >
              <span className="h-2 w-2 rounded-full bg-[#075037]" />
              TEAM & ACCESS
            </span>

            <span className="text-xs text-[#a19b91]">
              {organization.name ?? "Organization workspace"}
            </span>
          </div>

          <div className="mt-4 flex flex-wrap items-end justify-between gap-4">
            <div>
              <h1
                className="
                  font-serif text-3xl
                  font-bold tracking-tight
                  text-[#173e30]
                  sm:text-4xl
                "
              >
                Members & roles
              </h1>

              <p className="mt-3 max-w-2xl text-sm leading-relaxed text-[#827d73]">
                Your team makes the workspace work.
                Manage organization members, review their roles,
                and control access to your Docket workspace.
              </p>
            </div>
          </div>
        </header>


        {/* MEMBERS MANAGEMENT */}

        <MembersManagement
          key={`${organization.id}:${user.id}`}
          organizationId={organization.id}
          currentUserId={user.id}
          organizationRole={organization.role}
          onCurrentRoleChanged={handleCurrentRoleChanged}
          onCurrentMembershipRemoved={
            handleCurrentMembershipRemoved
          }
        />

      </div>
    </main>
  </>
);
}