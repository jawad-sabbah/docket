"use client";

import {
  useEffect,
  useRef,
  type ReactNode,
} from "react";

// =========================================================
// COMPONENT PROPS
// =========================================================

interface MemberDetailsDialogProps {
  children: ReactNode;
  onClose: () => void;
  isMutating?: boolean;
}

// =========================================================
// MEMBER DETAILS DIALOG
// =========================================================

export default function MemberDetailsDialog({
  children,
  onClose,
  isMutating = false,
}: MemberDetailsDialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);

  // =======================================================
  // OPEN MODAL
  // =======================================================

  useEffect(() => {
    const dialog = dialogRef.current;

    if (!dialog) return;

    if (!dialog.open) {
      dialog.showModal();
    }

    // Prevent background scrolling.

    const previousOverflow = document.body.style.overflow;

    document.body.style.overflow = "hidden";

    return () => {
      if (dialog.open) {
        dialog.close();
      }

      document.body.style.overflow = previousOverflow;
    };
  }, []);

  // =======================================================
  // HANDLE CLOSE
  // =======================================================

  function handleClose() {
    if (isMutating) return;

    onClose();
  }

  // =======================================================
  // MAIN RENDER
  // =======================================================

  return (
    <dialog
      ref={dialogRef}
      aria-label="Member details"
      aria-modal="true"
      onCancel={(event) => {
        event.preventDefault();

        handleClose();
      }}
      onClick={(event) => {
        if (event.target === event.currentTarget) {
          handleClose();
        }
      }}
      className="
        fixed inset-0 m-auto

        w-[calc(100%_-_2rem)]
        max-w-2xl

        max-h-[calc(100dvh_-_2rem)]
        overflow-y-auto overscroll-contain

        rounded-2xl
        border border-[#e5e5dc]
        bg-white p-0

        font-sans text-[#173e30] shadow-2xl

        backdrop:bg-[#10281e]/40
        backdrop:backdrop-blur-sm

        sm:rounded-3xl
      "
    >
      <div className="min-w-0 bg-white">
        {children}
      </div>
    </dialog>
  );
}