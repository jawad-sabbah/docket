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
  type AssignableMembershipRole,
  type UpdateMemberRoleResponse,
} from "../types/membership.types";

import {
  getAssignableMemberRoles,
} from "../utils/membershipPermissions";

import MemberRoleSelect from "./MemberRoleSelect";

// =========================================================
// COMPONENT PROPS
// =========================================================

interface RoleChangeDialogProps {
  member: OrganizationMemberResponse;

  currentMember: OrganizationMemberResponse | null;

  activeOwnerCount: number | null;

  isMutating: boolean;

  error: string | null;

  onClose: () => void;

  onConfirm: (
    membershipId: string,
    newRole: AssignableMembershipRole,
  ) => Promise<UpdateMemberRoleResponse | null>;
}

// =========================================================
// ROLE CHANGE CONFIRMATION DIALOG
// =========================================================

export default function RoleChangeDialog({
  member,
  currentMember,
  activeOwnerCount,
  isMutating,
  error,
  onClose,
  onConfirm,
}: RoleChangeDialogProps) {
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

  const [selectedRole, setSelectedRole] =
    useState<AssignableMembershipRole | "">("");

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
  // AVAILABLE ROLE OPTIONS
  // =======================================================

  const availableRoles = currentMember
    ? getAssignableMemberRoles(
        currentMember,
        member,
        activeOwnerCount,
      )
    : [];

  // =======================================================
  // CONFIRMATION STATE
  // =======================================================

  const isBusy = isMutating || isSubmitting;

  const canConfirm =
    selectedRole !== "" &&
    availableRoles.includes(selectedRole) &&
    !isBusy;

  // =======================================================
  // SELF ROLE CHANGE IDENTIFICATION
  // =======================================================

  const isCurrentUser =
    currentMember?.user_id === member.user_id;

  // =======================================================
  // DISPLAY MEMBER IDENTITY
  // =======================================================

  const memberName =
    member.full_name?.trim() || member.email;

  const displayedError =
    submissionError ?? error;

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
  // HANDLE ROLE SELECTION
  // =======================================================

  function handleRoleSelection(
    role: AssignableMembershipRole | "",
  ) {
    setSelectedRole(role);
    setSubmissionError(null);
  }

  // =======================================================
  // CONFIRM ROLE CHANGE
  // =======================================================

  async function handleConfirm() {
    if (
      !canConfirm ||
      !selectedRole ||
      submissionLock.current
    ) {
      return;
    }

    submissionLock.current = true;

    setIsSubmitting(true);
    setSubmissionError(null);

    try {
      const result = await onConfirm(
        member.membership_id,
        selectedRole,
      );

      // Close the dialog only after a successful change.

      if (result) {
        onClose();
      }
    } catch (err) {
      setSubmissionError(
        err instanceof Error
          ? err.message
          : "Unable to update the member's role.",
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
        overflow-y-auto
        rounded-2xl border border-[#eee4d8]
        bg-white p-0 shadow-xl
        backdrop:bg-black/40
      "
    >
      <div className="p-6 sm:p-8">

        {/* ==============================================
            HEADER
        ============================================== */}

        <header>
          <h2
            id={titleId}
            className="
              font-sans text-[22px] font-semibold leading-[1.3] text-[#173e30]
            "
          >
            Change member role
          </h2>

          <p
            id={descriptionId}
            className="
              mt-2 font-sans text-[16px] font-normal leading-[26px] text-[#827d73]
            "
          >
            Select a new organization role and confirm
            the change before applying it.
          </p>
        </header>

        {/* ==============================================
            MEMBER INFORMATION
        ============================================== */}

        <div
          className="
            mt-6 rounded-xl border border-[#eee4d8]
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
        </div>

        {/* ==============================================
            CURRENT ROLE
        ============================================== */}

        <div className="mt-6">
          <p className="font-sans text-[14px] font-medium text-[#173e30]">
            Current role
          </p>

          <p className="mt-2 font-sans text-[16px] font-normal leading-[26px] text-[#827d73]">
            {MEMBERSHIP_ROLE_LABELS[member.role]
              ?? "Unknown role"}
          </p>
        </div>

        {/* ==============================================
            NEW ROLE SELECTION
        ============================================== */}

        <div className="mt-6">
          <MemberRoleSelect
            value={selectedRole}
            availableRoles={availableRoles}
            disabled={isBusy}
            onChange={handleRoleSelection}
          />
        </div>

        {/* ==============================================
            ROLE CHANGE SUMMARY
        ============================================== */}

        {selectedRole &&
          availableRoles.includes(selectedRole) && (
            <div
              className="
                mt-6 rounded-xl
                border border-[#e5d6bd]
                bg-[#f5eee3] p-4
              "
            >
              <p className="font-sans text-[14px] font-medium text-[#72552c]">
                Confirm role change
              </p>

              <div
                className="
                  mt-3 flex flex-wrap items-center
                  gap-2 font-sans text-[15px] font-normal
                "
              >
                <span className="text-[#827d73]">
                  {MEMBERSHIP_ROLE_LABELS[member.role]
                    ?? "Unknown role"}
                </span>

                <span
                  aria-hidden="true"
                  className="text-[#c49a55]"
                >
                  →
                </span>

                <span className="font-medium text-[#075037]">
                  {MEMBERSHIP_ROLE_LABELS[selectedRole]}
                </span>
              </div>

              <p className="mt-3 font-sans text-[13px] font-normal leading-5 text-[#72552c]">
                This change will update the member&apos;s
                permissions within the current organization.
              </p>
            </div>
          )}

        {/* ==============================================
            SELF ROLE CHANGE WARNING
        ============================================== */}

        {isCurrentUser && (
          <p
            className="
              mt-4 rounded-lg bg-[#f5eee3]
              p-3 font-sans text-[13px] font-normal leading-5 text-[#72552c]
            "
          >
            You are changing your own organization role.
            Your current workspace permissions may change.
          </p>
        )}

        {/* ==============================================
            ERROR FEEDBACK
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
              rounded-lg bg-[#075037]
              px-5 py-3 font-sans text-[15px] font-medium
              text-white transition-colors
              hover:bg-[#173e30]
              disabled:cursor-not-allowed
              disabled:opacity-50
            "
          >
            {isBusy
              ? "Updating role..."
              : "Confirm role change"}
          </button>
        </footer>
      </div>
    </dialog>
  );
}