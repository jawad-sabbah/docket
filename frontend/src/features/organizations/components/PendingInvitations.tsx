"use client";

import { useEffect, useState } from "react";

import { ApiError } from "@/lib/api/api-client";

import {
  getPendingInvitations,
} from "../services/invitation.service";

import {
  INVITATION_ROLE_LABELS,
  type PendingInvitationsPage,
} from "../types/invitation.types";

// =========================================================
// TYPES
// =========================================================

interface PendingInvitationsProps {
  organizationId: string;
}

// =========================================================
// CONSTANTS
// =========================================================

const PAGE_SIZE = 10;

const dateFormatter = new Intl.DateTimeFormat("en-GB", {
  dateStyle: "medium",
});

const buttonClass =
  "rounded-xl border border-[#ded9cf] px-4 py-2 text-sm font-semibold transition-colors hover:bg-[#faf6ee] disabled:cursor-not-allowed disabled:opacity-50";

// =========================================================
// PENDING INVITATIONS
// =========================================================

export default function PendingInvitations({
  organizationId,
}: PendingInvitationsProps) {
  const [request, setRequest] = useState({
    page: 1,
  });

  const [data, setData] =
    useState<PendingInvitationsPage | null>(null);

  const [error, setError] = useState("");

  const loading = !data && !error;

  const pager = data?.pagination;

  // =======================================================
  // REFRESH OR CHANGE PAGE
  // =======================================================

  function load(page: number) {
    setData(null);
    setError("");

    setRequest({ page });
  }

  // =======================================================
  // FETCH PENDING INVITATIONS
  // =======================================================

  useEffect(() => {
    let active = true;

    getPendingInvitations(
      organizationId,
      request.page,
      PAGE_SIZE,
    )
      .then((result) => {
        if (!active) return;

        // Return to the first page if the current page
        // no longer contains invitations.

        if (
          result.items.length === 0 &&
          request.page > 1
        ) {
          setRequest({ page: 1 });
          return;
        }

        setData(result);
      })
      .catch((err: unknown) => {
        if (!active) return;

        if (
          err instanceof ApiError &&
          err.status === 403
        ) {
          setError(
            "You don’t have permission to view invitations.",
          );
        } else if (
          err instanceof ApiError &&
          err.status === 401
        ) {
          setError(
            "Please sign in again to view invitations.",
          );
        } else {
          setError(
            "Couldn’t load invitations. Select Refresh to try again.",
          );
        }
      });

    return () => {
      active = false;
    };
  }, [organizationId, request]);

  // =======================================================
  // PRESENTATION
  // =======================================================

  return (
    <section
      aria-labelledby="pending-title"
      aria-busy={loading}
      className="
        mt-6 rounded-2xl border border-[#eee4d8]
        bg-white p-5 text-[#173e30] shadow-sm sm:p-8
      "
    >
      {/* Section header */}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2
          id="pending-title"
          className="font-serif text-2xl font-bold"
        >
          Pending invitations

          {pager && (
            <span
              className="
                ml-2 rounded-full bg-[#edf4ee]
                px-2.5 py-1 align-middle
                font-sans text-sm
              "
            >
              {pager.total_items}
            </span>
          )}
        </h2>

        <button
          type="button"
          className={buttonClass}
          disabled={loading}
          onClick={() => load(request.page)}
        >
          Refresh
        </button>
      </div>

      {/* Loading state */}

      {loading && (
        <p
          role="status"
          className="mt-5 text-sm text-[#69645e]"
        >
          Loading invitations…
        </p>
      )}

      {/* Error state */}

      {error && (
        <p
          role="alert"
          className="
            mt-5 rounded-xl border border-red-200
            bg-red-50 px-4 py-3 text-sm text-red-700
          "
        >
          {error}
        </p>
      )}

      {/* Empty state */}

      {data?.items.length === 0 && (
        <p
          className="
            mt-5 rounded-xl bg-[#fcf7f0]
            p-5 text-center text-sm text-[#69645e]
          "
        >
          No pending invitations in this workspace.
        </p>
      )}

      {/* Invitations list */}

      {!!data?.items.length && (
        <ul
          className="
            mt-5 divide-y divide-[#eee4d8]
            border-t border-[#eee4d8]
          "
        >
          {data.items.map((item) => (
            <li
              key={item.invitation_id}
              className="
                grid items-center gap-4 py-5 text-sm
                lg:grid-cols-[2fr_2fr_auto]
              "
            >
              {/* Employee information */}

              <div className="min-w-0">
                <p className="break-all font-semibold">
                  {item.invited_email}
                </p>

                <span
                  className="
                    mt-2 inline-block rounded-lg
                    bg-[#edf4ee] px-2.5 py-1
                    text-xs font-medium text-[#173e30]
                  "
                >
                  {INVITATION_ROLE_LABELS[
                    item.assigned_role
                  ]}
                </span>
              </div>

              {/* Invitation dates */}

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <p className="mb-1 text-xs text-[#69645e]">
                    Created
                  </p>

                  <time dateTime={item.created_at}>
                    {dateFormatter.format(
                      new Date(item.created_at),
                    )}
                  </time>
                </div>

                <div>
                  <p className="mb-1 text-xs text-[#69645e]">
                    Expires
                  </p>

                  <time dateTime={item.expires_at}>
                    {dateFormatter.format(
                      new Date(item.expires_at),
                    )}
                  </time>
                </div>
              </div>

              {/* Invitation status */}

              <span
                className="
                  w-fit rounded-full bg-[#fff3dc]
                  px-3 py-1 text-xs font-semibold
                  capitalize text-[#805312]
                "
              >
                {item.status}
              </span>
            </li>
          ))}
        </ul>
      )}

      {/* Pagination */}

      {pager && pager.total_pages > 1 && (
        <nav
          aria-label="Invitation pages"
          className="
            mt-4 flex flex-wrap items-center
            justify-between gap-3 border-t
            border-[#eee4d8] pt-5 text-sm
          "
        >
          <button
            type="button"
            className={buttonClass}
            disabled={!pager.has_previous}
            onClick={() => load(pager.page - 1)}
          >
            Previous
          </button>

          <span className="text-[#69645e]">
            Page {pager.page} of {pager.total_pages}
          </span>

          <button
            type="button"
            className={buttonClass}
            disabled={!pager.has_next}
            onClick={() => load(pager.page + 1)}
          >
            Next
          </button>
        </nav>
      )}
    </section>
  );
}