"use client";

import { useRouter } from "next/navigation";

import DocketLogo from "@/features/authentication/components/DocketLogo";

import {
  useOrganization,
} from "@/features/organizations/contexts/OrganizationProvider";

import CreateOrganizationForm from "./CreateOrganizationForm";
import OrganizationSuccess from "./OrganizationSuccess";

// =========================================================
// STEP INDICATOR
// =========================================================

function StepIndicator({
  currentStep,
}: {
  currentStep: 1 | 2;
}) {
  return (
    <div className="mx-auto flex w-full max-w-[470px] items-start justify-center">

      {/* Step 1 */}

      <div className="flex min-w-[125px] flex-col items-center">

        <div
          className={`flex h-12 w-12 items-center justify-center rounded-full font-sans text-[16px] font-semibold tabular-nums transition-all ${
            currentStep === 1
              ? "bg-[#075037] text-white shadow-md"
              : "bg-[#43a779] text-white"
          }`}
        >
          {currentStep === 2 ? (
            <svg
              width="23"
              height="23"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2.5"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="m5 12 4 4L19 6" />
            </svg>
          ) : (
            "1"
          )}
        </div>

        <p
          className={`mt-2 text-center font-sans text-[14px] font-medium ${
            currentStep === 1
              ? "text-[#075037]"
              : "text-[#43a779]"
          }`}
        >
          Create organization
        </p>

      </div>

      {/* Connecting Line */}

      <div
        className={`mt-6 h-[2px] flex-1 transition-colors ${
          currentStep === 2
            ? "bg-[#087b45]"
            : "bg-[#e2ddd5]"
        }`}
      />

      {/* Step 2 */}

      <div className="flex min-w-[125px] flex-col items-center">

        <div
          className={`flex h-12 w-12 items-center justify-center rounded-full font-sans text-[16px] font-semibold tabular-nums transition-all ${
            currentStep === 2
              ? "bg-[#075037] text-white shadow-md"
              : "border-2 border-[#e1ddd6] bg-white/70 text-[#899098]"
          }`}
        >
          2
        </div>

        <p
          className={`mt-2 text-center font-sans text-[14px] font-medium ${
            currentStep === 2
              ? "text-[#075037]"
              : "text-[#899098]"
          }`}
        >
          You&apos;re all set
        </p>

      </div>

    </div>
  );
}

// =========================================================
// ORGANIZATION FOLDER ILLUSTRATION
// =========================================================

function OrganizationIllustration() {
  return (
    <svg
      viewBox="0 0 480 390"
      className="w-full max-w-[480px] drop-shadow-sm"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      aria-label="Business documents organized in a Docket folder"
    >

      {/* Ground shadow */}

      <ellipse
        cx="236"
        cy="340"
        rx="190"
        ry="19"
        fill="#EADAC5"
        opacity=".55"
      />

      {/* Back papers */}

      <path
        d="M112 104C112 95 120 88 130 88H278C288 88 296 96 296 106V256H112V104Z"
        fill="#F0E7DA"
      />

      <path
        d="M155 78C155 69 163 62 173 62H309C319 62 327 70 327 80V251H155V78Z"
        fill="#E8DECF"
      />

      <path
        d="M98 113C98 103 106 95 116 95H256C266 95 274 103 274 113V273H98V113Z"
        fill="#FAF6F0"
      />

      <path
        d="M128 143H243"
        stroke="#D0C4B5"
        strokeWidth="11"
        strokeLinecap="round"
      />

      <path
        d="M128 177H235"
        stroke="#D0C4B5"
        strokeWidth="11"
        strokeLinecap="round"
      />

      <path
        d="M128 211H247"
        stroke="#D0C4B5"
        strokeWidth="11"
        strokeLinecap="round"
      />

      {/* Front document */}

      <path
        d="M180 109C180 99 188 91 198 91H359C369 91 377 99 377 109V276H180V109Z"
        fill="#FFFDFC"
      />

      <path
        d="M213 136H339"
        stroke="#D1C6B8"
        strokeWidth="11"
        strokeLinecap="round"
      />

      <path
        d="M213 170H333"
        stroke="#D1C6B8"
        strokeWidth="11"
        strokeLinecap="round"
      />

      <path
        d="M213 204H343"
        stroke="#D1C6B8"
        strokeWidth="11"
        strokeLinecap="round"
      />

      <path
        d="M213 238H309"
        stroke="#D1C6B8"
        strokeWidth="11"
        strokeLinecap="round"
      />

      {/* Folder back */}

      <path
        d="M91 204C91 188 104 176 120 176H204L232 199H365C380 199 392 211 392 226V304C392 321 378 335 361 335H119C103 335 91 323 91 307V204Z"
        fill="#075037"
      />

      {/* Folder front */}

      <path
        d="M78 219C78 205 89 194 103 194H377C391 194 402 205 402 219V305C402 321 389 334 373 334H107C91 334 78 321 78 305V219Z"
        fill="#086346"
      />

      <path
        d="M78 220L102 231H378L402 220"
        stroke="#137754"
        strokeWidth="3"
      />

      {/* Docket D emblem */}

      <path
        d="M220 248V302H245C266 302 279 290 279 275C279 259 266 248 245 248H220Z"
        stroke="#DCA343"
        strokeWidth="7"
        strokeLinejoin="round"
      />

      <path
        d="M237 263V287H246C257 287 263 282 263 275C263 267 257 263 246 263H237Z"
        stroke="#DCA343"
        strokeWidth="5"
        strokeLinejoin="round"
      />

      {/* Decorative golden rays */}

      <path
        d="M345 49L350 28M370 67L389 48M386 91L409 87"
        stroke="#DCA343"
        strokeWidth="8"
        strokeLinecap="round"
      />

      <circle
        cx="350"
        cy="28"
        r="4"
        fill="#DCA343"
      />

    </svg>
  );
}

