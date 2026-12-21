"use client";

import * as Select from "@radix-ui/react-select";

import {
  useId,
  useRef,
  useState,
  type FormEvent,
} from "react";

import Link from "next/link";

import {
  useAuth,
} from "@/features/authentication/providers/AuthProvider";

import { ApiError } from "@/lib/api/api-client";

import {
  createInvitation,
} from "../services/invitation.service";

import {
  INVITATION_ROLE_LABELS,
  type InvitationRole,
} from "../types/invitation.types";

// =========================================================
// COMPONENT PROPS
// =========================================================

interface InvitationFormProps {
  organizationId: string;

  onInvitationCreated: () => void;

  onAccessError: (
    err: unknown,
    operation: "write",
  ) => boolean;
}

// =========================================================
// AVAILABLE ORGANIZATION ROLES
// =========================================================

const roles = Object.keys(
  INVITATION_ROLE_LABELS,
) as InvitationRole[];

// =========================================================
// EMAIL ERROR TYPES
// =========================================================

type EmailErrorKind =
  | "required"
  | "invalid"
  | "self"
  | "existing"
  | "pending"
  | null;

// =========================================================
// FORM NOTIFICATION TYPES
// =========================================================

type NoticeKind =
  | "success"
  | "warning"
  | "error";

interface FormNotice {
  kind: NoticeKind;
  title: string;
  message: string;
}

// =========================================================
// EMAIL ERROR MESSAGES
// =========================================================

const EMAIL_ERROR_MESSAGES: Record<
  Exclude<EmailErrorKind, null>,
  string
> = {
  required:
    "Enter an employee email address.",

  invalid:
    "Enter a valid email address.",

  self:
    "This is your own account. You already belong to this workspace and cannot invite yourself.",

  existing:
    "This employee already has an active membership in this organization.",

  pending:
    "An invitation has already been sent to this email address.",
};

// =========================================================
// SHARED FIELD STYLING
// =========================================================

const fieldClass = `
  h-12 w-full rounded-xl
  border border-[#e5dfd4]
  bg-white px-4
  font-sans text-[16px] font-normal text-[#173e30]
  placeholder:text-[#a19b91]
  outline-none transition-all duration-200
  hover:border-[#c8bda9]
  focus:border-[#075037]
  focus:ring-4 focus:ring-[#075037]/10
  aria-invalid:border-red-400
  aria-invalid:focus:ring-red-100
  aria-invalid:border-red-400
  aria-invalid:bg-red-50/30
  aria-invalid:focus:ring-red-100
  disabled:cursor-not-allowed
  disabled:bg-[#f8f6f2]
  disabled:opacity-60
`;

// =========================================================
// EMPLOYEE INVITATION FORM
// =========================================================

