"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import { useAuth } from "@/features/authentication/providers/AuthProvider";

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

interface OrganizationProviderProps {
  children: ReactNode;
}

// =========================================================
// STORAGE CONFIGURATION
// =========================================================

const ORGANIZATION_STORAGE_KEY = "docket_active_organization";

// =========================================================
// VALIDATE STORED ORGANIZATION
// =========================================================

function isValidOrganization(
  value: unknown,
): value is Organization {
  if (
    typeof value !== "object" ||
    value === null
  ) {
    return false;
  }

  const organization = value as Record<string, unknown>;

  return (
    typeof organization.id === "string" &&
    organization.id.length > 0 &&
    typeof organization.name === "string" &&
    organization.name.length > 0 &&
    typeof organization.slug === "string" &&
    organization.slug.length > 0 &&
    typeof organization.status === "string" &&
    typeof organization.role === "string"
  );
}

// =========================================================
// ORGANIZATION CONTEXT
// =========================================================

const OrganizationContext = createContext<
  OrganizationContextValue | undefined
>(undefined);

// =========================================================
// ORGANIZATION PROVIDER
// =========================================================

export function OrganizationProvider({
  children,
}: OrganizationProviderProps) {
  const { status } = useAuth();

  const [storedOrganization, setStoredOrganization] =
    useState<Organization | null>(null);

  const [isStorageReady, setIsStorageReady] = useState(false);

  // =======================================================
  // RESTORE ORGANIZATION AFTER REFRESH
  // =======================================================

  useEffect(() => {
    let isActive = true;

    async function restoreOrganization() {
      // Defer state updates until after the effect starts.
      await Promise.resolve();

      if (!isActive) return;

      try {
        const storedValue = window.sessionStorage.getItem(
          ORGANIZATION_STORAGE_KEY,
        );

        if (!storedValue) {
          return;
        }

        const parsedValue: unknown = JSON.parse(storedValue);

        if (isValidOrganization(parsedValue)) {
          setStoredOrganization(parsedValue);
        } else {
          window.sessionStorage.removeItem(
            ORGANIZATION_STORAGE_KEY,
          );
        }
      } catch {
        // Remove corrupted or inaccessible stored data.
        try {
          window.sessionStorage.removeItem(
            ORGANIZATION_STORAGE_KEY,
          );
        } catch {
          // Storage may be unavailable in restricted browsers.
        }
      } finally {
        if (isActive) {
          setIsStorageReady(true);
        }
      }
    }

    void restoreOrganization();

    return () => {
      isActive = false;
    };
  }, []);

  // =======================================================
  // CLEAR ORGANIZATION AFTER LOGOUT
  // =======================================================

  useEffect(() => {
    if (status !== "unauthenticated") return;

    try {
      window.sessionStorage.removeItem(
        ORGANIZATION_STORAGE_KEY,
      );
    } catch {
      // Storage may be unavailable.
    }
  }, [status]);

  // =======================================================
  // SET ACTIVE ORGANIZATION
  // =======================================================

  const setOrganization = useCallback(
    (newOrganization: Organization) => {
      setStoredOrganization(newOrganization);

      try {
        window.sessionStorage.setItem(
          ORGANIZATION_STORAGE_KEY,
          JSON.stringify(newOrganization),
        );
      } catch {
        // Keep the current in-memory organization even if
        // browser storage is unavailable.
      }
    },
    [],
  );

  // =======================================================
  // CLEAR ACTIVE ORGANIZATION
  // =======================================================

  const clearOrganization = useCallback(() => {
    setStoredOrganization(null);

    try {
      window.sessionStorage.removeItem(
        ORGANIZATION_STORAGE_KEY,
      );
    } catch {
      // Storage may be unavailable.
    }
  }, []);

  // =======================================================
  // EXPOSE ORGANIZATION ONLY TO AUTHENTICATED USERS
  // =======================================================

  const organization =
    status === "authenticated"
      ? storedOrganization
      : null;

  const isOrganizationLoading =
    !isStorageReady || status === "loading";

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
