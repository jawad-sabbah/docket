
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
          <span className="font-sans text-[15px] font-semibold tracking-[0.24em] text-white sm:text-[17px]">
            DOCUMENT INTELLIGENCE PLATFORM
          </span>
        </div>

        {/* Main heading */}
        <h2 className="mt-10 font-serif text-[48px] font-bold leading-[1.18] tracking-[-0.025em] text-[#fffdf8] xl:text-[64px]">
          Bring clarity to your business{" "}
          <span className="text-[#e6bd70]">
            documents.
          </span>
        </h2>

        {/* Description */}
        <p className="mt-12 max-w-[680px] font-sans text-[21px] leading-[1.55] tracking-[0.015em] text-[#f5f3ed] xl:text-[25px]">
          One intelligent workspace to organize, extract,
          and turn your business documents into useful
          information.
        </p>

      </div>
    </section>
  );
}
