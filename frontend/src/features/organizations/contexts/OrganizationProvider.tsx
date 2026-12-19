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
// TYPES
// =========================================================

export type Organization =
  | CreateOrganizationResponse
  | {
      id: string;
      name: null;
      slug: null;
      status: null;
      role: string;
    };

interface OrganizationContextValue {
  organization: Organization | null;
  isOrganizationLoading: boolean;
  setOrganization: (organization: Organization) => void;
  clearOrganization: () => void;
}

interface OrganizationProviderProps {
  children: ReactNode;
}

interface OrganizationStateProviderProps {
  children: ReactNode;
  authStatus: string;
}

// =========================================================
// STORAGE
// =========================================================

const ORGANIZATION_STORAGE_KEY = "docket_active_organization";

// =========================================================
// VALIDATE STORED ORGANIZATION
// =========================================================

function isValidOrganization(
  value: unknown,
): value is Organization {
  if (typeof value !== "object" || value === null) {
    return false;
  }

  const organization = value as Record<string, unknown>;

  // Organization received through invitation acceptance.

  if (
    organization.name === null &&
    organization.slug === null &&
    organization.status === null
  ) {
    return (
      typeof organization.id === "string" &&
      organization.id.length > 0 &&
      typeof organization.role === "string" &&
      organization.role.length > 0
    );
  }

  // Organization received through organization creation.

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
// CONTEXT
// =========================================================

const OrganizationContext = createContext<
  OrganizationContextValue | undefined
>(undefined);

// =========================================================
// INTERNAL STATE PROVIDER
// =========================================================

function OrganizationStateProvider({
  children,
  authStatus,
}: OrganizationStateProviderProps) {
  const [storedOrganization, setStoredOrganization] =
    useState<Organization | null>(null);

  const [isStorageReady, setIsStorageReady] = useState(
    authStatus !== "authenticated",
  );

  // =======================================================
  // RESTORE ORGANIZATION AFTER REFRESH
  // =======================================================

  useEffect(() => {
    if (authStatus !== "authenticated") {
      return;
    }

    let isActive = true;

    async function restoreOrganization() {
      // Defer restoration until after the effect starts.
      await Promise.resolve();

      if (!isActive) return;

      try {
        const storedValue = window.sessionStorage.getItem(
          ORGANIZATION_STORAGE_KEY,
        );

        if (storedValue) {
          const parsedValue: unknown = JSON.parse(storedValue);

          if (isValidOrganization(parsedValue)) {
            setStoredOrganization(parsedValue);
          } else {
            window.sessionStorage.removeItem(
              ORGANIZATION_STORAGE_KEY,
            );
          }
        }
      } catch {
        try {
          window.sessionStorage.removeItem(
            ORGANIZATION_STORAGE_KEY,
          );
        } catch {
          // Storage may be unavailable.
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
  }, [authStatus]);

  // =======================================================
  // CLEAR STORAGE AFTER LOGOUT
  // =======================================================

  useEffect(() => {
    if (authStatus !== "unauthenticated") return;

    try {
      window.sessionStorage.removeItem(
        ORGANIZATION_STORAGE_KEY,
      );
    } catch {
      // Storage may be unavailable.
    }
  }, [authStatus]);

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
        // Keep the organization in memory if storage fails.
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
  // CONTEXT VALUE
  // =======================================================

  const organization =
    authStatus === "authenticated"
      ? storedOrganization
      : null;

const isOrganizationLoading =
  !isStorageReady || authStatus === "loading";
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
// ORGANIZATION PROVIDER
// =========================================================

export function OrganizationProvider({
  children,
}: OrganizationProviderProps) {
  const { status, user } = useAuth();

  // Changing the key destroys the previous organization state.
  // A new authenticated session starts with a fresh provider.
  const providerKey =
    status === "unauthenticated"
      ? "signed-out"
      : `session-${user?.id ?? "pending"}`;

  return (
    <OrganizationStateProvider
      key={providerKey}
      authStatus={status}
    >
      {children}
    </OrganizationStateProvider>
  );
}

// =========================================================
// USE ORGANIZATION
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
