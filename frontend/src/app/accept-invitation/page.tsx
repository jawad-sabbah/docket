import type { Metadata } from "next";

import InvitationEntry from "@/features/organizations/components/InvitationEntry";

// =========================================================
// PAGE METADATA
// =========================================================

export const metadata: Metadata = {
  title: "Accept Invitation | Docket",

  description:
    "Join your organization on Docket.",

  referrer: "no-referrer",

  robots: {
    index: false,
    follow: false,
  },
};

// =========================================================
// ACCEPT INVITATION PAGE
// =========================================================

export default function AcceptInvitationPage() {
  return <InvitationEntry />;
}