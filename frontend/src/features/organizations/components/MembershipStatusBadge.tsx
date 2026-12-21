import {
  MEMBERSHIP_STATUS_LABELS,
} from "../types/membership.types";

// =========================================================
// COMPONENT PROPS
// =========================================================

interface MembershipStatusBadgeProps {
  status: string;
}

// =========================================================
// MEMBERSHIP STATUS BADGE
// =========================================================

export default function MembershipStatusBadge({
  status,
}: MembershipStatusBadgeProps) {
  const isActive = status === "active";
  const isInactive = status === "inactive";

  const label = isActive
    ? MEMBERSHIP_STATUS_LABELS.active
    : isInactive
      ? MEMBERSHIP_STATUS_LABELS.inactive
      : status === "revoked"
        ? "Revoked"
        : "Unknown status";

  return (
    <span
      className={`
        inline-flex items-center gap-2
        rounded-full px-3 py-1
        font-sans text-[14px] font-medium
        ${
          isActive
            ? "bg-[#e8f3ec] text-[#075037]"
            : "bg-[#f3efea] text-[#827d73]"
        }
      `}
    >
      <span
        aria-hidden="true"
        className={`
          h-2 w-2 rounded-full
          ${
            isActive
              ? "bg-[#218553]"
              : "bg-[#a39d93]"
          }
        `}
      />

      {label}
    </span>
  );
}