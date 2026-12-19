"use client";

import { useState } from "react";

import PendingInvitations from "@/features/organizations/components/PendingInvitations";
import LogoutButton from "@/features/authentication/components/LogoutButton";

import InvitationForm from "@/features/organizations/components/InvitationForm";

import {
  useOrganization,
} from "@/features/organizations/contexts/OrganizationProvider";

// =========================================================
// DASHBOARD PAGE
// =========================================================

export default function DashboardPage() {
  const {
    organization,
    isOrganizationLoading,
  } = useOrganization();


  // =========================================================
// INVITATION REFRESH STATE
// =========================================================

const [invitationRevision, setInvitationRevision] =
  useState(0);

function handleInvitationCreated() {
  setInvitationRevision((previous) => previous + 1);
}

// =========================================================
// INVITATION UI PERMISSIONS
// =========================================================

const canInviteEmployees =
  !isOrganizationLoading &&
  organization?.role === "owner";

const canViewInvitations =
  !isOrganizationLoading &&
  (
    organization?.role === "owner" ||
    organization?.role === "administrator"
  );
  // =======================================================
  // MAIN RENDER
  // =======================================================

  return (
    <main
      className="
        min-h-screen
        bg-[#FCF7F0]
        px-6 py-10
        sm:px-8 sm:py-12
      "
    >
      <div className="mx-auto max-w-7xl">

        {/* Dashboard header */}

        <header
          className="
            flex flex-col gap-6
            sm:flex-row
            sm:items-center
            sm:justify-between
          "
        >
          <div>
            <h1
              className="
                font-serif text-3xl
                font-bold tracking-tight
                text-[#173E30]
                sm:text-4xl
              "
            >
              Welcome to Docket
            </h1>

            <p
              className="
                mt-2 font-sans
                text-[15px]
                text-[#827D73]
              "
            >
              Your workspace is ready.
            </p>
          </div>

          <LogoutButton />

        </header>

        {/* Organization loading */}

        {isOrganizationLoading ? (
          <section
            role="status"
            className="
              mt-10 flex items-center
              gap-3 rounded-2xl
              border border-[#EEE4D8]
              bg-white p-6
            "
          >
            <span
              aria-hidden="true"
              className="
                h-5 w-5 animate-spin
                rounded-full
                border-2 border-[#E5D6BD]
                border-t-[#304633]
              "
            />

            <p className="text-sm text-[#827D73]">
              Loading your workspace...
            </p>
          </section>
        ) : organization ? (
          <section
            className="
              mt-10 rounded-2xl
              border border-[#EEE4D8]
              bg-white p-6
              shadow-sm sm:p-8
            "
          >
            {/* Workspace label */}

            <p
              className="
                text-sm font-semibold
                text-[#827D73]
              "
            >
              YOUR ACTIVE WORKSPACE
            </p>

            {/* Organization name */}

            <h2
              className="
                mt-3 font-serif
                text-2xl font-bold
                text-[#075037]
              "
            >
              {organization.name ??
                "Organization workspace"}
            </h2>

            {/* Workspace information */}

            <div
              className="
                mt-5 grid gap-4
                sm:grid-cols-2
              "
            >
              <div>
                <p
                  className="
                    text-xs font-semibold
                    text-[#827D73]
                  "
                >
                  Workspace identifier
                </p>

                <p
                  className="
                    mt-1 break-all
                    text-sm text-[#173E30]
                  "
                >
                  {organization.slug ??
                    organization.id}
                </p>
              </div>

              <div>
                <p
                  className="
                    text-xs font-semibold
                    text-[#827D73]
                  "
                >
                  Your role
                </p>

                <p
                  className="
                    mt-1 text-sm
                    capitalize text-[#173E30]
                  "
                >
                  {organization.role}
                </p>
              </div>
            </div>

          </section>
        ) : (
          <section
            className="
              mt-10 rounded-2xl
              border border-[#EEE4D8]
              bg-white p-6
            "
          >
            <p className="text-sm text-[#827D73]">
              No active workspace is currently loaded.
            </p>
          </section>
        )}

        {/* Employee invitation form — DOC-31 */}

        {/* =======================================================
            EMPLOYEE INVITATION FORM — DOC-31
        ======================================================= */}

        {canInviteEmployees && organization && (
          <InvitationForm
            key={organization.id}
            organizationId={organization.id}
            onInvitationCreated={handleInvitationCreated}
          />
        )}

        {/* =======================================================
            PENDING INVITATIONS — DOC-31
        ======================================================= */}

        {canViewInvitations && organization && (
          <PendingInvitations
            key={`${organization.id}:${invitationRevision}`}
            organizationId={organization.id}
            canManage={organization.role === "owner"}
          />
        )}

      </div>
    </main>
  );
}