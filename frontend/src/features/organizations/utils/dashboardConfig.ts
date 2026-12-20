import type {
  MembershipRole,
} from "../types/membership.types";

interface WorkspaceFeature {
  title: string;
  description: string;
}

interface DashboardConfig {
  description: string;
  accent: string;
  features: WorkspaceFeature[];
}

const features = {
  upload: {
    title: "Document upload",
    description:
      "Upload invoices and business documents for processing.",
  },

  documents: {
    title: "Documents",
    description:
      "Access and organize authorized business documents.",
  },

  review: {
    title: "Invoice review",
    description:
      "Review and correct extracted invoice information.",
  },

  verify: {
    title: "Invoice verification",
    description:
      "Verify invoice data before completing processing.",
  },

  search: {
    title: "Document search",
    description:
      "Find documents and relevant business information.",
  },

  ai: {
    title: "AI assistant",
    description:
      "Ask questions about authorized workspace documents.",
  },

  reports: {
    title: "Business reports",
    description:
      "Explore invoice activity and business insights.",
  },
};

export const DASHBOARD_CONFIG: Record<
  MembershipRole,
  DashboardConfig
> = {
  owner: {
    description:
      "Manage your organization, employee access and business document workflows.",
    accent: "#075037",
    features: [
      features.reports,
      features.documents,
      features.review,
      features.verify,
      features.upload,
      features.search,
      features.ai,
    ],
  },

  administrator: {
    description:
      "Oversee organization members, documents and daily workspace operations.",
    accent: "#304633",
    features: [
      features.documents,
      features.review,
      features.verify,
      features.upload,
      features.reports,
      features.search,
      features.ai,
    ],
  },

  editor: {
    description:
      "Review, correct and verify your organization's business documents.",
    accent: "#53643b",
    features: [
      features.review,
      features.verify,
      features.upload,
      features.documents,
      features.reports,
      features.search,
      features.ai,
    ],
  },

  contributor: {
    description:
      "Submit documents and prepare them for your team's review.",
    accent: "#61734b",
    features: [
      features.upload,
      features.documents,
      features.search,
      features.ai,
    ],
  },

  viewer: {
    description:
      "Explore authorized documents and find the business information you need.",
    accent: "#425744",
    features: [
      features.search,
      features.documents,
      features.ai,
    ],
  },
};

export function getDashboardConfig(
  role: string,
): DashboardConfig | null {
  if (
    !Object.prototype.hasOwnProperty.call(
      DASHBOARD_CONFIG,
      role,
    )
  ) {
    return null;
  }

  return DASHBOARD_CONFIG[role as MembershipRole];
}