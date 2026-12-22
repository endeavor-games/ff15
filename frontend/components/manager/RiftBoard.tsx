import type { Role, Slot } from "@/lib/types";
import { ROLE_INFO } from "@/lib/roles";
import { getRankedTier } from "@/lib/tiers";
import { PlayerPhoto } from "./PlayerPhoto";
import { RoleIcon } from "./RoleIcon";
import styles from "./RiftBoard.module.css";

export interface RiftBoardProps {
  slots: Slot[];
  /** Posição da carta sob o mouse ou o foco. */
  aimedRole?: Role | null;
}

/** Repete em desenho a lista do time, que é a versão lida por leitores de tela. */
export function RiftBoard({ slots, aimedRole }: RiftBoardProps) {
  return (
    <div className={styles.map} aria-hidden="true">
      {slots.map(({ role, picked }) => {
        const { x, y } = ROLE_INFO[role];
        const state = picked ? styles.filled : role === aimedRole ? styles.aimed : "";
        return (
          <div key={role} data-spot={role} className={`${styles.spot} ${state}`} style={{ left: `${x}%`, top: `${y}%` }}>
            {picked ? (
              <>
                <PlayerPhoto
                  handle={picked.handle}
                  glow={getRankedTier(picked.overall).glow}
                  shape="round"
                  className={styles.face}
                />
                <span className={styles.name}>{picked.handle}</span>
              </>
            ) : (
              <RoleIcon role={role} />
            )}
          </div>
        );
      })}
    </div>
  );
}
