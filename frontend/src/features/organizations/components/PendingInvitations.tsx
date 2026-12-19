"use client";

import {
  useEffect,
  useRef,
  useState,
} from "react";

import { ApiError } from "@/lib/api/api-client";

import {
  getPendingInvitations,
  resendInvitation,
  revokeInvitation,
} from "../services/invitation.service";

import {
  INVITATION_ROLE_LABELS,
  type PendingInvitationResponse,
  type PendingInvitationsPage,
} from "../types/invitation.types";

// =========================================================
// COMPONENT PROPS
// =========================================================

interface PendingInvitationsProps {
  organizationId: string;

  canManage: boolean;

  onAccessError: (
    err: unknown,
    operation: "list" | "write",
  ) => boolean;
}

// =========================================================
// ACTION TYPES
// =========================================================

type InvitationAction = "resend" | "revoke";

interface InvitationNotice {
  kind: "success" | "error";
  text: string;
}

interface ActiveAction {
  id: string;
  action: InvitationAction;
}

// =========================================================
// CONSTANTS
// =========================================================

const PAGE_SIZE = 10;

const dateFormatter = new Intl.DateTimeFormat("en-GB", {
  dateStyle: "medium",
});

const buttonClass = `
  min-h-11
  rounded-xl
  border border-[#ded9cf]
  px-4 py-2
  text-sm font-semibold
  transition-colors
  hover:bg-[#faf6ee]
  disabled:cursor-not-allowed
  disabled:opacity-50
`;

// =========================================================
// INVITATION ACTION ERROR MESSAGES
// =========================================================

function getActionError(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.status === 429) {
      return "Too many requests. Wait before trying again.";
    }

    if (
      err.code === "INVITATION_EMAIL_DELIVERY_FAILED"
    ) {
      return "The link changed, but email delivery failed. The old link no longer works.";
    }

    if (err.code === "INVITATION_EXPIRED") {
      return "This invitation has expired.";
    }

    if (err.status === 404) {
      return "This invitation could not be found.";
    }

    if (err.status === 409) {
      return "This invitation is no longer pending.";
    }
  }

  return "Couldn’t confirm the change. Check the list before trying again.";
}

// =========================================================
// PENDING INVITATIONS COMPONENT
// =========================================================

