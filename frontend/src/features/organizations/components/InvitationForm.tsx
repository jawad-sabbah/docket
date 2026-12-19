"use client";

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

  const [denied, setDenied] = useState(false);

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
  // HANDLE INVITATION SUBMISSION
  // =======================================================

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();

    // Prevent unauthorized or duplicate submissions.

    if (submissionLock.current || denied) {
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

      // Confirm the response belongs to this organization.

      if (
        result.organization_id !== organizationId ||
        result.status !== "pending"
      ) {
        setError(
          "Couldn’t confirm the invitation. Check pending invitations before retrying."
        );

        return;
      }

      // ===================================================
      // SUCCESS NOTIFICATION
      // ===================================================

      setSuccess(
        `Invitation sent to ${result.invited_email} as ${
          INVITATION_ROLE_LABELS[result.assigned_role]
        }.`
      );

      // Reset form after successful creation.

      setEmail("");
      setRole("");

    } catch (err) {
      // ===================================================
      // NETWORK ERRORS
      // ===================================================

      if (!(err instanceof ApiError)) {
        setError(
          "Connection interrupted. Check pending invitations before retrying."
        );

        return;
      }

      // ===================================================
      // AUTHORIZATION ERRORS
      // ===================================================

      if (err.status === 403) {
        setDenied(true);
        return;
      }

      // ===================================================
      // BACKEND VALIDATION ERRORS
      // ===================================================

      switch (err.code) {
        case "ACTIVE_ORGANIZATION_MEMBERSHIP_EXISTS":
          setEmailError(
            "This employee already belongs to this workspace."
          );
          break;

        case "PENDING_INVITATION_ALREADY_EXISTS":
          setEmailError(
            "This address already has a pending invitation."
          );
          break;

        case "INVALID_EMAIL_ADDRESS":
          setEmailError(
            "Enter a valid email address."
          );
          break;

        case "INVALID_INVITATION_ROLE":
          setRoleError(
            "Select a permitted role."
          );
          break;

        case "INVITATION_EMAIL_DELIVERY_FAILED":
          setError(
            "Invitation created, but delivery failed. Resend it from pending invitations."
          );

          // The invitation already exists in the database.

          setEmail("");
          setRole("");

          break;

        default:
          if (err.status === 422) {
            setError(
              "Check the employee email and organization role."
            );
          } else if (err.status === 429) {
            setError(
              "Too many requests. Please wait before trying again."
            );
          } else if (err.status === 401) {
            setError(
              "Please sign in again."
            );
          } else {
            setError(
              "Delivery couldn’t be confirmed. Check pending invitations before retrying."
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
  // BACKEND ACCESS DENIED
  // =======================================================

  if (denied) {
    return (
      <div
        role="alert"
        className="
          mt-6 rounded-xl
          border border-red-200
          bg-red-50 p-5
          text-sm text-red-700
        "
      >
        You don’t have permission to invite
        employees here.
      </div>
    );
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

      {/* Invitation form */}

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

        {/* Organization role */}

        <div>
          <label
            htmlFor="invite-role"
            className="
              text-sm font-semibold
              text-[#263E31]
            "
          >
            Organization role
          </label>

          <select
            id="invite-role"
            required
            disabled={busy}
            value={role}
            className={fieldClass}
            aria-invalid={Boolean(roleError)}
            aria-describedby={
              roleError
                ? "invite-role-error"
                : undefined
            }
            onChange={(event) => {
              const selectedRole = roles.find(
                (item) => item === event.target.value,
              );

              setRole(selectedRole ?? "");

              setRoleError("");

              clearFeedback();
            }}
          >
            <option value="">
              Select a role
            </option>

            {roles.map((item) => (
              <option
                key={item}
                value={item}
              >
                {INVITATION_ROLE_LABELS[item]}
              </option>
            ))}
          </select>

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

        {/* Send invitation button */}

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

      {/* Success notification */}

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

      {/* General error notification */}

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