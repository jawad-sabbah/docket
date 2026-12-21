import DocketLogo from "./DocketLogo";

export default function LoginBranding() {
  return (
    <section className="relative hidden min-h-screen overflow-hidden bg-[#003b2b] lg:flex lg:items-center lg:justify-center">

      {/* Green gradient background */}
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_78%_28%,rgba(15,115,76,0.58),transparent_48%),radial-gradient(ellipse_at_10%_100%,rgba(10,100,65,0.45),transparent_45%),linear-gradient(135deg,#002f22_0%,#003d2c_55%,#002b20_100%)]" />

      {/* Docket logo */}
      <div className="absolute left-[6vw] top-[65px] z-10">
        <DocketLogo variant="light" size="lg" />
      </div>

      {/* Main content */}
      <div className="relative z-10 mx-auto flex w-full max-w-[790px] flex-col items-center px-10 text-center">

        {/* Platform badge */}
        <div className="rounded-full border-[2px] border-[#d8a94f] px-7 py-4">
          <span className="font-sans text-[14px] font-medium tracking-[0.02em] text-white">
            Document intelligence platform
          </span>
        </div>

        {/* Main heading */}
        <h2 className="mt-10 font-sans text-[36px] font-bold leading-[1.1] tracking-[-0.035em] text-[#fffdf8] sm:text-[64px]">
          Bring clarity to your business{" "}
          <span
            className="font-accent font-normal italic tracking-normal"
            style={{
              fontFamily: "var(--font-accent)",
            }}
          >
            documents.
          </span>
        </h2>

        {/* Description */}
        <p className="mt-12 max-w-[680px] font-sans text-[16px] font-normal leading-[26px] text-[#f5f3ed]">
          One intelligent workspace to organize, extract,
          and turn your business documents into useful
          information.
        </p>

      </div>
    </section>
  );
}