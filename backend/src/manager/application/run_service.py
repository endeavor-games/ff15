"""RunService — orquestra o loop de draft: start / get / pick / reroll / list.

Nunca commita (RunRepo.save faz flush; o get_session do router commita). O
pacote de cada slot aberto é regenerado por draft_pack — nunca persistido.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime

from src.manager.application.ports import ROLES, Card, CardPoolRepo, RunRepo
from src.manager.domain.draft import draft_pack
from src.manager.domain.entities import ManagerRun, ManagerRunSlot
from src.shared_kernel.value_objects import Role

_DRAFTING = "DRAFTING"
_ROSTER_LOCKED = "ROSTER_LOCKED"
_ABANDONED = "ABANDONED"

# seed cabe num BIGINT com sinal (coluna manager_runs.seed): mascara p/ 63 bits.
_MASK63 = 0x7FFFFFFFFFFFFFFF


class RunNotFound(Exception):
    def __init__(self, run_id: int) -> None:
        super().__init__(f"run {run_id} não existe")


class RunNotDrafting(Exception):
    def __init__(self, run_id: int, status: str) -> None:
        super().__init__(f"run {run_id} não está em DRAFTING (status={status})")


class SlotAlreadyPicked(Exception):
    def __init__(self, role: Role) -> None:
        super().__init__(f"slot {role.value} já tem carta escolhida")


class NoRerollsLeft(Exception):
    def __init__(self) -> None:
        super().__init__("sem re-rolls no orçamento")


class CardNotInPack(Exception):
    def __init__(self, player_season_id: int, role: Role) -> None:
        super().__init__(
            f"carta {player_season_id} não está no pacote atual de {role.value}"
        )


@dataclass(frozen=True)
class SlotView:
    role: Role
    picked: Card | None
    pack: list[Card] | None


@dataclass(frozen=True)
class RunView:
    id: int
    seed: int
    status: str
    rerolls_remaining: int
    slots: list[SlotView]


@dataclass(frozen=True)
class RunSummary:
    id: int
    seed: int
    status: str
    created_at: datetime


class RunService:
    def __init__(self, runs: RunRepo, pool: CardPoolRepo) -> None:
        self._runs = runs
        self._pool = pool

    # --- comandos --------------------------------------------------------

    def start_run(self, seed: int | None) -> RunView:
        active = self._runs.active_drafting()
        if active is not None:
            active.status = _ABANDONED
            self._runs.save(active)
        real_seed = (
            seed if seed is not None
            else int.from_bytes(os.urandom(8), "big") & _MASK63
        )
        run = self._runs.create(real_seed)
        return self._view(run)

    def get_run(self, run_id: int) -> RunView:
        return self._view(self._require(run_id))

    def pick(self, run_id: int, role: Role, player_season_id: int) -> RunView:
        run = self._require(run_id)
        if run.status != _DRAFTING:
            raise RunNotDrafting(run_id, run.status)
        slot = self._slot(run, role)
        if slot.picked_player_season_id is not None:
            raise SlotAlreadyPicked(role)
        pack_ids = self._pack_ids(run.seed, role, slot.reroll_count)
        if player_season_id not in pack_ids:
            raise CardNotInPack(player_season_id, role)
        slot.picked_player_season_id = player_season_id
        if all(s.picked_player_season_id is not None for s in run.slots):
            run.status = _ROSTER_LOCKED
        self._runs.save(run)
        return self._view(run)

    def reroll(self, run_id: int, role: Role) -> RunView:
        run = self._require(run_id)
        if run.status != _DRAFTING:
            raise RunNotDrafting(run_id, run.status)
        slot = self._slot(run, role)
        if slot.picked_player_season_id is not None:
            raise SlotAlreadyPicked(role)
        if run.rerolls_remaining <= 0:
            raise NoRerollsLeft()
        slot.reroll_count += 1
        run.rerolls_remaining -= 1
        self._runs.save(run)
        return self._view(run)

    def list_runs(self) -> list[RunSummary]:
        return [
            RunSummary(id=r.id, seed=r.seed, status=r.status, created_at=r.created_at)
            for r in self._runs.list_all()
        ]

    # --- helpers --------------------------------------------------------

    def _require(self, run_id: int) -> ManagerRun:
        run = self._runs.get(run_id)
        if run is None:
            raise RunNotFound(run_id)
        return run

    def _slot(self, run: ManagerRun, role: Role) -> ManagerRunSlot:
        for s in run.slots:
            if s.role == role:
                return s
        raise KeyError(role)  # inalcançável: toda run tem os 5 slots

    def _pack_ids(self, seed: int, role: Role, reroll_count: int) -> list[int]:
        return draft_pack(seed, role, reroll_count, self._pool.pool_for_role(role))

    def _view(self, run: ManagerRun) -> RunView:
        # 1. colher todos os player_season_ids necessários (picks + pacotes abertos)
        needed: set[int] = set()
        slot_packs: dict[Role, list[int]] = {}
        for s in _ordered_slots(run):
            if s.picked_player_season_id is not None:
                needed.add(s.picked_player_season_id)
            else:
                ids = self._pack_ids(run.seed, s.role, s.reroll_count)
                slot_packs[s.role] = ids
                needed.update(ids)
        cards = self._pool.cards_by_ids(list(needed)) if needed else {}

        slots: list[SlotView] = []
        for s in _ordered_slots(run):
            if s.picked_player_season_id is not None:
                slots.append(SlotView(
                    role=s.role, picked=cards.get(s.picked_player_season_id), pack=None
                ))
            else:
                ids = slot_packs[s.role]
                slots.append(SlotView(
                    role=s.role, picked=None,
                    pack=[cards[i] for i in ids if i in cards],
                ))
        return RunView(
            id=run.id, seed=run.seed, status=run.status,
            rerolls_remaining=run.rerolls_remaining, slots=slots,
        )


def _ordered_slots(run: ManagerRun) -> list[ManagerRunSlot]:
    by_role = {s.role: s for s in run.slots}
    return [by_role[r] for r in ROLES]
