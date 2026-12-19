export default function InvitationIllustration() {
  return (
    <svg
      viewBox="0 0 220 205"
      fill="none"
      aria-hidden="true"
      className="h-auto w-full max-w-[300px]"
    >
      <defs>
        <linearGradient
          id="envelopeGradient"
          x1="0"
          y1="0"
          x2="0"
          y2="1"
        >
          <stop offset="0%" stopColor="#177749" />
          <stop offset="100%" stopColor="#003A24" />
        </linearGradient>
      </defs>

      {/* Bottom shadow */}
      <ellipse
        cx="105"
        cy="187"
        rx="97"
        ry="14"
        fill="#F8EEE0"
      />

      {/* Envelope background */}
      <path
        d="M25 110
           L101 40
           Q114 28 128 40
           L201 110
           L188 180
           H37Z"
        fill="#00452C"
      />

      {/* Invitation paper */}
      <rect
        x="53"
        y="42"
        width="121"
        height="120"
        rx="11"
        fill="#FBEFDC"
      />

      {/* Icon background */}
      <circle
        cx="113"
        cy="94"
        r="34"
        fill="#FFE8C6"
      />

      {/* Employees icon */}
      <g
        stroke="#003D27"
        strokeWidth="2.5"
        strokeLinecap="round"
      >
        <circle cx="113" cy="86" r="5" />
        <circle cx="101" cy="89" r="3.5" />
        <circle cx="125" cy="89" r="3.5" />

        <path d="M103 105q0-10 10-10t10 10" />
        <path d="M94 102q0-9 11-6" />
        <path d="M132 102q0-9-11-6" />
      </g>

      {/* Envelope front */}
      <path
        d="M25 110
           L99 142
           H128
           L201 110
           L191 179
           Q189 191 176 191
           H49
           Q37 191 35 179Z"
        fill="url(#envelopeGradient)"
      />

      {/* Golden decoration */}
      <path
        d="M168 22L171 7
           M182 30L195 16
           M189 45L206 41"
        stroke="#E29A12"
        strokeWidth="6"
        strokeLinecap="round"
      />
    </svg>
  );
}