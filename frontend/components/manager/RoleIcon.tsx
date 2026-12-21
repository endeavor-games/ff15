import type { Role } from "@/lib/types";
import { ROLE_INFO } from "@/lib/roles";

export function RoleIcon({ role, className }: { role: Role; className?: string }) {
  const { shape, dim } = ROLE_INFO[role];
  return (
    <svg viewBox="0 0 48 48" fill="currentColor" aria-hidden="true" className={className}>
      <path d={shape} />
      {dim && <path d={dim} opacity=".42" />}
    </svg>
  );
}
