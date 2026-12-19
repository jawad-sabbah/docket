import type { Metadata } from "next";

import InvitationAcceptance from "@/features/organizations/components/InvitationAcceptance";

export const metadata: Metadata = {
  title: "Accept Invitation | Docket",
  description: "Join your organization on Docket.",
  referrer: "no-referrer",
  robots: {
    index: false,
    follow: false,
  },
};

export default function AcceptInvitationPage() {
  return <InvitationAcceptance />;
}