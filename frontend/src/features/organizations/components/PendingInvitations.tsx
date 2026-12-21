
"use client";

import {
  useEffect,
  useId,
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
  kind: "success" | "error" | "warning";
  title: string;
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
  day: "numeric",
  month: "short",
  year: "numeric",
});

// =========================================================
// BUTTON STYLES
// =========================================================

const buttonClass = `
  inline-flex min-h-11
  items-center justify-center gap-2
  rounded-xl border border-[#ded9cf]
  bg-white px-4 py-2
  font-sans text-[15px] font-medium text-[#52644b]
  transition-all duration-200
  hover:border-[#c8bda9]
  hover:bg-[#faf6ee]
  focus-visible:outline-2
  focus-visible:outline-offset-2
  focus-visible:outline-[#075037]
  disabled:cursor-not-allowed
  disabled:opacity-50
`;

// =========================================================
// FORMAT DATE
// =========================================================

function formatDate(value: string): string {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "Unavailable";
  }

  return dateFormatter.format(date);
}

// =========================================================
// CHECK INVITATION EXPIRATION
// =========================================================

function isInvitationExpired(
  item: PendingInvitationResponse,
): boolean {
  if (item.status !== "pending") {
    return false;
  }

  const expiration = new Date(item.expires_at);

  if (Number.isNaN(expiration.getTime())) {
    return false;
  }

  return expiration.getTime() <= Date.now();
}

// =========================================================
// INVITATION STATUS PRESENTATION
// =========================================================

function getStatusPresentation(
  item: PendingInvitationResponse,
) {
  if (isInvitationExpired(item)) {
    return {
      label: "Expired",
      className:
        "border-red-200 bg-red-50 text-red-700",
      dotClass: "bg-red-600",
    };
  }

  return {
    label: "Pending",
    className:
      "border-[#eadcbf] bg-[#f8f0df] text-[#84652f]",
    dotClass: "bg-[#b99755]",
  };
}

// =========================================================
// INVITATION ROLE BADGE
// =========================================================

