import { LocalLink } from "./I18n";

export function Brand() {
  return (
    <LocalLink href="/" className="flex items-center gap-3 font-cinzel text-[25px] font-bold text-lol-gold-300">
      <svg viewBox="0 0 100 100" aria-hidden="true" className="w-9">
        <path d="M0 0H100V78L78 100H0Z" fill="#c8aa6e" />
        <path
          d="M0 0H84L70 14 84 28H24V42H64L53 54 64 66H24V100H0Z"
          transform="translate(24 17) scale(.66)"
          fill="#010a13"
        />
      </svg>
      FF15
    </LocalLink>
  );
}
