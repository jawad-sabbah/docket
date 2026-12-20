
"use client";

import Link from "next/link";

import DocketLogo from "@/features/authentication/components/DocketLogo";
import LogoutButton from "@/features/authentication/components/LogoutButton";

// =========================================================
// COMPONENT PROPS
// =========================================================

interface WorkspaceNavbarProps {
  activePage: "overview" | "members";
  organizationName: string;
  userName: string;
  userEmail?: string;
  canViewMembers: boolean;
}

// =========================================================
// NAVIGATION STYLING
// =========================================================

function getNavClass(active: boolean) {
  return `
    flex h-[72px] items-center
    border-b-2 px-1
    text-sm transition-colors duration-200
    ${
      active
        ? "border-[#075037] font-semibold text-[#173e30]"
        : "border-transparent font-medium text-[#827d73] hover:border-[#c49a55] hover:text-[#075037]"
    }
  `;
}

// =========================================================
// WORKSPACE NAVBAR
// =========================================================

export default function WorkspaceNavbar({
  activePage,
  organizationName,
  userName,
  userEmail,
  canViewMembers,
}: WorkspaceNavbarProps) {

  // =======================================================
  // USER INITIALS
  // =======================================================

  const displayName =
    userName?.trim() || userEmail || "User";

  const initials = displayName
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part.charAt(0))
    .join("")
    .toUpperCase()
    .slice(0, 2);

  // =======================================================
  // MAIN RENDER
  // =======================================================

  return (
    <header
      className="
        relative z-50
        w-full border-b border-[#eee4d8]
        bg-white
        lg:sticky lg:top-0
      "
    >
      <div
        className="
        relative mx-auto flex
        min-h-[72px] w-full max-w-[1600px]
        flex-wrap items-center
        justify-between gap-x-4
        px-4 py-3
        sm:px-6
        lg:px-8
      "
      >

        {/* ================================================
            LEFT: DOCKET LOGO
        ================================================ */}

        <Link
          href="/dashboard"
          aria-label="Docket home"
          className="
            order-1 flex shrink-0
            items-center justify-self-start
            transition-opacity hover:opacity-80
          "
        >
          <DocketLogo
            variant="dark"
            size="sm"
          />
        </Link>

        {/* ================================================
            CENTER: NAVIGATION
        ================================================ */}

        <nav
          aria-label="Workspace navigation"
          className="
            order-3 flex w-full
            items-center justify-center
            gap-10 border-t border-[#f0ede6]
            md:gap-12
            lg:order-none lg:absolute
            lg:left-1/2 lg:top-1/2
            lg:w-auto lg:-translate-x-1/2
            lg:-translate-y-1/2
            lg:border-0
          "
        >

          <Link
            href="/dashboard"
            aria-current={
              activePage === "overview"
                ? "page"
                : undefined
            }
            className={getNavClass(
              activePage === "overview",
            )}
          >
            Overview
          </Link>

          {canViewMembers && (
            <Link
              href="/dashboard/members"
              aria-current={
                activePage === "members"
                  ? "page"
                  : undefined
              }
              className={getNavClass(
                activePage === "members",
              )}
            >
              Members
            </Link>
          )}

        </nav>

        {/* ================================================
            RIGHT: ORGANIZATION AND PROFILE
        ================================================ */}

        <div
          className="
            order-2 ml-auto flex shrink-0
            items-center justify-self-end gap-2
            sm:gap-3
          "
        >

          {/* ORGANIZATION NAME */}

          <span
            title={organizationName}
            className="
              hidden max-w-40 truncate
              text-sm font-medium
              text-[#173e30]
              lg:block
            "
          >
            {organizationName}
          </span>

          {/* PROFILE AVATAR */}

          <div
            title={displayName}
            aria-label={`Signed in as ${displayName}`}
            className="
              flex h-10 w-10 shrink-0
              items-center justify-center
              rounded-full bg-[#173e30]
              text-sm font-semibold
              tracking-wide text-white
              ring-2 ring-[#e8eee4]
            "
          >
            {initials}
          </div>

          {/* SIGN OUT */}

          <LogoutButton />

        </div>

      </div>
    </header>
  );
}
