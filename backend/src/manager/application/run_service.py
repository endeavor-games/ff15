"""RunService — orquestra o loop de draft: start / get / pick / reroll / list.

Nunca commita (RunRepo.save faz flush; o get_session do router commita). A mão
de cada rodada é gerada deterministicamente por draft_round_hand — nunca persistida.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime

from src.manager.application.ports import ROLES, Card, CardPoolRepo, RunRepo
from src.manager.domain.draft import (
    CHALLENGER_DRAFT_RARITY,
    DEFAULT_DRAFT_RARITY,
    DraftRarityConfig,
    PoolCard,
    draft_round_hand,
)
from src.manager.domain.entities import ManagerRun, ManagerRunSlot
from src.shared_kernel.value_objects import Role

_DRAFTING = "DRAFTING"
_ROSTER_LOCKED = "ROSTER_LOCKED"
_ABANDONED = "ABANDONED"
_INITIAL_REROLLS = 3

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
    def __init__(self, player_season_id: int, role: Role | None = None) -> None:
        super().__init__(f"carta {player_season_id} não está na mão atual")
        self.player_season_id = player_season_id
        self.role = role


CardNotInHand = CardNotInPack


@dataclass(frozen=True)
class SlotView:
    role: Role
    picked: Card | None


@dataclass(frozen=True)
class RunView:
    id: int
    seed: int
    status: str
    difficulty: str
    round: int
    rerolls_remaining: int
    slots: list[SlotView]
    hand: list[Card] | None


@dataclass(frozen=True)
class RunSummary:
    id: int
    seed: int
    status: str
    difficulty: str
    created_at: datetime


class RunService:
    def __init__(
        self,
        runs: RunRepo,
        pool: CardPoolRepo,
        rarity_config: DraftRarityConfig | None = None,
    ) -> None:
        self._runs = runs
        self._pool = pool
        self._rarity_config = rarity_config

    # --- comandos --------------------------------------------------------

    def start_run(self, seed: int | None, difficulty: str = "normal") -> RunView:
        active = self._runs.active_drafting()
        if active is not None:
            active.status = _ABANDONED
            self._runs.save(active)
        real_seed = (
            seed if seed is not None
            else int.from_bytes(os.urandom(8), "big") & _MASK63
        )
        run = self._runs.create(real_seed, difficulty=difficulty)
        return self._view(run)

    def get_run(self, run_id: int) -> RunView:
        return self._view(self._require(run_id))

    def pick(
        self,
        run_id: int,
        player_season_id: int,
        role: Role | None = None,
    ) -> RunView:
        run = self._require(run_id, for_update=True)
        if run.status != _DRAFTING:
            raise RunNotDrafting(run_id, run.status)

        round_num = 1 + sum(1 for s in run.slots if s.picked_player_season_id is not None)
        open_roles = [s.role for s in _ordered_slots(run) if s.picked_player_season_id is None]
        pools_by_role = {r: self._pool.pool_for_role(r, exclude_synthetic=True) for r in ROLES}

        # Resolve o role da carta pelo pool INTEIRO (não só a mão da rodada) —
        # é o que permite distinguir "role já pickado" (409) de "carta não
        # existe" (422) mesmo quando a carta não está mais na mão atual.
        target_role = role or next(
            (r for r, cards in pools_by_role.items()
             if any(c.player_season_id == player_season_id for c in cards)),
            None,
        )
        if target_role is None:
            raise CardNotInPack(player_season_id, role)

        slot = self._slot(run, target_role)
        if slot.picked_player_season_id is not None:
            raise SlotAlreadyPicked(target_role)

        hand_pool_cards = self._current_hand_pool_cards(run, round_num, open_roles, pools_by_role)
        card = next((c for c in hand_pool_cards if c.player_season_id == player_season_id), None)
        if card is None or card.role != target_role:
            raise CardNotInPack(player_season_id, target_role)

        slot.picked_player_season_id = player_season_id
        if all(s.picked_player_season_id is not None for s in run.slots):
            run.status = _ROSTER_LOCKED
        else:
            # a rodada avança: o próximo re-roll conta a partir daqui, não do
            # total gasto desde o início do draft (ver round_start_reroll_count).
            run.round_start_reroll_count = _INITIAL_REROLLS - run.rerolls_remaining

        self._runs.save(run)
        return self._view(run, pools_by_role=pools_by_role)

    def reroll(self, run_id: int, role: Role | None = None) -> RunView:
        run = self._require(run_id, for_update=True)
        if run.status != _DRAFTING:
            raise RunNotDrafting(run_id, run.status)
        if role is not None:
            slot = self._slot(run, role)
            if slot.picked_player_season_id is not None:
                raise SlotAlreadyPicked(role)
        if run.rerolls_remaining <= 0:
            raise NoRerollsLeft()
        run.rerolls_remaining -= 1
        self._runs.save(run)
        return self._view(run)

    def list_runs(self) -> list[RunSummary]:
        return [
            RunSummary(
                id=r.id,
                seed=r.seed,
                status=r.status,
                difficulty=getattr(r, "difficulty", "normal"),
                created_at=r.created_at,
            )
            for r in self._runs.list_all()
        ]

    # --- helpers --------------------------------------------------------

    def _require(self, run_id: int, for_update: bool = False) -> ManagerRun:
        run = self._runs.get(run_id, for_update=for_update)
        if run is None:
            raise RunNotFound(run_id)
        return run

    def _slot(self, run: ManagerRun, role: Role) -> ManagerRunSlot:
        for s in run.slots:
            if s.role == role:
                return s
        raise KeyError(role)  # inalcançável: toda run tem os 5 slots

    def _current_hand_pool_cards(
        self,
        run: ManagerRun,
        round_num: int,
        open_roles: list[Role],
        pools_by_role: dict[Role, list[PoolCard]],
    ) -> list[PoolCard]:
        rerolls_used_this_round = (
            (_INITIAL_REROLLS - run.rerolls_remaining) - run.round_start_reroll_count
        )
        already_picked_psids = {
            s.picked_player_season_id
            for s in run.slots
            if s.picked_player_season_id is not None
        }
        psid_to_pid = {
            c.player_season_id: c.player_id
            for pool in pools_by_role.values()
            for c in pool
        }
        already_picked_player_ids = {
            psid_to_pid[psid]
            for psid in already_picked_psids
            if psid in psid_to_pid
        }
        difficulty = getattr(run, "difficulty", "normal")
        if self._rarity_config is not None:
            rarity_cfg = (
                CHALLENGER_DRAFT_RARITY
                if difficulty == "challenger"
                else self._rarity_config
            )
        elif hasattr(self._pool, "get_rarity_config"):
            rarity_cfg = self._pool.get_rarity_config(difficulty)
        else:
            rarity_cfg = (
                CHALLENGER_DRAFT_RARITY
                if difficulty == "challenger"
                else DEFAULT_DRAFT_RARITY
            )
        return draft_round_hand(
            run.seed,
            round_num,
            rerolls_used_this_round,
            open_roles,
            pools_by_role,
            already_picked_player_ids,
            rarity_config=rarity_cfg,
        )

    def _view(
        self,
        run: ManagerRun,
        pools_by_role: dict[Role, list[PoolCard]] | None = None,
    ) -> RunView:
        round_num = 1 + sum(1 for s in run.slots if s.picked_player_season_id is not None)
        open_roles = [s.role for s in _ordered_slots(run) if s.picked_player_season_id is None]
        if pools_by_role is None:
            pools_by_role = {r: self._pool.pool_for_role(r, exclude_synthetic=True) for r in ROLES}

        if run.status == _DRAFTING and open_roles:
            hand_pool_cards = self._current_hand_pool_cards(run, round_num, open_roles, pools_by_role)
            hand_ids = [c.player_season_id for c in hand_pool_cards]
        else:
            hand_pool_cards = []
            hand_ids = []

        picked_ids = [s.picked_player_season_id for s in run.slots if s.picked_player_season_id is not None]
        cards_to_fetch = list(set(picked_ids) | set(hand_ids))
        hydrated_cards = self._pool.cards_by_ids(cards_to_fetch) if cards_to_fetch else {}

        slots = [
            SlotView(
                role=s.role,
                picked=hydrated_cards.get(s.picked_player_season_id) if s.picked_player_season_id is not None else None,
            )
            for s in _ordered_slots(run)
        ]
        hand = (
            [hydrated_cards[i] for i in hand_ids if i in hydrated_cards]
            if (run.status == _DRAFTING and open_roles)
            else None
        )

        return RunView(
            id=run.id,
            seed=run.seed,
            status=run.status,
            difficulty=getattr(run, "difficulty", "normal"),
            round=round_num,
            rerolls_remaining=run.rerolls_remaining,
            slots=slots,
            hand=hand,
        )


def _ordered_slots(run: ManagerRun) -> list[ManagerRunSlot]:
    by_role = {s.role: s for s in run.slots}
    return [by_role[r] for r in ROLES]