export default function PendingInvitations({
  organizationId,
  canManage,
  onAccessError,
}: PendingInvitationsProps) {

  // =======================================================
  // LIST STATES
  // =======================================================

  const [request, setRequest] = useState({
    page: 1,
  });

  const [data, setData] =
    useState<PendingInvitationsPage | null>(null);

  const [error, setError] = useState("");

  // =======================================================
  // INVITATION ACTION STATES
  // =======================================================

  const [notice, setNotice] =
    useState<InvitationNotice | null>(null);

  const [busy, setBusy] =
    useState<ActiveAction | null>(null);

  const [target, setTarget] =
    useState<PendingInvitationResponse | null>(null);

  // =======================================================
  // REFERENCES
  // =======================================================

  const dialog = useRef<HTMLDialogElement>(null);

  const actionLock = useRef(false);

  // =======================================================
  // DERIVED STATES
  // =======================================================

  const loading = !data && !error;

  const pager = data?.pagination;

  // =======================================================
  // REFRESH OR CHANGE PAGE
  // =======================================================

  function load(
    page: number,
    feedback: InvitationNotice | null = null,
  ) {
    setNotice(feedback);

    setError("");

    setData(null);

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

        // Return to the first page when the current
        // page becomes empty after an operation.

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

        // =================================================
        // AUTHENTICATION AND AUTHORIZATION ERRORS
        // =================================================

        if (onAccessError(err, "list")) {
          return;
        }

        // =================================================
        // RATE LIMITING AND GENERAL ERRORS
        // =================================================

        setError(
          err instanceof ApiError &&
            err.status === 429
            ? "Too many requests. Wait before refreshing."
            : "Couldn’t load invitations. Select Refresh to try again.",
        );
      });

    return () => {
      active = false;
    };
  }, [organizationId, request, onAccessError]);

  // =======================================================
  // HANDLE RESEND AND REVOKE
  // =======================================================

  async function handleAction(
    action: InvitationAction,
    item: PendingInvitationResponse,
  ) {
    // Prevent unauthorized and duplicate operations.

    if (
      !canManage ||
      actionLock.current ||
      loading ||
      item.status !== "pending"
    ) {
      return;
    }

    const invitationId = item.invitation_id;

    actionLock.current = true;

    setBusy({
      id: invitationId,
      action,
    });

    setNotice(null);

    try {
      // ===================================================
      // CALL EXISTING DOC-26 SERVICE
      // ===================================================

      const isResend = action === "resend";

      const executeAction = isResend
        ? resendInvitation
        : revokeInvitation;

      const result = await executeAction(
        organizationId,
        invitationId,
      );

      // ===================================================
      // VALIDATE API RESPONSE
      // ===================================================

      const expectedStatus = isResend
        ? "pending"
        : "revoked";

      if (
        result.id !== invitationId ||
        result.organization_id !== organizationId ||
        result.status !== expectedStatus
      ) {
        load(request.page, {
          kind: "error",
          text: "Unexpected response. Check the updated list.",
        });

        return;
      }

      // ===================================================
      // SUCCESS AND AUTOMATIC REFRESH
      // ===================================================

      load(request.page, {
        kind: "success",

        text: isResend
          ? `Invitation resent to ${item.invited_email}.`
          : `Invitation revoked for ${item.invited_email}.`,
      });

    } catch (err) {
      // ===================================================
      // AUTHENTICATION AND AUTHORIZATION ERRORS
      // ===================================================

      if (onAccessError(err, "write")) {
        return;
      }

      // ===================================================
      // INVITATION OPERATION ERRORS
      // ===================================================

      const feedback: InvitationNotice = {
        kind: "error",
        text: getActionError(err),
      };

      if (
        err instanceof ApiError &&
        err.status === 429
      ) {
        // Avoid another API request while rate limited.

        setNotice(feedback);

      } else {
        // Refresh after delivery failure, expiration,
        // missing invitations or uncertain operations.

        load(request.page, feedback);
      }

    } finally {
      // ===================================================
      // RELEASE OPERATION LOCK
      // ===================================================

      actionLock.current = false;

      setBusy(null);
    }
  }

  // =======================================================
  // OPEN REVOKE CONFIRMATION
  // =======================================================

  function openRevokeDialog(
    item: PendingInvitationResponse,
  ) {
    if (
      !canManage ||
      actionLock.current ||
      item.status !== "pending"
    ) {
      return;
    }

    setTarget(item);

    dialog.current?.showModal();
  }

  // =======================================================
  // CLOSE REVOKE CONFIRMATION
  // =======================================================

  function closeRevokeDialog() {
    dialog.current?.close();
  }

  // =======================================================
  // CONFIRM REVOCATION
  // =======================================================

  function confirmRevoke() {
    if (
      !target ||
      !canManage ||
      actionLock.current
    ) {
      return;
    }

    closeRevokeDialog();

    void handleAction("revoke", target);
  }

  // =======================================================
  // MAIN RENDER
  // =======================================================

  return (
    <section
      aria-labelledby="pending-title"
      aria-busy={loading || Boolean(busy)}
      className="
        mt-6 rounded-2xl
        border border-[#eee4d8]
        bg-white p-5
        text-[#173e30]
        shadow-sm sm:p-8
      "
    >
      {/* ==================================================
          SECTION HEADER
      ================================================== */}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2
          id="pending-title"
          className="font-serif text-2xl font-bold"
        >
          Pending invitations

          {pager && (
            <span
              className="
                ml-2 rounded-full
                bg-[#edf4ee]
                px-3 py-1
                align-middle
                font-sans text-sm
              "
            >
              {pager.total_items}
            </span>
          )}
        </h2>

        {/* Refresh button */}

        <button
          type="button"
          className={buttonClass}
          disabled={loading || Boolean(busy)}
          onClick={() => load(request.page)}
        >
          Refresh
        </button>
      </div>

      {/* ==================================================
          ACTION NOTIFICATIONS
      ================================================== */}

      {notice && (
        <p
          role={
            notice.kind === "error"
              ? "alert"
              : "status"
          }
          className={`
            mt-4 break-words
            rounded-xl p-4
            text-sm

            ${
              notice.kind === "error"
                ? "border border-red-200 bg-red-50 text-red-700"
                : "border border-green-200 bg-green-50 text-[#075037]"
            }
          `}
        >
          {notice.text}
        </p>
      )}

      {/* ==================================================
          LOADING STATE
      ================================================== */}

      {loading && (
        <div
          role="status"
          className="
            mt-5 flex items-center
            gap-3 text-sm text-[#69645e]
          "
        >
          <span
            aria-hidden="true"
            className="
              h-4 w-4 animate-spin
              rounded-full border-2
              border-[#304633]
              border-t-transparent
            "
          />

          Loading invitations…
        </div>
      )}

      {/* ==================================================
          LIST ERROR STATE
      ================================================== */}

      {error && (
        <p
          role="alert"
          className="
            mt-5 rounded-xl
            border border-red-200
            bg-red-50 px-4 py-3
            text-sm text-red-700
          "
        >
          {error}
        </p>
      )}

      {/* ==================================================
          EMPTY STATE
      ================================================== */}

      {data?.items.length === 0 && (
        <p
          className="
            mt-5 rounded-xl
            bg-[#fcf7f0] p-5
            text-center text-sm
            text-[#69645e]
          "
        >
          No pending invitations in this workspace.
        </p>
      )}

      {/* ==================================================
          INVITATIONS LIST
      ================================================== */}

      <ul className="mt-4 divide-y divide-[#eee4d8]">
        {data?.items.map((item) => {
          const current =
            busy?.id === item.invitation_id
              ? busy.action
              : null;

          return (
            <li
              key={item.invitation_id}
              className="
                grid items-center
                gap-4 py-5 text-sm
                lg:grid-cols-[2fr_2fr_auto]
              "
            >
              {/* Employee information */}

              <div className="min-w-0">
                <p className="break-all font-semibold">
                  {item.invited_email}
                </p>

                {/* Role and status badges */}

                <div
                  className="
                    mt-2 flex flex-wrap
                    gap-2 text-xs font-medium
                  "
                >
                  <span
                    className="
                      rounded-lg bg-[#edf4ee]
                      px-2.5 py-1
                      text-[#173e30]
                    "
                  >
                    {INVITATION_ROLE_LABELS[
                      item.assigned_role
                    ]}
                  </span>

                  <span
                    className="
                      rounded-full
                      bg-[#fff3dc]
                      px-3 py-1
                      capitalize
                      text-[#805312]
                    "
                  >
                    {item.status}
                  </span>
                </div>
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

              {/* ==========================================
                  INVITATION ACTIONS
              ========================================== */}

              {canManage && item.status === "pending" && (
                <div
                  role="group"
                  aria-label={`Actions for ${item.invited_email}`}
                  className="flex flex-wrap gap-2"
                >
                  {/* Resend invitation */}

                  <button
                    type="button"
                    disabled={Boolean(busy)}
                    aria-busy={current === "resend"}
                    className={`
                      ${buttonClass}
                      flex-1
                      text-[#173e30]
                    `}
                    onClick={() =>
                      handleAction("resend", item)
                    }
                  >
                    {current === "resend"
                      ? "Sending…"
                      : "Resend"}
                  </button>

                  {/* Revoke invitation */}

                  <button
                    type="button"
                    disabled={Boolean(busy)}
                    aria-busy={current === "revoke"}
                    aria-haspopup="dialog"
                    className={`
                      ${buttonClass}
                      flex-1
                      border-red-200
                      text-red-700
                      hover:bg-red-50
                    `}
                    onClick={() =>
                      openRevokeDialog(item)
                    }
                  >
                    {current === "revoke"
                      ? "Revoking…"
                      : "Revoke"}
                  </button>
                </div>
              )}
            </li>
          );
        })}
      </ul>

      {/* ==================================================
          PAGINATION
      ================================================== */}

      {pager && pager.total_pages > 1 && (
        <nav
          aria-label="Invitation pages"
          className="
            mt-4 flex flex-wrap
            items-center justify-between
            gap-3 border-t border-[#eee4d8]
            pt-5 text-sm
          "
        >
          <button
            type="button"
            className={buttonClass}
            disabled={
              Boolean(busy) || !pager.has_previous
            }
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
            disabled={
              Boolean(busy) || !pager.has_next
            }
            onClick={() => load(pager.page + 1)}
          >
            Next
          </button>
        </nav>
      )}

      {/* ==================================================
          REVOKE CONFIRMATION DIALOG
      ================================================== */}

      <dialog
        ref={dialog}
        aria-labelledby="revoke-title"
        aria-describedby="revoke-info"
        onClose={() => setTarget(null)}
        className="
          m-auto
          w-[calc(100%-2rem)]
          max-w-md
          rounded-2xl
          bg-white p-6
          text-[#173e30]
          shadow-xl
          backdrop:bg-black/40
        "
      >
        {/* Dialog heading */}

        <h3
          id="revoke-title"
          className="
            font-serif text-2xl
            font-bold text-[#173e30]
          "
        >
          Revoke invitation?
        </h3>

        {/* Dialog description */}

        <p
          id="revoke-info"
          className="
            mt-3 text-sm
            leading-6 text-[#69645e]
          "
        >
          <strong className="break-all">
            {target?.invited_email}
          </strong>{" "}
          will no longer be able to join using this link.
        </p>

        {/* Dialog actions */}

        <div
          className="
            mt-6 flex flex-wrap
            justify-end gap-3
          "
        >
          <button
            type="button"
            className={buttonClass}
            onClick={closeRevokeDialog}
          >
            Cancel
          </button>

          <button
            type="button"
            disabled={
              !canManage ||
              !target ||
              Boolean(busy)
            }
            className="
              min-h-11 rounded-xl
              bg-red-700 px-4
              text-sm font-semibold
              text-white
              transition-colors
              hover:bg-red-800
              disabled:cursor-not-allowed
              disabled:opacity-50
            "
            onClick={confirmRevoke}
          >
            Revoke invitation
          </button>
        </div>
      </dialog>
    </section>
  );
}