function InvitationRoleBadge({
  role,
}: {
  role: PendingInvitationResponse["assigned_role"];
}) {
  return (
    <span
      className="
        inline-flex items-center
        rounded-full border border-[#d4dfd1]
        bg-[#e8eee4] px-3 py-1 font-sans text-[14px] font-medium tabular-nums
        text-[#075037]
      "
    >
      {INVITATION_ROLE_LABELS[role] ?? "Unknown role"}
    </span>
  );
}

// =========================================================
// INVITATION STATUS BADGE
// =========================================================

function InvitationStatusBadge({
  item,
}: {
  item: PendingInvitationResponse;
}) {
  const status = getStatusPresentation(item);

  return (
    <span
      className={`
        inline-flex items-center gap-2
        rounded-full border px-3 py-1 font-sans text-[14px] font-medium tabular-nums
        ${status.className}
      `}
    >
      <span
        className={`
          h-1.5 w-1.5 rounded-full
          ${status.dotClass}
        `}
      />

      {status.label}
    </span>
  );
}

// =========================================================
// DATE INFORMATION
// =========================================================

function InvitationDate({
  label,
  value,
  expired = false,
}: {
  label: string;
  value: string;
  expired?: boolean;
}) {
  return (
    <div className="min-w-0">

      <p className="
        font-sans text-[14px] font-medium normal-case text-[#5f6b66]
      ">
        {label}
      </p>

      <time
        dateTime={value}
        className={`
          mt-1 block font-sans text-[15px] font-normal tabular-nums
          ${
            expired
              ? "text-red-700"
              : "text-[#173e30]"
          }
        `}
      >
        {formatDate(value)}
      </time>

    </div>
  );
}

// =========================================================
// ACTION ERROR MESSAGES
// =========================================================

function getActionError(err: unknown): string {
  if (err instanceof ApiError) {

    if (err.status === 401) {
      return "Your session has expired. Please sign in again.";
    }

    if (err.status === 429) {
      return "Too many requests. Please wait before trying again.";
    }

    if (
      err.code === "INVITATION_EMAIL_DELIVERY_FAILED"
    ) {
      return "The invitation link was renewed, but email delivery failed. The previous link is no longer valid. Check the invitation and try again.";
    }

    if (err.code === "INVITATION_EXPIRED") {
      return "This invitation has expired. Review its status before trying another action.";
    }

    if (err.status === 404) {
      return "This invitation could not be found. It may have already been removed.";
    }

    if (err.status === 403) {
      return "You no longer have permission to manage this invitation.";
    }

    if (err.status === 409) {
      return "This invitation is no longer pending. Refresh the list to see its current status.";
    }

    if (err.status === 422) {
      return "This invitation cannot be modified in its current state.";
    }

    if (err.status >= 500) {
      return "The Docket service is temporarily unavailable. Refresh the list before trying again.";
    }
  }

  return "We couldn't confirm the change. Refresh the invitation list before trying again.";
}

// =========================================================
// INVITATION NOTICE
// =========================================================

function Notice({
  notice,
  onDismiss,
}: {
  notice: InvitationNotice;
  onDismiss: () => void;
}) {
  const styles = {
    success: {
      container: "border-[#d4dfd1] bg-[#e8eee4]",
      icon: "text-[#075037]",
      title: "text-[#075037]",
      text: "text-[#52644b]",
    },

    warning: {
      container: "border-[#e5d6bd] bg-[#f5eee3]",
      icon: "text-[#92703c]",
      title: "text-[#72552c]",
      text: "text-[#806b49]",
    },

    error: {
      container: "border-red-200 bg-red-50",
      icon: "text-red-700",
      title: "text-red-800",
      text: "text-red-700",
    },
  };

  const style = styles[notice.kind];

  return (
    <div
      role={notice.kind === "success" ? "status" : "alert"}
      aria-live="polite"
      className={`
        flex items-start gap-3
        rounded-xl border p-4
        ${style.container}
      `}
    >

      <svg
        className={`mt-0.5 shrink-0 ${style.icon}`}
        width="20"
        height="20"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        {notice.kind === "success" ? (
          <path d="m5 12 4 4L19 6" />
        ) : (
          <>
            <circle cx="12" cy="12" r="10" />
            <path d="M12 8v4" />
            <path d="M12 16h.01" />
          </>
        )}
      </svg>

      <div className="min-w-0 flex-1">

        <p className={`font-sans text-[14px] font-medium ${style.title}`}>
          {notice.title}
        </p>

        <p className={`mt-1 font-sans text-[13px] font-normal leading-5 ${style.text}`}>
          {notice.text}
        </p>

      </div>

      <button
        type="button"
        aria-label="Dismiss notification"
        onClick={onDismiss}
        className="
          shrink-0 rounded-lg p-1
          text-[#827d73]
          transition-colors hover:bg-black/5
        "
      >
        ×
      </button>

    </div>
  );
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
  // ACCESSIBLE IDS
  // =======================================================

  const id = useId();

  const revokeTitleId = `${id}-revoke-title`;
  const revokeDescriptionId = `${id}-revoke-description`;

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
  // ACTION STATES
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

  const pendingCount =
    pager?.total_items ?? 0;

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

        // Authentication and authorization.

        if (onAccessError(err, "list")) {
          return;
        }

        // General errors.

        setError(
          err instanceof ApiError &&
            err.status === 429
            ? "Too many requests. Please wait before refreshing."
            : "We couldn't load pending invitations. Please refresh and try again.",
        );
      });

    return () => {
      active = false;
    };
  }, [
    organizationId,
    request,
    onAccessError,
  ]);

  // =======================================================
  // HANDLE RESEND AND REVOKE
  // =======================================================

  async function handleAction(
    action: InvitationAction,
    item: PendingInvitationResponse,
  ) {
    if (
      !canManage ||
      actionLock.current ||
      loading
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
      // VALIDATE RESPONSE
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
          title: "Unexpected server response",
          text: "We couldn't verify the invitation update. Refresh the list to confirm its current status.",
        });

        return;
      }

      // ===================================================
      // SUCCESS AND AUTOMATIC REFRESH
      // ===================================================

      load(request.page, {
        kind: "success",
        title: isResend
          ? "Invitation resent successfully"
          : "Invitation revoked successfully",

        text: isResend
          ? `A new invitation email has been sent to ${item.invited_email}.`
          : `The invitation for ${item.invited_email} has been revoked.`,
      });

    } catch (err) {

      // ===================================================
      // AUTHENTICATION AND AUTHORIZATION
      // ===================================================

      if (onAccessError(err, "write")) {
        return;
      }

      // ===================================================
      // OPERATION ERRORS
      // ===================================================

      const feedback: InvitationNotice = {
        kind: "error",
        title:
          action === "resend"
            ? "Unable to resend invitation"
            : "Unable to revoke invitation",
        text: getActionError(err),
      };

      if (
        err instanceof ApiError &&
        err.status === 429
      ) {
        // Avoid another request while rate limited.

        setNotice(feedback);

      } else {
        // Refresh after uncertain operations.

        load(request.page, feedback);
      }

    } finally {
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
    loading
  ) {
    return;
  }

    setTarget(item);

    if (!dialog.current?.open) {
      dialog.current?.showModal();
    }
  }

  // =======================================================
  // CLOSE REVOKE CONFIRMATION
  // =======================================================

  function closeRevokeDialog() {
    if (actionLock.current) {
      return;
    }

    if (dialog.current?.open) {
      dialog.current.close();
    }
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

    const invitation = target;

    closeRevokeDialog();

    void handleAction("revoke", invitation);
  }

  // =======================================================
  // MAIN RENDER
  // =======================================================

  return (
    <section
      aria-labelledby={`${id}-pending-title`}
      aria-busy={loading || Boolean(busy)}
      className="
        mt-6 overflow-hidden
        rounded-2xl border border-[#e8e1d6]
        bg-white text-[#173e30]
        shadow-sm
      "
    >

      {/* ================================================
          SECTION HEADER
      ================================================ */}

      <header
        className="
          flex flex-wrap items-center
          justify-between gap-4
          border-b border-[#eee8de]
          px-5 py-5 sm:px-7 sm:py-6
        "
      >

        <div className="flex min-w-0 items-center gap-3">

          <div
            className="
              flex h-12 w-12 shrink-0
              items-center justify-center
              rounded-xl bg-[#e8eee4]
              text-[#075037]
            "
          >
            <svg
              width="22"
              height="22"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.7"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <rect x="3" y="5" width="18" height="14" rx="2" />
              <path d="m3 7 9 6 9-6" />
              <path d="M16 3h5" />
            </svg>
          </div>

          <div className="min-w-0">

            <div className="
              flex flex-wrap items-center gap-2
            ">
              <h2
                id={`${id}-pending-title`}
                className="
                  font-sans text-[22px] font-semibold leading-[1.3] tracking-tight text-[#173e30]
                "
              >
                Pending invitations
              </h2>

              <span className="
                rounded-full bg-[#e8eee4]
                px-3 py-1 font-sans text-[14px] font-medium tabular-nums
                text-[#075037]
              ">
                {pendingCount}
              </span>
            </div>

            <p className="
              mt-1 font-sans text-[16px] font-normal leading-[26px] text-[#827d73]
            ">
              Track and manage invitations sent to your team.
            </p>

          </div>
        </div>

        {/* REFRESH */}

        <button
          type="button"
          disabled={loading || Boolean(busy)}
          onClick={() => load(request.page)}
          className={buttonClass}
        >
          <svg
            width="16"
            height="16"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
            className={loading ? "animate-spin" : ""}
          >
            <path d="M20 7v5h-5" />
            <path d="M4 17v-5h5" />
            <path d="M5.5 9a7 7 0 0 1 12-2L20 12" />
            <path d="M18.5 15a7 7 0 0 1-12 2L4 12" />
          </svg>

          Refresh
        </button>

      </header>

      {/* ================================================
          NOTIFICATIONS
      ================================================ */}

      {notice && (
        <div className="px-5 pt-5 sm:px-7">
          <Notice
            notice={notice}
            onDismiss={() => setNotice(null)}
          />
        </div>
      )}

      {/* ================================================
          LOADING STATE
      ================================================ */}

      {loading && (
        <div
          role="status"
          className="
            flex min-h-56 flex-col
            items-center justify-center
            gap-4 p-6
          "
        >
          <span
            aria-hidden="true"
            className="
              h-9 w-9 animate-spin
              rounded-full border-[3px]
              border-[#e8eee4]
              border-t-[#075037]
              motion-reduce:animate-none
            "
          />

          <div className="text-center">
            <p className="
              font-sans text-[14px] font-medium
              text-[#173e30]
            ">
              Loading invitations
            </p>

            <p className="
              mt-1 font-sans text-[13px] font-normal leading-5 text-[#5f6b66]
            ">
              Retrieving your team&apos;s invitations...
            </p>
          </div>
        </div>
      )}

      {/* ================================================
          LIST ERROR
      ================================================ */}

      {error && (
        <div className="p-5 sm:p-7">

          <div
            role="alert"
            className="
              flex items-start gap-3
              rounded-xl border border-red-200
              bg-red-50 p-4
            "
          >
            <svg
              className="mt-0.5 shrink-0 text-red-700"
              width="20"
              height="20"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <circle cx="12" cy="12" r="10" />
              <path d="M12 8v4" />
              <path d="M12 16h.01" />
            </svg>

            <div>
              <p className="
                font-sans text-[14px] font-medium text-red-800
              ">
                Unable to load invitations
              </p>

              <p className="
                mt-1 font-sans text-[13px] font-normal leading-5 text-red-700
              ">
                {error}
              </p>
            </div>
          </div>

          <button
            type="button"
            className={`${buttonClass} mt-4`}
            onClick={() => load(request.page)}
          >
            Try again
          </button>

        </div>
      )}

      {/* ================================================
          EMPTY STATE
      ================================================ */}

      {!loading &&
        !error &&
        data?.items.length === 0 && (
          <div className="
            flex min-h-64 flex-col
            items-center justify-center
            px-6 py-12 text-center
          ">

            <div className="
              flex h-16 w-16 items-center
              justify-center rounded-2xl
              bg-[#e8eee4] text-[#075037]
            ">
              <svg
                width="30"
                height="30"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.6"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <rect x="3" y="5" width="18" height="14" rx="2" />
                <path d="m3 7 9 6 9-6" />
                <path d="m9 11 3 2 3-2" />
              </svg>
            </div>

            <h3 className="
              mt-5 font-sans text-[22px] font-semibold leading-[1.3] text-[#173e30]
            ">
              All caught up!
            </h3>

            <p className="
              mt-2 max-w-sm font-sans text-[16px] font-normal leading-[26px] text-[#827d73]
            ">
              There are no pending invitations right now.
              New employee invitations will appear here.
            </p>

          </div>
        )}

      {/* ================================================
          INVITATION CARDS
      ================================================ */}

      {!loading &&
        !error &&
        data &&
        data.items.length > 0 && (

          <div className="p-4 sm:p-6">

            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <p className="
                font-sans text-[13px] font-normal tabular-nums text-[#5f6b66]
              ">
                Manage your outstanding invitations
              </p>

              <span className="
                font-sans text-[13px] font-normal tabular-nums text-[#5f6b66]
              ">
                {data.items.length} displayed
              </span>
            </div>

            <ul className="space-y-3">

              {data.items.map((item) => {

                const current =
                  busy?.id === item.invitation_id
                    ? busy.action
                    : null;

                const expired =
                  isInvitationExpired(item);

                const canAct = canManage;

                return (
                  <li
                    key={item.invitation_id}
                    className="
                      group rounded-2xl
                      border border-[#eee8de]
                      bg-white p-4
                      transition-all duration-200
                      hover:border-[#d9e2d5]
                      hover:bg-[#fffefa]
                      hover:shadow-sm
                      sm:p-5
                    "
                  >

                    <div className="
                      grid gap-5
                      lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)_auto]
                      lg:items-center
                    ">

                      {/* ==================================
                          RECIPIENT INFORMATION
                      ================================== */}

                      <div className="
                        flex min-w-0 items-start gap-3
                      ">

                        {/* EMAIL AVATAR */}

                        <div
                          aria-hidden="true"
                          className="
                            flex h-12 w-12 shrink-0
                            items-center justify-center
                            rounded-xl bg-[#e8eee4]
                            text-[#075037]
                          "
                        >
                          <svg
                            width="21"
                            height="21"
                            viewBox="0 0 24 24"
                            fill="none"
                            stroke="currentColor"
                            strokeWidth="1.7"
                            strokeLinecap="round"
                            strokeLinejoin="round"
                          >
                            <rect x="3" y="5" width="18" height="14" rx="2" />
                            <path d="m3 7 9 6 9-6" />
                          </svg>
                        </div>

                        <div className="min-w-0 flex-1">

                          <p className="
                            break-all font-sans text-[15px] font-normal text-[#173e30]
                          ">
                            {item.invited_email}
                          </p>

                          <p className="
                            mt-1 font-sans text-[13px] font-normal tabular-nums text-[#5f6b66]
                          ">
                            Invitation recipient
                          </p>

                          <div className="
                            mt-3 flex flex-wrap
                            items-center gap-2
                          ">
                            <InvitationRoleBadge
                              role={item.assigned_role}
                            />

                            <InvitationStatusBadge
                              item={item}
                            />
                          </div>

                        </div>
                      </div>

                      {/* ==================================
                          INVITATION DATES
                      ================================== */}

                      <div className="
                        grid grid-cols-2 gap-3
                        rounded-xl bg-[#faf8f3]
                        p-3 sm:p-4
                      ">

                        <InvitationDate
                          label="Created"
                          value={item.created_at}
                        />

                        <InvitationDate
                          label={
                            expired
                              ? "Expired on"
                              : "Expires"
                          }
                          value={item.expires_at}
                          expired={expired}
                        />

                      </div>

                      {/* ==================================
                          INVITATION ACTIONS
                      ================================== */}

                      {canAct ? (

                        <div
                          role="group"
                          aria-label={`Actions for ${item.invited_email}`}
                          className="
                            flex flex-col gap-2
                            sm:flex-row
                            lg:flex-col
                          "
                        >

                          {/* RESEND */}

                          <button
                            type="button"
                            disabled={Boolean(busy)}
                            aria-busy={current === "resend"}
                            className="
                              inline-flex min-h-11
                              items-center justify-center
                              gap-2 rounded-xl
                              border border-[#d4dfd1]
                              bg-[#e8eee4]
                              px-4 py-2
                              font-sans text-[14px] font-medium text-[#075037]
                              transition-all duration-200
                              hover:border-[#075037]
                              hover:bg-[#dce8d9]
                              disabled:cursor-not-allowed
                              disabled:opacity-50
                            "
                            onClick={() =>
                              handleAction("resend", item)
                            }
                          >

                            {current === "resend" ? (
                              <span
                                aria-hidden="true"
                                className="
                                  h-4 w-4 animate-spin
                                  rounded-full border-2
                                  border-[#075037]
                                  border-t-transparent
                                "
                              />
                            ) : (
                              <svg
                                width="16"
                                height="16"
                                viewBox="0 0 24 24"
                                fill="none"
                                stroke="currentColor"
                                strokeWidth="1.8"
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                aria-hidden="true"
                              >
                                <path d="M20 7v5h-5" />
                                <path d="M4 17v-5h5" />
                                <path d="M5.5 9a7 7 0 0 1 12-2L20 12" />
                                <path d="M18.5 15a7 7 0 0 1-12 2L4 12" />
                              </svg>
                            )}

                            {current === "resend"
                              ? "Sending..."
                              : "Resend"}

                          </button>

                          {/* REVOKE */}

                          <button
                            type="button"
                            disabled={Boolean(busy)}
                            aria-busy={current === "revoke"}
                            aria-haspopup="dialog"
                            className="
                              inline-flex min-h-11
                              items-center justify-center
                              gap-2 rounded-xl
                              border border-[#efcccc]
                              bg-white px-4 py-2 font-sans text-[15px] font-medium
                              text-[#a43d3d]
                              transition-all duration-200
                              hover:border-red-300
                              hover:bg-red-50
                              disabled:cursor-not-allowed
                              disabled:opacity-50
                            "
                            onClick={() =>
                              openRevokeDialog(item)
                            }
                          >

                            <svg
                              width="16"
                              height="16"
                              viewBox="0 0 24 24"
                              fill="none"
                              stroke="currentColor"
                              strokeWidth="1.8"
                              strokeLinecap="round"
                              strokeLinejoin="round"
                              aria-hidden="true"
                            >
                              <path d="M3 6h18" />
                              <path d="M8 6V4h8v2" />
                              <path d="m19 6-1 14H6L5 6" />
                              <path d="M10 11v5M14 11v5" />
                            </svg>

                            {current === "revoke"
                              ? "Revoking..."
                              : "Revoke"}

                          </button>

                        </div>

                      ) : (
                        <div className="
                          flex items-center
                          font-sans text-[13px] font-normal tabular-nums text-[#5f6b66]
                        ">
                          {!canManage
                              ? "Invitation management unavailable"
                              : "No actions available"}
                        </div>
                      )}

                    </div>

                    {/* EXPIRED INFORMATION */}

                    {expired && (
                      <div className="
                        mt-4 flex items-start gap-2
                        rounded-lg border border-red-100
                        bg-red-50/70 px-3 py-2.5
                      ">
                        <svg
                          className="
                            mt-0.5 shrink-0 text-red-600
                          "
                          width="15"
                          height="15"
                          viewBox="0 0 24 24"
                          fill="none"
                          stroke="currentColor"
                          strokeWidth="1.8"
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          aria-hidden="true"
                        >
                          <circle cx="12" cy="12" r="10" />
                          <path d="M12 8v4" />
                          <path d="M12 16h.01" />
                        </svg>

                        <p className="
                          font-sans text-[13px] font-normal leading-5
                          text-red-700
                        ">
                          This invitation has passed its expiration
                          date. Check the result of any resend
                          operation before creating another invitation.
                        </p>
                      </div>
                    )}

                  </li>
                );
              })}

            </ul>

          </div>
        )}

      {/* ================================================
          PAGINATION
      ================================================ */}

      {pager && pager.total_pages > 1 && (
        <footer
          className="
            flex flex-col gap-4
            border-t border-[#eee8de]
            bg-[#fffefd]
            px-5 py-4
            sm:flex-row sm:items-center
            sm:justify-between sm:px-7
          "
        >

          <p className="
            font-sans text-[13px] font-normal tabular-nums text-[#5f6b66]
          ">
            Page{" "}
            <span className="text-[#173e30]">
              {pager.page}
            </span>{" "}
            of{" "}
            <span className="text-[#173e30]">
              {pager.total_pages}
            </span>
          </p>

          <nav
            aria-label="Invitation pages"
            className="
              flex flex-wrap items-center gap-2
            "
          >

            <button
              type="button"
              className={buttonClass}
              disabled={
                Boolean(busy) || !pager.has_previous
              }
              onClick={() =>
                load(pager.page - 1)
              }
            >
              Previous
            </button>

            <button
              type="button"
              className={buttonClass}
              disabled={
                Boolean(busy) || !pager.has_next
              }
              onClick={() =>
                load(pager.page + 1)
              }
            >
              Next
            </button>

          </nav>
        </footer>
      )}

      {/* ================================================
          REVOKE CONFIRMATION DIALOG
      ================================================ */}

      <dialog
        ref={dialog}
        aria-labelledby={revokeTitleId}
        aria-describedby={revokeDescriptionId}
        onCancel={(event) => {
          if (actionLock.current) {
            event.preventDefault();
          }
        }}
        onClick={(event) => {
          if (
            event.target === event.currentTarget &&
            !actionLock.current
          ) {
            closeRevokeDialog();
          }
        }}
        onClose={() => setTarget(null)}
        className="
          m-auto
          w-[calc(100%-2rem)]
          max-w-md
          max-h-[90dvh]
          overflow-y-auto
          rounded-2xl
          border border-[#e8e1d6]
          bg-white p-0
          text-[#173e30]
          shadow-2xl
          backdrop:bg-[#10281e]/40
          backdrop:backdrop-blur-sm
        "
      >

        <div className="p-6 sm:p-7">

          {/* WARNING ICON */}

          <div className="
            flex h-12 w-12
            items-center justify-center
            rounded-xl bg-red-50
            text-red-700
          ">
            <svg
              width="23"
              height="23"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M3 6h18" />
              <path d="M8 6V4h8v2" />
              <path d="m19 6-1 14H6L5 6" />
              <path d="M10 11v5M14 11v5" />
            </svg>
          </div>

          {/* DIALOG HEADING */}

          <h3
            id={revokeTitleId}
            className="
              mt-5 font-sans text-[22px] font-semibold leading-[1.3] text-[#173e30]
            "
          >
            Revoke invitation?
          </h3>

          <p
            id={revokeDescriptionId}
            className="
              mt-3 font-sans text-[16px] font-normal leading-[26px] text-[#827d73]
            "
          >
            Are you sure you want to revoke the invitation
            sent to{" "}
            <strong className="
              break-all text-[#173e30]
            ">
              {target?.invited_email}
            </strong>
            ?
          </p>

          {/* CONSEQUENCE */}

          <div className="
            mt-5 rounded-xl
            border border-[#eee8de]
            bg-[#faf8f3] p-4
          ">
            <p className="
              font-sans text-[14px] font-medium
              text-[#173e30]
            ">
              What happens next?
            </p>

            <p className="
              mt-2 font-sans text-[13px] font-normal leading-5 text-[#5f6b66]
            ">
              The invitation will be revoked, and the
              recipient will no longer be able to join
              your organization using this invitation link.
            </p>
          </div>

          {/* DIALOG ACTIONS */}

          <div className="
            mt-7 flex flex-col-reverse
            gap-3 sm:flex-row sm:justify-end
          ">

            <button
              type="button"
              className={buttonClass}
              disabled={Boolean(busy)}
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
                bg-red-700 px-5
                font-sans text-[15px] font-medium text-white
                transition-colors
                hover:bg-red-800
                disabled:cursor-not-allowed
                disabled:opacity-50
              "
              onClick={confirmRevoke}
            >
              {busy?.action === "revoke"
                ? "Revoking..."
                : "Confirm revocation"}
            </button>

          </div>

        </div>

      </dialog>

    </section>
  );
}
