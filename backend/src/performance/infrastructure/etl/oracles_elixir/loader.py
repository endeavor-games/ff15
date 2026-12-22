"""Upsert de um AggregateResult nas 9 tabelas alvo. Não commita.

- player/team/champion resolvidos por external_identity (nomes mutam na fonte).
- region/league/season/team_season por chave natural.
- player_seasons + champ pool: DELETE do recorte + re-INSERT (idempotente).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from src.performance.domain.entities import (
    Champion,
    PlayerChampionPoolPro,
    PlayerSeasonProfile,
)
from src.performance.domain.etl import AggregateResult, PlayerSeasonAgg, SeasonBounds
from src.performance.infrastructure.etl.identity import ExternalIdentityResolver
from src.performance.infrastructure.etl.oracles_elixir.champion_class import (
    CHAMPION_CLASS,
    get_class,
)
from src.performance.infrastructure.etl.oracles_elixir.league_map import (
    canonical_league,
    region_for,
)
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
from src.shared_kernel.identity import ExternalIdentity
from src.shared_kernel.value_objects import DataSource


@dataclass
class LoadReport:
    inserted: dict[str, int] = field(default_factory=dict)
    updated: dict[str, int] = field(default_factory=dict)
    unmapped_champion_classes: set[str] = field(default_factory=set)

    def bump(self, table: str, n: int = 1) -> None:
        self.inserted[table] = self.inserted.get(table, 0) + n

    def bump_updated(self, table: str, n: int = 1) -> None:
        self.updated[table] = self.updated.get(table, 0) + n


def _slug(teamname: str) -> str:
    words = re.findall(r"[A-Za-z0-9]+", teamname)
    initials = "".join(w[0] for w in words).upper()
    if len(initials) < 2:
        initials = re.sub(r"[^A-Za-z0-9]", "", teamname).upper()[:4]
    return initials[:16] or "TEAM"


def _round(x: float, places: int) -> float:
    return round(float(x), places)


def _clamp4(x: float) -> float:
    return round(min(max(float(x), -9.9999), 9.9999), 4)


class OracleElixirLoader:
    def __init__(
        self,
        session: Session,
        resolver: ExternalIdentityResolver,
        source: DataSource = DataSource.ORACLES_ELIXIR,
    ) -> None:
        self._s = session
        self._resolver = resolver
        self._source = source
        self._region_id: dict[str, int] = {}      # league canônica -> region_id
        self._league_id: dict[str, int] = {}      # league canônica -> league_id
        self._season_id: dict[tuple[str, int, str], int] = {}
        self._team_season_id: dict[tuple[int, int], int] = {}
        self._report = LoadReport()

    # --- region / league / season (chave natural) -------------------------

    def _get_region_id(self, league: str) -> int:
        if league in self._region_id:
            return self._region_id[league]
        code, name = region_for(canonical_league(league))
        rid = self._s.scalar(select(Region.id).where(Region.code == code))
        if rid is None:
            r = Region(name=name, code=code)
            self._s.add(r)
            self._s.flush()
            rid = r.id
            self._report.bump("regions")
        self._region_id[league] = rid
        return rid

    def _get_league_id(self, league: str) -> int:
        if league in self._league_id:
            return self._league_id[league]
        region_id = self._get_region_id(league)
        lid = self._s.scalar(
            select(League.id).where(
                League.region_id == region_id, League.name == league
            )
        )
        if lid is None:
            obj = League(region_id=region_id, name=league, tier=1)
            self._s.add(obj)
            self._s.flush()
            lid = obj.id
            self._report.bump("leagues")
        self._league_id[league] = lid
        return lid

    def _get_season_id(self, sb: SeasonBounds) -> int:
        key = (sb.league, sb.year, sb.split)
        if key in self._season_id:
            return self._season_id[key]
        league_id = self._get_league_id(sb.league)
        sid = self._s.scalar(
            select(Season.id).where(
                Season.league_id == league_id,
                Season.year == sb.year,
                Season.split_name == sb.split,
            )
        )
        if sid is None:
            obj = Season(
                league_id=league_id, year=sb.year, split_name=sb.split,
                patch_start=sb.patch_start, patch_end=sb.patch_end,
                start_date=sb.start_date, end_date=sb.end_date,
            )
            self._s.add(obj)
            self._s.flush()
            sid = obj.id
            self._report.bump("seasons")
        self._season_id[key] = sid
        return sid

    # --- team / team_season / player / champion --------------------------

    def _get_team_id(self, teamid: str, teamname: str, league: str) -> int:
        region_id = self._get_region_id(league)

        def _create() -> int:
            existing = self._s.scalar(
                select(Team.id).where(
                    Team.name == teamname, Team.region_id == region_id
                )
            )
            if existing is not None:
                return existing
            code = _slug(teamname)
            n = 2
            while self._s.scalar(
                select(Team.id).where(
                    Team.short_code == code, Team.region_id == region_id
                )
            ) is not None:
                code = f"{_slug(teamname)[:14]}{n}"
                n += 1
            obj = Team(name=teamname, short_code=code, region_id=region_id,
                       founded_year=None)
            self._s.add(obj)
            self._s.flush()
            self._report.bump("teams")
            return obj.id

        return self._resolver.resolve(self._source, teamid, "team", _create)

    def _get_team_season_id(self, team_id: int, season_id: int) -> int:
        key = (team_id, season_id)
        if key in self._team_season_id:
            return self._team_season_id[key]
        tsid = self._s.scalar(
            select(TeamSeason.id).where(
                TeamSeason.team_id == team_id, TeamSeason.season_id == season_id
            )
        )
        if tsid is None:
            obj = TeamSeason(team_id=team_id, season_id=season_id, final_standing=None)
            self._s.add(obj)
            self._s.flush()
            tsid = obj.id
            self._report.bump("team_seasons")
        self._team_season_id[key] = tsid
        return tsid

    def _free_handle(
        self, wanted: str, exclude_id: int | None, alt: str | None = None
    ) -> str:
        """`wanted`; se for de outra pessoa, `alt`; só então sufixo numérico."""
        handle = wanted
        n = 2
        while True:
            clash = self._s.scalar(
                select(Player.id).where(Player.handle == handle)
            )
            if clash is None or clash == exclude_id:
                return handle
            if alt is not None:
                handle, alt = alt, None
                continue
            handle = f"{wanted}{n}"
            n += 1

    def _adoptable_player(self, handle: str, alt: str | None) -> int | None:
        """Jogador já cadastrado que pode ser este (external_identity perdida)."""
        if self._source == DataSource.ORACLES_ELIXIR:
            return self._s.scalar(select(Player.id).where(Player.handle == handle))
        # nick repetido entre pessoas: o nome da página vem primeiro, e quem já
        # tem outro id externo desta fonte é outra pessoa
        claimed = select(ExternalIdentity.entity_id).where(
            ExternalIdentity.source == self._source,
            ExternalIdentity.entity_type == "player",
        )
        for h in filter(None, (alt, handle)):
            pid = self._s.scalar(
                select(Player.id).where(Player.handle == h, Player.id.not_in(claimed))
            )
            if pid is not None:
                return pid
        return None

    def _release_nick(self, nick: str) -> None:
        """O nick puro é de quem tem a página de mesmo nome: quem o usa com
        outra página passa para o nome dela."""
        row = self._s.execute(
            select(Player, ExternalIdentity.external_id)
            .join(ExternalIdentity, ExternalIdentity.entity_id == Player.id)
            .where(
                Player.handle == nick,
                ExternalIdentity.source == self._source,
                ExternalIdentity.entity_type == "player",
                ExternalIdentity.external_id != nick,
            )
        ).first()
        if row is not None:
            holder, page = row
            holder.handle = self._free_handle(page, holder.id)
            self._s.flush()  # antes do INSERT do novo dono (handle é UNIQUE)

    def _get_player_id(self, agg: PlayerSeasonAgg, region_id: int) -> int:
        # na Oracle's Elixir o playerid é um id ("oe:player:..."), não serve de nick
        alt = None
        if self._source != DataSource.ORACLES_ELIXIR:
            if agg.playerid == agg.playername:
                self._release_nick(agg.playername)
            else:
                alt = agg.playerid

        def _create() -> int:
            existing = self._adoptable_player(agg.playername, alt)
            if existing is not None:
                return existing
            obj = Player(
                handle=self._free_handle(agg.playername, None, alt),
                real_name=None, country=None, home_region_id=region_id,
                birth_year=None, primary_role=agg.role, debut_year=None,
            )
            self._s.add(obj)
            self._s.flush()
            self._report.bump("players")
            return obj.id

        pid = self._resolver.resolve(self._source, agg.playerid, "player", _create)
        current = self._s.get(Player, pid)
        if current is not None and current.handle != agg.playername:
            current.handle = self._free_handle(agg.playername, pid, alt)
        return pid

    def _get_champion_id(self, name: str) -> int:
        if name not in CHAMPION_CLASS:
            self._report.unmapped_champion_classes.add(name)

        def _create() -> int:
            existing = self._s.scalar(select(Champion.id).where(Champion.name == name))
            if existing is not None:
                return existing
            obj = Champion(name=name, primary_class=get_class(name), release_year=None)
            self._s.add(obj)
            self._s.flush()
            self._report.bump("champions")
            return obj.id

        return self._resolver.resolve(self._source, name, "champion", _create)

    # --- player_seasons + champ pool ------------------------------------

    def _write_player_season(self, agg: PlayerSeasonAgg) -> None:
        league = agg.league
        region_id = self._get_region_id(league)
        season_id = self._season_id[(league, agg.year, agg.split)]
        team_id = self._get_team_id(agg.teamid, agg.teamname, league)
        team_season_id = self._get_team_season_id(team_id, season_id)
        player_id = self._get_player_id(agg, region_id)

        # Atualiza no lugar: runs do Manager e o cache de overall apontam para o id.
        ps = self._s.scalar(
            select(PlayerSeasonProfile).where(
                PlayerSeasonProfile.player_id == player_id,
                PlayerSeasonProfile.team_season_id == team_season_id,
            )
        )
        rewrite = ps is not None
        if rewrite:
            self._s.execute(
                delete(PlayerChampionPoolPro).where(PlayerChampionPoolPro.player_season_id == ps.id)
            )
        else:
            ps = PlayerSeasonProfile(player_id=player_id, team_season_id=team_season_id)
            self._s.add(ps)
        ps.role = agg.role
        ps.games_played = agg.games_played
        ps.kda = _round(agg.kda, 2)
        ps.cs_per_min = _round(agg.cs_per_min, 2)
        ps.gold_share = _clamp4(agg.gold_share)
        ps.kill_participation = _clamp4(agg.kill_participation)
        ps.damage_share = _clamp4(agg.damage_share)
        ps.vision_score_per_min = _round(agg.vision_score_per_min, 2)
        ps.consistency_score = _round(agg.consistency_score, 2)
        ps.source = self._source
        self._s.flush()
        (self._report.bump_updated if rewrite else self._report.bump)("player_seasons")

        for cp in agg.champ_pool:
            champion_id = self._get_champion_id(cp.champion)
            patch_range = None if cp.patch_min == cp.patch_max else f"{cp.patch_min}-{cp.patch_max}"
            self._s.add(
                PlayerChampionPoolPro(
                    player_season_id=ps.id,
                    champion_id=champion_id,
                    games=cp.games,
                    wins=cp.wins,
                    patch_range=patch_range,
                )
            )
            (self._report.bump_updated if rewrite else self._report.bump)(
                "player_champion_pool_pro"
            )

    def load(self, agg: AggregateResult) -> LoadReport:
        for sb in agg.seasons:
            self._get_season_id(sb)
        for ps in agg.player_seasons:
            self._write_player_season(ps)
        return self._report