export default function InvitationForm({
  organizationId,
  onInvitationCreated,
  onAccessError,
}: InvitationFormProps) {

  // =======================================================
  // AUTHENTICATED USER
  // =======================================================

  const { user } = useAuth();

  // =======================================================
  // ACCESSIBLE IDS
  // =======================================================

  const id = useId();

  const emailId = `${id}-email`;
  const roleId = `${id}-role`;

  const emailErrorId = `${id}-email-error`;
  const roleErrorId = `${id}-role-error`;

  // =======================================================
  // FORM STATES
  // =======================================================

  const [email, setEmail] = useState("");

  const [role, setRole] =
    useState<InvitationRole | "">("");

  const [emailErrorKind, setEmailErrorKind] =
    useState<EmailErrorKind>(null);

  const [roleError, setRoleError] = useState("");

  const [notice, setNotice] =
    useState<FormNotice | null>(null);

  const [busy, setBusy] = useState(false);

  // Prevent duplicate submissions.

  const submissionLock = useRef(false);

  // =======================================================
  // DERIVED EMAIL ERROR
  // =======================================================

  const emailError = emailErrorKind
    ? EMAIL_ERROR_MESSAGES[emailErrorKind]
    : "";

  // =======================================================
  // CLEAR FEEDBACK
  // =======================================================

  function clearFeedback() {
    setNotice(null);
  }

  // =======================================================
  // RESET FORM AFTER INVITATION CREATION
  // =======================================================

  function finishCreation() {
    setEmail("");
    setRole("");

    setEmailErrorKind(null);
    setRoleError("");

    // Refresh pending invitations.

    onInvitationCreated();
  }

  // =======================================================
  // SHOW NOTIFICATION
  // =======================================================

  function showNotice(
    kind: NoticeKind,
    title: string,
    message: string,
  ) {
    setNotice({
      kind,
      title,
      message,
    });
  }

  // =======================================================
  // HANDLE BACKEND ERRORS
  // =======================================================

  function handleApiError(err: ApiError) {

    // =====================================================
    // AUTHENTICATION AND ORGANIZATION ACCESS
    // =====================================================

    // InvitationManagement handles 401 and 403 responses.

    if (onAccessError(err, "write")) {
      return;
    }

    // =====================================================
    // ACTIVE ORGANIZATION MEMBERSHIP EXISTS
    // =====================================================

    switch (err.code) {

      case "ACTIVE_ORGANIZATION_MEMBERSHIP_EXISTS":

        setEmailErrorKind("existing");
        return;

      // ===================================================
      // PENDING INVITATION ALREADY EXISTS
      // ===================================================

      case "PENDING_INVITATION_ALREADY_EXISTS":

        setEmailErrorKind("pending");
        return;

      // ===================================================
      // INVALID EMAIL
      // ===================================================

      case "INVALID_EMAIL_ADDRESS":

        setEmailErrorKind("invalid");
        return;

      // ===================================================
      // INVALID INVITATION ROLE
      // ===================================================

      case "INVALID_INVITATION_ROLE":

        setRoleError(
          "This organization role is not permitted. Select another role.",
        );
        return;

      // ===================================================
      // INVITATION CREATED BUT EMAIL DELIVERY FAILED
      // ===================================================

      case "INVITATION_EMAIL_DELIVERY_FAILED":

        showNotice(
          "warning",
          "Invitation created, but email delivery failed",
          "The invitation is already saved in your organization. Do not create another invitation. Find it in pending invitations and use Resend when email delivery is available.",
        );

        // The invitation already exists in the database.
        // Refresh the list and reset the form.

        finishCreation();
        return;

      // ===================================================
      // EMAIL DELIVERY FAILED
      // ===================================================

      case "EMAIL_DELIVERY_FAILED":

        showNotice(
          "warning",
          "Email delivery could not be completed",
          "Check pending invitations before retrying. If the invitation appears there, use Resend instead of creating another one.",
        );

        onInvitationCreated();
        return;
    }

    // =====================================================
    // HTTP STATUS ERRORS
    // =====================================================

    // Rate limiting.

    if (err.status === 429) {

      const seconds = err.retryAfterSeconds;

      showNotice(
        "warning",
        "Too many requests",
        seconds !== undefined && seconds > 0
          ? `Please wait ${seconds} seconds before trying again.`
          : "Please wait a moment before trying again.",
      );

      return;
    }

    // Conflict.

    if (err.status === 409) {
      showNotice(
        "warning",
        "Invitation conflict",
        err.message ||
          "The invitation conflicts with the current organization state. Refresh pending invitations before retrying.",
      );

      return;
    }

    // Validation.

    if (err.status === 422) {

      const validationFields =
        err.details?.map((issue) =>
          String(issue.loc?.at(-1) ?? ""),
        ) ?? [];

      if (validationFields.includes("invited_email")) {
        setEmailErrorKind("invalid");
        return;
      }

      if (validationFields.includes("assigned_role")) {
        setRoleError(
          "Select a valid organization role.",
        );
        return;
      }

      showNotice(
        "error",
        "Check your invitation details",
        "The employee email or selected organization role is invalid.",
      );

      return;
    }

    // Bad request.

    if (err.status === 400) {
      showNotice(
        "error",
        "Invalid invitation request",
        err.message ||
          "Check the invitation details and try again.",
      );

      return;
    }

    // Not found.

    if (err.status === 404) {
      showNotice(
        "error",
        "Organization resource unavailable",
        "The requested organization or invitation resource could not be found. Refresh the page and try again.",
      );

      return;
    }

    // Service unavailable and server errors.

    if (err.status >= 500) {
      showNotice(
        "error",
        "Docket service temporarily unavailable",
        "We couldn't confirm the invitation operation. Check pending invitations before retrying to avoid creating a duplicate.",
      );

      return;
    }

    // Unexpected API response.

    showNotice(
      "error",
      "Unable to send invitation",
      err.message ||
        "Something went wrong. Please try again.",
    );
  }

  // =======================================================
  // HANDLE INVITATION SUBMISSION
  // =======================================================

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();

    if (submissionLock.current) {
      return;
    }

    clearFeedback();

    setEmailErrorKind(null);
    setRoleError("");

    // =====================================================
    // VALIDATE EMAIL
    // =====================================================

    const address = email.trim();

    const normalizedAddress =
      address.toLowerCase();

    const currentUserEmail =
      user?.email?.trim().toLowerCase();

    let nextEmailError: EmailErrorKind = null;

    if (!address) {
      nextEmailError = "required";

    } else if (
      address.length > 255 ||
      !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(address)
    ) {
      nextEmailError = "invalid";

    } else if (
      currentUserEmail &&
      normalizedAddress === currentUserEmail
    ) {
      nextEmailError = "self";
    }

    setEmailErrorKind(nextEmailError);

    // =====================================================
    // VALIDATE ROLE
    // =====================================================

    const selectedRole = role;

    const invalidRole =
      !selectedRole ||
      !roles.includes(selectedRole);

    if (invalidRole) {
      setRoleError(
        "Select an organization role.",
      );
    }

    // Stop if validation fails.

    if (nextEmailError || invalidRole) {
      return;
    }

    // TypeScript now knows the role is selected.

    if (!selectedRole) {
      return;
    }

    // =====================================================
    // START SUBMISSION
    // =====================================================

    submissionLock.current = true;
    setBusy(true);

    try {

      // ===================================================
      // CREATE INVITATION — DOC-26
      // ===================================================

      const result = await createInvitation(
        organizationId,
        {
          invited_email: address,
          assigned_role: selectedRole,
        },
      );

      // ===================================================
      // VALIDATE RESPONSE
      // ===================================================

      if (
        result.organization_id !== organizationId
      ) {
        showNotice(
          "error",
          "Unexpected invitation response",
          "The server returned an unexpected organization identifier. Check pending invitations before trying again.",
        );

        onInvitationCreated();
        return;
      }

      if (
        result.status !== "pending" ||
        result.assigned_role !== selectedRole
      ) {
        showNotice(
          "warning",
          "Invitation status requires verification",
          "The server returned an unexpected invitation status. Refresh pending invitations before retrying.",
        );

        onInvitationCreated();
        return;
      }

      // ===================================================
      // SUCCESS
      // ===================================================

      showNotice(
        "success",
        "Invitation sent successfully",
        `An invitation was sent to ${result.invited_email} with the role ${INVITATION_ROLE_LABELS[result.assigned_role]}.`,
      );

      finishCreation();

    } catch (err) {

      // ===================================================
      // NETWORK AND UNEXPECTED ERRORS
      // ===================================================

      if (!(err instanceof ApiError)) {
        showNotice(
          "error",
          "Connection interrupted",
          "We couldn't confirm whether the invitation was created. Check pending invitations before retrying.",
        );

        return;
      }

      // ===================================================
      // HANDLE API ERRORS
      // ===================================================

      handleApiError(err);

    } finally {

      // ===================================================
      // RELEASE SUBMISSION LOCK
      // ===================================================

      submissionLock.current = false;
      setBusy(false);
    }
  }

  // =======================================================
  // NOTIFICATION STYLING
  // =======================================================

  const noticeStyles = {
    success: {
      container:
        "border-[#d4dfd1] bg-[#e8eee4]",
      icon: "text-[#075037]",
      title: "text-[#075037]",
      message: "text-[#52644b]",
    },

    warning: {
      container:
        "border-[#e5d6bd] bg-[#f5eee3]",
      icon: "text-[#92703c]",
      title: "text-[#72552c]",
      message: "text-[#72552c]",
    },

    error: {
      container:
        "border-red-200 bg-red-50",
      icon: "text-red-700",
      title: "text-red-800",
      message: "text-red-700",
    },
  };

  // =======================================================
  // MAIN RENDER
  // =======================================================

  return (
    <section
      aria-labelledby={`${id}-title`}
      className="
        mt-6 overflow-hidden
        rounded-2xl border border-[#e8e1d6]
        bg-white shadow-sm
      "
    >
      <div className="p-5 sm:p-7">

        {/* ================================================
            SECTION HEADER
        ================================================ */}

        <div className="flex items-center gap-4">

          <div
            className="
              flex h-12 w-12 shrink-0
              items-center justify-center
              rounded-xl bg-[#e8eee4]
              text-[#075037]
            "
          >
            <svg
              width="23"
              height="23"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.7"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
              <circle cx="9" cy="7" r="4" />
              <path d="M19 8v6" />
              <path d="M22 11h-6" />
            </svg>
          </div>

          <div className="min-w-0 flex-1">

            <div className="flex flex-wrap items-center gap-2">

              <h2
                id={`${id}-title`}
                className="
                  font-sans text-[22px] font-semibold leading-[1.3] tracking-tight text-[#173e30]
                "
              >
                Invite your team
              </h2>

              <span
                className="
                  rounded-full bg-[#e8eee4]
                  px-2.5 py-1
                  font-sans text-[14px] font-medium normal-case
                  text-[#075037]
                "
              >
                Team access
              </span>

            </div>

            <p className="mt-1.5 font-sans text-[16px] font-normal leading-[26px] text-[#827d73]">
              Give your colleagues access to your Docket workspace.
            </p>

          </div>
        </div>

        {/* ================================================
            DIVIDER
        ================================================ */}

        <div className="my-6 border-t border-[#eee8de]" />

        {/* ================================================
            INVITATION FORM
        ================================================ */}

        <form
          onSubmit={handleSubmit}
          noValidate
          aria-busy={busy}
          className="
            grid grid-cols-1 gap-5
            sm:grid-cols-2
            lg:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)_auto]
            lg:items-start
          "
        >

          {/* ==============================================
              EMPLOYEE EMAIL
          ============================================== */}

          <div className="min-w-0">

            <label
              htmlFor={emailId}
              className="
                mb-2 block font-sans text-[14px] font-medium text-[#263e31]
              "
            >
              Employee email address
            </label>

            <div className="relative">

              <svg
                className="
                  pointer-events-none absolute
                  left-4 top-1/2 -translate-y-1/2
                  text-[#8b9286]
                "
                width="18"
                height="18"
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
              </svg>

              <input
                id={emailId}
                name="email"
                type="email"
                autoComplete="email"
                required
                maxLength={255}
                disabled={busy}
                placeholder="name@company.com"
                value={email}
                className={`${fieldClass} pl-11`}
                aria-invalid={Boolean(emailError)}
                aria-describedby={
                  emailError
                    ? emailErrorId
                    : undefined
                }
                onChange={(event) => {
                  setEmail(event.target.value);
                  setEmailErrorKind(null);
                  clearFeedback();
                }}
              />

            </div>

            {/* EMAIL ERROR */}

            {emailError && (
              <div
                id={emailErrorId}
                role="alert"
                className={`
                  mt-2 flex items-start gap-2
                  rounded-lg border px-3 py-2.5
                  ${
                    emailErrorKind === "self" ||
                    emailErrorKind === "existing" ||
                    emailErrorKind === "pending"
                      ? "border-[#e5d6bd] bg-[#f5eee3] text-[#72552c]"
                      : "border-red-200 bg-red-50 text-red-700"
                  }
                `}
              >

                <svg
                  className="mt-0.5 shrink-0"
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
                  <circle cx="12" cy="12" r="10" />
                  <path d="M12 8v4" />
                  <path d="M12 16h.01" />
                </svg>

                <div className="min-w-0">

                  <p className="font-sans text-[13px] font-normal leading-5">
                    {emailError}
                  </p>

                  {emailErrorKind === "existing" && (
                    <Link
                      href="/dashboard/members"
                      className="
                        mt-2 inline-flex
                        font-sans text-[15px] font-medium
                        underline underline-offset-2
                        hover:opacity-75
                      "
                    >
                      View organization members →
                    </Link>
                  )}

                  {emailErrorKind === "pending" && (
                    <Link
                      href="/dashboard#workspace-management"
                      className="
                        mt-2 inline-flex
                        font-sans text-[15px] font-medium
                        underline underline-offset-2
                        hover:opacity-75
                      "
                    >
                      View pending invitations →
                    </Link>
                  )}

                </div>
              </div>
            )}

          </div>

          {/* ==============================================
              ORGANIZATION ROLE
          ============================================== */}

          <div className="min-w-0">

            <label
              htmlFor={roleId}
              className="
                mb-2 block font-sans text-[14px] font-medium text-[#263e31]
              "
            >
              Organization role
            </label>

            <Select.Root
              value={role}
              disabled={busy}
              required
              onValueChange={(value) => {
                setRole(
                  roles.find(
                    (item) => item === value,
                  ) ?? "",
                );

                setRoleError("");
                clearFeedback();
              }}
            >

              <Select.Trigger
                id={roleId}
                aria-invalid={Boolean(roleError)}
                aria-describedby={
                  roleError
                    ? roleErrorId
                    : undefined
                }
                className={`
                  ${fieldClass}
                  group flex items-center
                  justify-between gap-3
                  text-left
                  data-[placeholder]:text-[#a19b91]
                  data-[state=open]:border-[#075037]
                  data-[state=open]:ring-4
                  data-[state=open]:ring-[#075037]/10
                `}
              >

                <span className="flex min-w-0 items-center gap-3">

                  <svg
                    className="shrink-0 text-[#8b9286]"
                    width="18"
                    height="18"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.7"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z" />
                    <path d="m9 12 2 2 4-4" />
                  </svg>

                  <Select.Value placeholder="Select a role" />

                </span>

                <Select.Icon asChild>
                  <svg
                    width="18"
                    height="18"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.8"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    className="
                      shrink-0 text-[#827d73]
                      transition-transform duration-200
                      group-data-[state=open]:rotate-180
                    "
                    aria-hidden="true"
                  >
                    <path d="m6 9 6 6 6-6" />
                  </svg>
                </Select.Icon>

              </Select.Trigger>

              <Select.Portal>
                <Select.Content
                  position="popper"
                  sideOffset={6}
                  collisionPadding={12}
                  className="
                    z-50 max-h-[var(--radix-select-content-available-height)]
                    w-[var(--radix-select-trigger-width)]
                    overflow-hidden rounded-2xl
                    border border-[#e6ddd1]
                    bg-white
                    shadow-[0_12px_32px_rgba(23,62,48,0.14)]
                  "
                >

                  <Select.Viewport className="p-1.5">

                    {roles.map((item) => (
                      <Select.Item
                        key={item}
                        value={item}
                        className="
                          flex min-h-12 cursor-pointer
                          select-none items-center
                          justify-between gap-2
                          rounded-xl px-3 py-2
                          font-sans text-[16px] font-normal text-[#263e31]
                          outline-none
                          data-[highlighted]:bg-[#faf3e7]
                          data-[state=checked]:bg-[#e8eee4]
                          data-[state=checked]:font-medium
                        "
                      >

                        <Select.ItemText>
                          {INVITATION_ROLE_LABELS[item]}
                        </Select.ItemText>

                        <Select.ItemIndicator>
                          <span className="font-bold text-[#075037]">
                            ✓
                          </span>
                        </Select.ItemIndicator>

                      </Select.Item>
                    ))}

                  </Select.Viewport>

                </Select.Content>
              </Select.Portal>

            </Select.Root>

            {roleError && (
              <div
                id={roleErrorId}
                role="alert"
                className="
                  mt-2 flex items-start gap-2
                  rounded-lg border border-red-200
                  bg-red-50 px-3 py-2.5
                  text-red-700
                "
              >
                <svg
                  className="mt-0.5 shrink-0"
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
                  <circle cx="12" cy="12" r="10" />
                  <path d="M12 8v4" />
                  <path d="M12 16h.01" />
                </svg>

                <div className="min-w-0">
                  <p className="font-sans text-[13px] font-normal leading-5">
                    {roleError}
                  </p>
                </div>
              </div>
            )}

          </div>

          {/* ==============================================
              SEND INVITATION
          ============================================== */}

          <button
            type="submit"
            disabled={busy}
            aria-busy={busy}
            className="
              flex h-12 w-full
              items-center justify-center gap-2
              rounded-xl bg-[#075037]
              px-6 font-sans text-[15px] font-medium
              text-white shadow-sm
              transition-all duration-200
              hover:-translate-y-0.5
              hover:bg-[#173e30]
              hover:shadow-md
              focus-visible:outline-2
              focus-visible:outline-offset-2
              focus-visible:outline-[#075037]
              disabled:cursor-not-allowed
              disabled:opacity-60
              disabled:hover:translate-y-0
              disabled:hover:shadow-sm
              sm:col-span-2
              lg:col-span-1
            "
          >

            {busy ? (
              <span
                aria-hidden="true"
                className="
                  h-4 w-4 animate-spin
                  rounded-full border-2
                  border-white border-t-transparent
                  motion-reduce:animate-none
                "
              />
            ) : (
              <svg
                width="17"
                height="17"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <path d="m22 2-7 20-4-9-9-4Z" />
                <path d="M22 2 11 13" />
              </svg>
            )}

            <span>
              {busy ? "Sending..." : "Send invitation"}
            </span>

          </button>

        </form>

        {/* ================================================
            HELPER INFORMATION
        ================================================ */}

        <div
          className="
            mt-5 flex items-start gap-2
            rounded-xl bg-[#f8f6f1]
            px-4 py-3
          "
        >
          <svg
            className="mt-0.5 shrink-0 text-[#8b9286]"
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
            <circle cx="12" cy="12" r="10" />
            <path d="M12 16v-4" />
            <path d="M12 8h.01" />
          </svg>

          <p className="font-sans text-[13px] font-normal leading-5 text-[#5f6b66]">
            Employees will receive an email invitation
            to join this organization with the role
            assigned above.
          </p>
        </div>

        {/* ================================================
            SUCCESS / WARNING / ERROR NOTIFICATIONS
        ================================================ */}

        {notice && (
          <div
            role={notice.kind === "success" ? "status" : "alert"}
            aria-live="polite"
            className={`
              mt-5 flex items-start gap-3
              rounded-xl border px-4 py-4
              ${noticeStyles[notice.kind].container}
            `}
          >

            <svg
              className={`
                mt-0.5 shrink-0
                ${noticeStyles[notice.kind].icon}
              `}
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

              <p
                className={`
                  font-sans text-[14px] font-medium
                  ${noticeStyles[notice.kind].title}
                `}
              >
                {notice.title}
              </p>

              <p
                className={`
                  mt-1 font-sans text-[13px] font-normal leading-5
                  ${noticeStyles[notice.kind].message}
                `}
              >
                {notice.message}
              </p>

            </div>

            <button
              type="button"
              aria-label="Dismiss notification"
              onClick={() => setNotice(null)}
              className="
                shrink-0 rounded-md p-1
                text-[#827d73]
                hover:bg-black/5
              "
            >
              ×
            </button>

          </div>
        )}

      </div>
    </section>
  );
}