// =========================================================
// SUCCESS ILLUSTRATION
// =========================================================

function WorkspaceSuccessIllustration() {
  return (
    <svg
      viewBox="0 0 500 390"
      className="w-full max-w-[500px] drop-shadow-sm"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      aria-label="Laptop displaying a successful organization setup"
    >

      {/* Ground shadow */}

      <ellipse
        cx="247"
        cy="343"
        rx="204"
        ry="17"
        fill="#EADAC5"
        opacity=".55"
      />

      {/* Plant */}

      <path
        d="M85 280C55 240 59 203 93 179C111 215 112 249 85 280Z"
        fill="#368D65"
      />

      <path
        d="M103 268C91 215 112 169 146 143C154 198 141 241 103 268Z"
        fill="#48A579"
      />

      <path
        d="M79 280L106 315M106 279L119 310M102 280L104 314"
        stroke="#075037"
        strokeWidth="4"
        strokeLinecap="round"
      />

      <path
        d="M67 286H133L124 329H77L67 286Z"
        fill="#E8D8C3"
      />

      <path
        d="M67 286H133"
        stroke="#D2C0A9"
        strokeWidth="4"
      />

      {/* Laptop screen frame */}

      <path
        d="M154 108C154 97 164 88 175 88H400C411 88 420 97 420 108V275H154V108Z"
        fill="#173E30"
      />

      <path
        d="M164 111C164 102 171 96 180 96H394C403 96 410 102 410 111V263H164V111Z"
        fill="#FFF9F1"
      />

      {/* Screen check */}

      <circle
        cx="287"
        cy="157"
        r="36"
        fill="#087B45"
      />

      <path
        d="M269 157L282 170L307 143"
        stroke="white"
        strokeWidth="7"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Screen checklist */}

      <rect
        x="208"
        y="208"
        width="24"
        height="24"
        rx="6"
        fill="#54B887"
      />

      <path
        d="M214 220L219 225L227 215"
        stroke="white"
        strokeWidth="3"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      <rect
        x="245"
        y="210"
        width="122"
        height="17"
        rx="7"
        fill="#F3DFC4"
      />

      <rect
        x="208"
        y="241"
        width="24"
        height="24"
        rx="6"
        fill="#54B887"
      />

      <path
        d="M214 253L219 258L227 248"
        stroke="white"
        strokeWidth="3"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      <rect
        x="245"
        y="243"
        width="122"
        height="17"
        rx="7"
        fill="#F3DFC4"
      />

      {/* Laptop base */}

      <path
        d="M143 275H430L461 302C465 306 462 312 456 312H116C110 312 107 306 112 302L143 275Z"
        fill="#9DA7A6"
      />

      <path
        d="M144 275H430L449 296H126L144 275Z"
        fill="#C7CFCC"
      />

      <path
        d="M233 280H339L331 290H241L233 280Z"
        fill="#A7B2AF"
      />

      {/* Decorative rays */}

      <path
        d="M397 67L403 44M423 80L440 63M439 106L460 101"
        stroke="#DCA343"
        strokeWidth="8"
        strokeLinecap="round"
      />

    </svg>
  );
}

// =========================================================
// FEATURE STRIP
// =========================================================

