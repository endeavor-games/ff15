import type { Role } from "@/lib/types";
import { ROLE_INFO } from "@/lib/roles";

export function RoleIcon({ role, className }: { role: Role; className?: string }) {
  const { shape, dim } = ROLE_INFO[role];
  return (
    <svg viewBox="0 0 34 34" fill="currentColor" fillRule="evenodd" aria-hidden="true" className={className}>
      <path d={shape} />
      {dim && <path d={dim} opacity=".3" />}
    </svg>
  );
}
