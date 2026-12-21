"use client";

import {
  useEffect,
  useId,
  useRef,
  useState,
} from "react";

import {
  MEMBERSHIP_ROLE_LABELS,
  type OrganizationMemberResponse,
  type RemoveOrganizationMemberResponse,
} from "../types/membership.types";

import {
  canRemoveMember,
} from "../utils/membershipPermissions";

import MembershipStatusBadge from "./MembershipStatusBadge";

// =========================================================
// COMPONENT PROPS
// =========================================================

interface RemoveMemberDialogProps {
  member: OrganizationMemberResponse;

  currentMember: OrganizationMemberResponse | null;

  activeOwnerCount: number | null;

  isMutating: boolean;

  error: string | null;

  onClose: () => void;

  onConfirm: (
    membershipId: string,
  ) => Promise<RemoveOrganizationMemberResponse | null>;
}

// =========================================================
// REMOVE MEMBER CONFIRMATION DIALOG
// =========================================================

export default function RemoveMemberDialog({
  member,
  currentMember,
  activeOwnerCount,
  isMutating,
  error,
  onClose,
  onConfirm,
}: RemoveMemberDialogProps) {
  // =======================================================
  // DIALOG REFERENCES
  // =======================================================

  const dialogRef = useRef<HTMLDialogElement>(null);

  const submissionLock = useRef(false);

  const titleId = useId();
  const descriptionId = useId();

  // =======================================================
  // COMPONENT STATE
  // =======================================================

  const [isSubmitting, setIsSubmitting] =
    useState(false);

  const [submissionError, setSubmissionError] =
    useState<string | null>(null);

  // =======================================================
  // OPEN NATIVE CONFIRMATION DIALOG
  // =======================================================

  useEffect(() => {
    const dialog = dialogRef.current;

    if (!dialog) return;

    if (!dialog.open) {
      dialog.showModal();
    }

    return () => {
      if (dialog.open) {
        dialog.close();
      }
    };
  }, []);

  // =======================================================
  // MEMBERSHIP REMOVAL PERMISSION
  // =======================================================

  const canRemove =
    currentMember !== null &&
    canRemoveMember(
      currentMember,
      member,
      activeOwnerCount,
    );

  // =======================================================
  // OPERATION STATE
  // =======================================================

  const isBusy = isSubmitting || isMutating;

  const canConfirm = canRemove && !isBusy;

  // =======================================================
  // SELF-REMOVAL IDENTIFICATION
  // =======================================================

  const isCurrentUser =
    currentMember?.user_id === member.user_id;

  // =======================================================
  // OWNER PROTECTION
  // =======================================================

  const isLastActiveOwner =
    member.role === "owner" &&
    member.status === "active" &&
    activeOwnerCount === 1;

  const isOwnerCountUnavailable =
    member.role === "owner" &&
    member.status === "active" &&
    activeOwnerCount === null;

  // =======================================================
  // MEMBER DISPLAY INFORMATION
  // =======================================================

  const memberName =
    member.full_name?.trim() || member.email;

  const displayedError =
    submissionError ?? error;

  // =======================================================
  // UNAVAILABLE REMOVAL MESSAGE
  // =======================================================

  let unavailableMessage: string | null = null;

  if (!canRemove) {
    if (member.status !== "active") {
      unavailableMessage =
        "Only active organization memberships can be removed.";
    } else if (isLastActiveOwner) {
      unavailableMessage =
        "The last active organization owner cannot be removed.";
    } else if (isOwnerCountUnavailable) {
      unavailableMessage =
        "Owner information must be verified before removing this member.";
    } else if (
      currentMember?.role === "administrator" &&
      member.role === "owner"
    ) {
      unavailableMessage =
        "Organization administrators cannot remove organization owners.";
    } else {
      unavailableMessage =
        "You do not have permission to remove this member.";
    }
  }

  // =======================================================
  // CLOSE DIALOG
  // =======================================================

  function handleClose() {
    if (isBusy || submissionLock.current) {
      return;
    }

    onClose();
  }

  // =======================================================
  // CONFIRM MEMBER REMOVAL
  // =======================================================

  async function handleConfirm() {
    if (!canConfirm || submissionLock.current) {
      return;
    }

    submissionLock.current = true;

    setIsSubmitting(true);
    setSubmissionError(null);

    try {
      const result = await onConfirm(
        member.membership_id,
      );

      // Close only after successful membership removal.

      if (result) {
        onClose();
      }
    } catch (err) {
      setSubmissionError(
        err instanceof Error
          ? err.message
          : "Unable to remove the organization member.",
      );
    } finally {
      submissionLock.current = false;
      setIsSubmitting(false);
    }
  }

  // =======================================================
  // MAIN RENDER
  // =======================================================

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby={titleId}
      aria-describedby={descriptionId}
      onCancel={(event) => {
        event.preventDefault();
        handleClose();
      }}
      className="
        m-auto w-[calc(100%-2rem)]
        max-w-lg max-h-[90dvh]
        overflow-y-auto rounded-2xl
        border border-[#eee4d8]
        bg-white p-0 shadow-xl
        backdrop:bg-black/40
      "
    >
      <div className="p-6 sm:p-8">

        {/* ==============================================
            WARNING ICON
        ============================================== */}

        <div
          aria-hidden="true"
          className="
            flex h-12 w-12 items-center
            justify-center rounded-full
            bg-red-50 text-red-700
          "
        >
          <svg
            width="24"
            height="24"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.7"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <circle cx="12" cy="12" r="9" />
            <path d="M12 7v6" />
            <path d="M12 16h.01" />
          </svg>
        </div>

        {/* ==============================================
            HEADER
        ============================================== */}

        <header className="mt-5">
          <h2
            id={titleId}
            className="
              font-sans text-[22px] font-semibold leading-[1.3] text-[#173e30]
            "
          >
            Remove organization member
          </h2>

          <p
            id={descriptionId}
            className="
              mt-2 font-sans text-[16px] font-normal leading-[26px] text-[#827d73]
            "
          >
            Are you sure you want to remove this member
            from your organization?
          </p>
        </header>

        {/* ==============================================
            MEMBER INFORMATION
        ============================================== */}

        <div
          className="
            mt-6 rounded-xl border
            border-[#eee4d8]
            bg-[#fcf7f0] p-4
          "
        >
          <p className="font-sans text-[14px] font-medium text-[#827d73]">
            Selected member
          </p>

          <p
            className="
              mt-1 break-words font-sans text-[16px] font-medium text-[#173e30]
            "
          >
            {memberName}
          </p>

          <p className="mt-1 break-all font-sans text-[15px] font-normal text-[#827d73]">
            {member.email}
          </p>

          <dl className="mt-4 grid gap-4 sm:grid-cols-2">

            {/* Current role */}

            <div>
              <dt className="font-sans text-[14px] font-medium text-[#827d73]">
                Current role
              </dt>

              <dd className="mt-1 font-sans text-[15px] font-normal text-[#173e30]">
                {MEMBERSHIP_ROLE_LABELS[member.role]
                  ?? "Unknown role"}
              </dd>
            </div>

            {/* Membership status */}

            <div>
              <dt className="font-sans text-[14px] font-medium text-[#827d73]">
                Membership status
              </dt>

              <dd className="mt-1">
                <MembershipStatusBadge
                  status={member.status}
                />
              </dd>
            </div>
          </dl>
        </div>

        {/* ==============================================
            REMOVAL CONSEQUENCES
        ============================================== */}

        <div
          className="
            mt-6 rounded-xl border border-red-200
            bg-red-50 p-4
          "
        >
          <p className="font-sans text-[14px] font-medium text-red-700">
            What happens when you remove this member?
          </p>

          <ul
            className="
              mt-3 list-disc space-y-2 pl-5
              font-sans text-[16px] font-normal leading-[26px] text-red-700
            "
          >
            <li>
              Their access to this organization will
              be revoked.
            </li>

            <li>
              Their organization membership will become
              inactive.
            </li>

            <li>
              Their global Docket account will not
              be deleted.
            </li>
          </ul>
        </div>

        {/* ==============================================
            SELF-REMOVAL WARNING
        ============================================== */}

        {isCurrentUser && (
          <div
            className="
              mt-4 rounded-xl border border-[#e5d6bd]
              bg-[#f5eee3] p-4
            "
          >
            <p className="font-sans text-[14px] font-medium text-[#72552c]">
              You are removing yourself
            </p>

            <p className="mt-2 font-sans text-[13px] font-normal leading-5 text-[#72552c]">
              You will lose access to the current
              organization after this operation succeeds.
              Your Docket account will remain active.
            </p>
          </div>
        )}

        {/* ==============================================
            UNAVAILABLE ACTION MESSAGE
        ============================================== */}

        {unavailableMessage && (
          <p
            className="
              mt-4 rounded-xl bg-[#f5eee3]
              p-4 font-sans text-[13px] font-normal leading-5 text-[#72552c]
            "
          >
            {unavailableMessage}
          </p>
        )}

        {/* ==============================================
            BACKEND ERROR FEEDBACK
        ============================================== */}

        {displayedError && (
          <p
            role="alert"
            className="
              mt-4 rounded-xl border border-red-200
              bg-red-50 p-4 font-sans text-[13px] font-normal leading-5 text-red-700
            "
          >
            {displayedError}
          </p>
        )}

        {/* ==============================================
            CONFIRMATION ACTIONS
        ============================================== */}

        <footer
          className="
            mt-7 flex flex-col-reverse gap-3
            sm:flex-row sm:justify-end
          "
        >
          <button
            type="button"
            disabled={isBusy}
            onClick={handleClose}
            className="
              rounded-lg border border-[#ded8ce]
              px-5 py-3 font-sans text-[15px] font-medium
              text-[#173e30]
              hover:bg-[#fcf7f0]
              disabled:cursor-not-allowed
              disabled:opacity-50
            "
          >
            Cancel
          </button>

          <button
            type="button"
            disabled={!canConfirm}
            onClick={() => void handleConfirm()}
            className="
              rounded-lg bg-red-700
              px-5 py-3 font-sans text-[15px] font-medium
              text-white transition-colors
              hover:bg-red-800
              disabled:cursor-not-allowed
              disabled:opacity-50
            "
          >
            {isBusy
              ? "Removing member..."
              : "Remove member"}
          </button>
        </footer>
      </div>
    </dialog>
  );
}