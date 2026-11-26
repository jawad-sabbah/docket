"use client";

import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import type {
  CreateOrganizationResponse,
} from "../types/organization.types";

// =========================================================
// ORGANIZATION TYPES
// =========================================================

export type Organization = CreateOrganizationResponse;

interface OrganizationContextValue {
  organization: Organization | null;

  isOrganizationLoading: boolean;

  setOrganization: (organization: Organization) => void;

  clearOrganization: () => void;
}

// =========================================================
// ORGANIZATION CONTEXT
// =========================================================

const OrganizationContext = createContext<
  OrganizationContextValue | undefined
>(undefined);

// =========================================================
// PROVIDER PROPS
// =========================================================

interface OrganizationProviderProps {
  children: ReactNode;
}

// =========================================================
// ORGANIZATION PROVIDER
// =========================================================

export function OrganizationProvider({
  children,
}: OrganizationProviderProps) {
  const [organization, setOrganizationState] =
    useState<Organization | null>(null);

  const [isOrganizationLoading] = useState(false);

  // =======================================================
  // SET ACTIVE ORGANIZATION
  // =======================================================

  const setOrganization = useCallback(
    (newOrganization: Organization) => {
      setOrganizationState(newOrganization);
    },
    [],
  );

  // =======================================================
  // CLEAR ACTIVE ORGANIZATION
  // =======================================================

  const clearOrganization = useCallback(() => {
    setOrganizationState(null);
  }, []);

  // =======================================================
  // CONTEXT VALUE
  // =======================================================

  const value = useMemo<OrganizationContextValue>(
    () => ({
      organization,
      isOrganizationLoading,
      setOrganization,
      clearOrganization,
    }),
    [
      organization,
      isOrganizationLoading,
      setOrganization,
      clearOrganization,
    ],
  );

  return (
    <OrganizationContext.Provider value={value}>
      {children}
    </OrganizationContext.Provider>
  );
}

// =========================================================
// USE ORGANIZATION HOOK
// =========================================================

export function useOrganization(): OrganizationContextValue {
  const context = useContext(OrganizationContext);

  if (!context) {
    throw new Error(
      "useOrganization must be used inside an OrganizationProvider.",
    );
  }

  return context;
}
