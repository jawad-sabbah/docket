
import Image from "next/image";

export default function AuthBranding() {
  return (
    <aside className="relative hidden overflow-hidden bg-[#003525] lg:block lg:h-screen">
      <Image
        src="/images/docket-register-panel.webp"
        alt="Docket - Document Intelligence Platform"
        fill
        priority
        sizes="44vw"
        className="object-cover object-center"
      />
    </aside>
  );
}