function FeatureStrip() {
  const features = [
    {
      title: "Organize",
      description: "Keep all your documents in one place",
      icon: (
        <svg
          width="31"
          height="31"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="m12 3 9 5-9 5-9-5 9-5Z" />
          <path d="m3 12 9 5 9-5" />
          <path d="m3 16 9 5 9-5" />
        </svg>
      ),
    },
    {
      title: "Extract",
      description: "Turn documents into useful information",
      icon: (
        <svg
          width="31"
          height="31"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="m13 2-9 12h7l-1 8 10-13h-7l1-7Z" />
        </svg>
      ),
    },
    {
      title: "Manage",
      description: "Gain clarity and make faster decisions",
      icon: (
        <svg
          width="31"
          height="31"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M3 21h18" />
          <rect x="4" y="13" width="4" height="8" />
          <rect x="10" y="8" width="4" height="13" />
          <rect x="16" y="3" width="4" height="18" />
        </svg>
      ),
    },
  ];

  return (
    <div className="mx-auto mt-12 grid w-full max-w-[1120px] grid-cols-1 gap-5 pb-12 sm:grid-cols-3 sm:gap-0 lg:mt-14">

      {features.map((feature, index) => (
        <div
          key={feature.title}
          className={`flex items-center justify-center gap-4 sm:px-5 ${
            index !== 2
              ? "sm:border-r sm:border-[#e5ded4]"
              : ""
          }`}
        >

          <div
            className={`flex h-[60px] w-[60px] shrink-0 items-center justify-center rounded-[15px] bg-[#fff0df] ${
              index === 1
                ? "text-[#dca343]"
                : "text-[#075037]"
            }`}
          >
            {feature.icon}
          </div>

          <div className="min-w-0">

            <h3 className="font-sans text-[22px] font-semibold leading-[1.3] text-[#075037]">
              {feature.title}
            </h3>

            <p className="mt-1 font-sans text-[16px] font-normal leading-[26px] text-[#737a82]">
              {feature.description}
            </p>

          </div>

        </div>
      ))}

    </div>
  );
}

// =========================================================
// MAIN ONBOARDING COMPONENT
// =========================================================

export default function CreateOrganizationOnboarding() {
  const router = useRouter();

  // Use the global organization context instead of
  // maintaining a separate local organization state.

  const {
  organization: activeOrganization,
  setOrganization,
} = useOrganization();

// Only display creation success when the complete
// organization information is available.

const organization =
  activeOrganization?.slug === null
    ? null
    : activeOrganization;

const currentStep = organization ? 2 : 1;

  // =======================================================
  // CONTINUE TO WORKSPACE
  // =======================================================

  function handleContinue() {
    if (!organization) return;

    router.replace("/dashboard");
  }

  // =======================================================
  // MAIN RENDER
  // =======================================================

  return (
    <main className="relative min-h-screen overflow-hidden bg-[#fcf7f0] px-5 py-7 sm:px-8 sm:py-9 lg:px-12">

      {/* Background decoration */}

      <div className="pointer-events-none absolute -left-32 top-40 h-[360px] w-[360px] rounded-full bg-[#f5eadd]/40 blur-3xl" />

      <div className="pointer-events-none absolute -right-32 bottom-0 h-[300px] w-[500px] rounded-full bg-[#e6efe7]/40 blur-3xl" />

      <div className="relative z-10 mx-auto w-full max-w-[1480px]">

        {/* Header */}

        <header className="grid grid-cols-1 items-center gap-7 lg:grid-cols-[0.85fr_1.5fr] lg:gap-10">

          <div className="flex justify-center lg:justify-start">
            <DocketLogo variant="dark" size="md" />
          </div>

          <div className="w-full">
            <StepIndicator currentStep={currentStep} />
          </div>

        </header>

        {/* Main Content */}

        <section className="mt-8 grid grid-cols-1 items-center gap-7 lg:mt-7 lg:grid-cols-[0.85fr_1.5fr] lg:gap-10">

          {/* Left Illustration */}

          <div className="flex items-center justify-center px-4 lg:px-0">

            <div className="w-full max-w-[480px]">

              {organization ? (
                <WorkspaceSuccessIllustration />
              ) : (
                <OrganizationIllustration />
              )}

            </div>

          </div>

          {/* Right Card */}

          <div className="w-full">

            {organization ? (
              <OrganizationSuccess
                organization={organization}
                onContinue={handleContinue}
              />
            ) : (
              <CreateOrganizationForm
                onSuccess={setOrganization}
              />
            )}

          </div>

        </section>

        {/* Feature Strip */}

        <FeatureStrip />

      </div>

      {/* Bottom decorative waves */}

      <div className="pointer-events-none absolute -bottom-28 -right-20 h-[220px] w-[620px] rotate-[-8deg] rounded-tl-[100%] border-t-[3px] border-[#dca343] bg-[#075037] sm:h-[260px]" />

      <div className="pointer-events-none absolute -bottom-32 -right-28 h-[215px] w-[650px] rotate-[-8deg] rounded-tl-[100%] border-t-[5px] border-white bg-[#086346] sm:h-[250px]" />

    </main>
  );
}
