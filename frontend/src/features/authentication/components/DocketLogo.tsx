

interface DocketLogoProps {
  variant?: "light" | "dark";
  size?: "sm" | "md" | "lg";
}

export default function DocketLogo({
  variant = "light",
  size = "md",
}: DocketLogoProps) {
  const textColor =
    variant === "light" ? "text-white" : "text-[#263e31]";

  const dimensions = {
    sm: { icon: 32, text: "text-2xl" },
    md: { icon: 42, text: "text-[32px]" },
    lg: { icon: 54, text: "text-[42px]" },
  };

  const current = dimensions[size];

  return (
    <div
      className="inline-flex items-center gap-2.5"
      aria-label="Docket"
    >
      <svg
        width={current.icon}
        height={current.icon}
        viewBox="0 0 40 42"
        fill="none"
        aria-hidden="true"
      >
        <path
          d="M3.5 2.5H18.5C29.2 2.5 36 9.8 36 21S29.2 39.5 18.5 39.5H3.5V2.5Z"
          stroke="#E7BF7A"
          strokeWidth="2.5"
        />
        <path
          d="M9.5 8.5H18C24.8 8.5 29.5 13.1 29.5 21S24.8 33.5 18 33.5H9.5V8.5Z"
          stroke="#E7BF7A"
          strokeWidth="2"
        />
      </svg>

      <span
        className={`${current.text} ${textColor} font-semibold tracking-[-1.2px]`}
      >
        Docket
      </span>
    </div>
  );
}
