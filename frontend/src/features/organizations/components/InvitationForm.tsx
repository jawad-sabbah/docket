"use client";

import * as Select from "@radix-ui/react-select";

import {
  useRef,
  useState,
  type FormEvent,
} from "react";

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
// SHARED INPUT STYLING
// =========================================================

const fieldClass = `
  mt-2 h-12 w-full
  rounded-xl
  border border-[#DDD6CB]
  bg-white px-3
  text-base font-normal
  focus:outline-2
  focus:outline-[#304633]
  aria-invalid:border-red-600
  disabled:cursor-not-allowed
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
  // FORM STATES
  // =======================================================

  const [email, setEmail] = useState("");

  const [role, setRole] =
    useState<InvitationRole | "">("");

  const [emailError, setEmailError] = useState("");

  const [roleError, setRoleError] = useState("");

  const [error, setError] = useState("");

  const [success, setSuccess] = useState("");

  const [busy, setBusy] = useState(false);

  // Prevent duplicate submission before React re-renders.

  const submissionLock = useRef(false);

  // =======================================================
  // CLEAR FORM FEEDBACK
  // =======================================================

  function clearFeedback() {
    setSuccess("");
    setError("");
  }

  // =======================================================
  // RESET FORM AND REFRESH PENDING INVITATIONS
  // =======================================================

  function finishCreation() {
    // Reset the invitation form.

    setEmail("");
    setRole("");

    // Notify InvitationManagement to refresh the list.

    onInvitationCreated();
  }

  // =======================================================
  // HANDLE INVITATION SUBMISSION
  // =======================================================

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();

    // Prevent duplicate submissions.

    if (submissionLock.current) {
      return;
    }

    clearFeedback();

    // =====================================================
    // VALIDATE EMPLOYEE EMAIL
    // =====================================================

    const address = email.trim();

    const invalidEmail = !address
      ? "Enter an employee email address."
      : address.length > 255 ||
          !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(address)
        ? "Enter a valid email address."
        : "";

    setEmailError(invalidEmail);

    // =====================================================
    // VALIDATE ORGANIZATION ROLE
    // =====================================================

    setRoleError(
      role ? "" : "Select an organization role.",
    );

    // Stop submission when validation fails.

    if (
      invalidEmail ||
      !role ||
      !roles.includes(role)
    ) {
      return;
    }

    // =====================================================
    // START SUBMISSION
    // =====================================================

    submissionLock.current = true;

    setBusy(true);

    try {
      // Call the existing DOC-26 invitation service.

      const result = await createInvitation(
        organizationId,
        {
          invited_email: address,
          assigned_role: role,
        },
      );

      // ===================================================
      // VALIDATE API RESPONSE
      // ===================================================

      if (
        result.organization_id !== organizationId ||
        result.status !== "pending"
      ) {
        setError(
          "Couldn’t confirm the invitation. Check pending invitations before retrying.",
        );

        return;
      }

      // ===================================================
      // SUCCESS NOTIFICATION
      // ===================================================

      setSuccess(
        `Invitation sent to ${result.invited_email} as ${
          INVITATION_ROLE_LABELS[result.assigned_role]
        }.`,
      );

      // Reset the form and refresh pending invitations.

      finishCreation();

    } catch (err) {
      // ===================================================
      // NETWORK ERRORS
      // ===================================================

      if (!(err instanceof ApiError)) {
        setError(
          "Connection interrupted. Check pending invitations before retrying.",
        );

        return;
      }

      // ===================================================
      // AUTHENTICATION AND AUTHORIZATION ERRORS
      // ===================================================

      // InvitationManagement handles 401 and 403 errors.

      if (onAccessError(err, "write")) {
        return;
      }

      // ===================================================
      // BACKEND VALIDATION ERRORS
      // ===================================================

      switch (err.code) {
        case "ACTIVE_ORGANIZATION_MEMBERSHIP_EXISTS":
          setEmailError(
            "This employee already belongs to this workspace.",
          );
          break;

        case "PENDING_INVITATION_ALREADY_EXISTS":
          setEmailError(
            "This address already has a pending invitation.",
          );
          break;

        case "INVALID_EMAIL_ADDRESS":
          setEmailError(
            "Enter a valid email address.",
          );
          break;

        case "INVALID_INVITATION_ROLE":
          setRoleError(
            "Select a permitted role.",
          );
          break;

        case "INVITATION_EMAIL_DELIVERY_FAILED":
          setError(
            "Invitation created, but delivery failed. You can find it in pending invitations.",
          );

          // The invitation already exists in the database.
          // Refresh the list even though delivery failed.

          finishCreation();

          break;

        default:
          if (err.status === 422) {
            setError(
              "Check the employee email and organization role.",
            );
          } else if (err.status === 429) {
            setError(
              "Too many requests. Please wait before trying again.",
            );
          } else {
            setError(
              "Delivery couldn’t be confirmed. Check pending invitations before retrying.",
            );
          }
      }

    } finally {
      // ===================================================
      // RELEASE SUBMISSION LOCK
      // ===================================================

      submissionLock.current = false;

      setBusy(false);
    }
  }

  // =======================================================
  // MAIN RENDER
  // =======================================================

  return (
    <section
      aria-labelledby="invite-title"
      className="
        mt-6 rounded-2xl
        border border-[#EEE4D8]
        bg-white
        p-6 sm:p-8
      "
    >
      {/* Section heading */}

      <h2
        id="invite-title"
        className="
          font-serif text-2xl
          font-bold text-[#173E30]
        "
      >
        Invite an employee
      </h2>

      <p
        className="
          mt-2 text-sm
          text-[#69645E]
        "
      >
        Send an email invitation to join this workspace.
      </p>

      {/* ==================================================
          INVITATION FORM
      ================================================== */}

      <form
        onSubmit={handleSubmit}
        noValidate
        aria-busy={busy}
        className="
          mt-6 grid
          items-start gap-5
          lg:grid-cols-[1fr_1fr_auto]
        "
      >
        {/* Employee email */}

        <div>
          <label
            htmlFor="invite-email"
            className="
              text-sm font-semibold
              text-[#263E31]
            "
          >
            Employee email
          </label>

          <input
            id="invite-email"
            type="email"
            required
            maxLength={255}
            disabled={busy}
            placeholder="employee@example.com"
            value={email}
            className={fieldClass}
            aria-invalid={Boolean(emailError)}
            aria-describedby={
              emailError
                ? "invite-email-error"
                : undefined
            }
            onChange={(event) => {
              setEmail(event.target.value);
              setEmailError("");
              clearFeedback();
            }}
          />

          {/* Email validation error */}

          {emailError && (
            <p
              id="invite-email-error"
              role="alert"
              className="mt-2 text-sm text-red-700"
            >
              {emailError}
            </p>
          )}
        </div>

        {/* =================================================
            ORGANIZATION ROLE
        ================================================= */}

        <div className="min-w-0">
          <label
            htmlFor="invite-role"
            className="text-sm font-semibold text-[#263e31]"
          >
            Organization role
          </label>

          <Select.Root
            value={role}
            disabled={busy}
            required
            onValueChange={(value) => {
              setRole(
                roles.find((item) => item === value) ?? "",
              );

              setRoleError("");
              clearFeedback();
            }}
          >
            {/* Dropdown trigger */}

            <Select.Trigger
              id="invite-role"
              aria-invalid={!!roleError}
              aria-describedby={
                roleError
                  ? "invite-role-error"
                  : undefined
              }
              className={`
                ${fieldClass}
                group
                flex
                items-center
                justify-between
                gap-2
                text-left
                text-[#173e30]
                data-[placeholder]:text-[#746e65]
                data-[state=open]:border-[#304633]
                data-[state=open]:ring-4
                data-[state=open]:ring-[#304633]/10
                disabled:opacity-60
              `}
            >
              <Select.Value placeholder="Select a role" />

              {/* Animated dropdown arrow */}

              <Select.Icon asChild>
                <svg
                  width="18"
                  height="18"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  className="
                    shrink-0
                    transition-transform
                    duration-200
                    group-data-[state=open]:rotate-180
                  "
                >
                  <path d="m6 9 6 6 6-6" />
                </svg>
              </Select.Icon>
            </Select.Trigger>

            {/* Dropdown menu */}

            <Select.Portal>
              <Select.Content
                position="popper"
                sideOffset={6}
                collisionPadding={12}
                className="
                  z-50
                  max-h-[var(--radix-select-content-available-height)]
                  w-[var(--radix-select-trigger-width)]
                  overflow-hidden
                  rounded-2xl
                  border
                  border-[#e6ddd1]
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
                        flex
                        min-h-11
                        cursor-pointer
                        select-none
                        items-center
                        justify-between
                        gap-2
                        rounded-xl
                        px-3
                        py-2
                        text-[15px]
                        text-[#263e31]
                        outline-none
                        data-[highlighted]:bg-[#faf3e7]
                        data-[highlighted]:ring-1
                        data-[highlighted]:ring-inset
                        data-[highlighted]:ring-[#c49a55]
                        data-[state=checked]:bg-[#e8f3ec]
                        data-[state=checked]:font-semibold
                      "
                    >
                      {/* Role name */}

                      <Select.ItemText>
                        {INVITATION_ROLE_LABELS[item]}
                      </Select.ItemText>

                      {/* Selected role indicator */}

                      <Select.ItemIndicator
                        className="text-[#075037]"
                      >
                        ✓
                      </Select.ItemIndicator>
                    </Select.Item>
                  ))}
                </Select.Viewport>
              </Select.Content>
            </Select.Portal>
          </Select.Root>

          {/* Role validation error */}

          {roleError && (
            <p
              id="invite-role-error"
              role="alert"
              className="mt-2 text-sm text-red-700"
            >
              {roleError}
            </p>
          )}
        </div>

        {/* =================================================
            SEND INVITATION BUTTON
        ================================================= */}

        <button
          type="submit"
          disabled={busy}
          aria-busy={busy}
          className="
            flex h-12
            items-center justify-center
            gap-2 rounded-xl
            bg-[#304633]
            px-6 text-white
            transition-colors
            hover:bg-[#24392A]
            disabled:cursor-not-allowed
            disabled:opacity-60
            lg:mt-8
          "
        >
          {/* Loading indicator */}

          {busy && (
            <span
              aria-hidden="true"
              className="
                h-4 w-4 animate-spin
                rounded-full
                border-2 border-white
                border-t-transparent
              "
            />
          )}

          <span className="font-semibold">
            {busy
              ? "Sending..."
              : "Send invitation"}
          </span>
        </button>
      </form>

      {/* ==================================================
          SUCCESS NOTIFICATION
      ================================================== */}

      {success && (
        <p
          role="status"
          aria-live="polite"
          className="
            mt-5 break-words
            rounded-xl
            border border-green-200
            bg-green-50
            px-4 py-3
            text-sm font-medium
            text-[#075037]
          "
        >
          {success}
        </p>
      )}

      {/* ==================================================
          GENERAL ERROR NOTIFICATION
      ================================================== */}

      {error && (
        <p
          role="alert"
          className="
            mt-5 rounded-xl
            border border-red-200
            bg-red-50
            px-4 py-3
            text-sm text-red-700
          "
        >
          {error}
        </p>
      )}
    </section>
  );
}