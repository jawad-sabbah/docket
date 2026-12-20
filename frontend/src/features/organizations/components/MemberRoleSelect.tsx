"use client";

import { useId } from "react";

import {
  MEMBERSHIP_ROLE_LABELS,
  type AssignableMembershipRole,
} from "../types/membership.types";

// =========================================================
// COMPONENT PROPS
// =========================================================

interface MemberRoleSelectProps {
  value: AssignableMembershipRole | "";

  availableRoles: AssignableMembershipRole[];

  disabled?: boolean;

  onChange: (
    role: AssignableMembershipRole | "",
  ) => void;
}

// =========================================================
// MEMBER ROLE SELECT
// =========================================================

export default function MemberRoleSelect({
  value,
  availableRoles,
  disabled = false,
  onChange,
}: MemberRoleSelectProps) {
  const selectId = useId();

  // =======================================================
  // MAIN RENDER
  // =======================================================

  return (
    <div className="space-y-2">
      <label
        htmlFor={selectId}
        className="
          block text-sm font-semibold
          text-[#173e30]
        "
      >
        New organization role
      </label>

      <select
        id={selectId}
        value={
          value && availableRoles.includes(value)
            ? value
            : ""
        }
        disabled={
          disabled || availableRoles.length === 0
        }
        onChange={(event) => {
          const role = availableRoles.find(
            (item) => item === event.target.value,
          );

          onChange(role ?? "");
        }}
        className="
          w-full rounded-xl
          border border-[#ded8ce]
          bg-[#fcf7f0]
          px-4 py-3 text-sm
          text-[#173e30]
          outline-none transition-colors
          focus:border-[#075037]
          focus:ring-2 focus:ring-[#075037]/20
          disabled:cursor-not-allowed
          disabled:opacity-50
        "
      >
        <option value="" disabled>
          Select a new role
        </option>

        {availableRoles.map((role) => (
          <option key={role} value={role}>
            {MEMBERSHIP_ROLE_LABELS[role]}
          </option>
        ))}
      </select>

      {availableRoles.length === 0 && (
        <p className="text-xs text-[#827d73]">
          No role changes are currently available.
        </p>
      )}
    </div>
  );
}