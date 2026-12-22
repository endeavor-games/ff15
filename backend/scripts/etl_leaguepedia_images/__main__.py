"""python -m scripts.etl_leaguepedia_images — baixa a foto mais recente de cada
jogador e o logo de cada time do Leaguepedia (a mesma base do LoLdle), em WebP
no tamanho de uso, e gera os dados do site:

    frontend/public/fotos/<handle>.webp  + frontend/lib/photos.data.ts
    frontend/public/logos/<time>.webp    + frontend/lib/logos.data.ts

    python -m scripts.etl_leaguepedia_images --all
    python -m scripts.etl_leaguepedia_images --handle Faker --handle Chovy

O CDN de imagens do Fandom barra scripts (desafio da Cloudflare). Nesse caso:

    python -m scripts.etl_leaguepedia_images --all --list
        grava data/leaguepedia_images/baixar.html com todas as imagens. Abra no
        navegador e use "Salvar como... > Página da Web completa" nessa pasta.
    python -m scripts.etl_leaguepedia_images --all --from-dir data/leaguepedia_images
        lê os arquivos salvos (casados pelo SHA-1, o nome não importa).

Só lê o banco. Página do jogador: external_identity LEAGUEPEDIA ou overrides.json;
sem elas, as páginas com esse nick (PlayerRedirects e Players.ID), e fica a única
com foto de um time em que ele jogou na nossa base. Os arquivos do Leaguepedia são, na maioria, da Riot
Games, sem licença livre: a licença de cada um vai para /creditos."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import sys
from pathlib import Path

from sqlalchemy import select

from src.performance.domain.entities import PlayerSeasonProfile
from src.performance.infrastructure.etl.leaguepedia.cargo_client import CargoClient
from src.performance.infrastructure.etl.leaguepedia.images import (
    Saved,
    file_key,
    pages_by_id,
    pick_logos,
    pick_photos,
    save_all,
)
from src.performance.infrastructure.etl.leaguepedia.overrides import load_overrides
from src.performance.infrastructure.etl.leaguepedia.redirects import fetch_redirect_map
from src.roster.domain.entities import Player, Team, TeamSeason
from src.shared_kernel.database import SessionLocal
from src.shared_kernel.identity import ExternalIdentity
from src.shared_kernel.value_objects import DataSource

_FRONTEND = Path(__file__).resolve().parents[3] / "frontend"
_LIST_DIR = Path(__file__).resolve().parents[2] / "data" / "leaguepedia_images"
_PHOTO_HEIGHT = 600  # a carta mostra a foto com até ~300 px de altura, em tela 2x
_LOGO_HEIGHT = 96  # o logo aparece com até ~48 px


def render_data(saved: list[Saved], *, kind: str, folder: str, extra: dict) -> str:
    """Módulo TS gerado: uma linha por arquivo."""
    type_name = "Photo" if kind == "photos" else "Logo"
    const = "LEAGUEPEDIA_PHOTOS" if kind == "photos" else "LOGOS"
    lines = [
        "// Gerado por `python -m scripts.etl_leaguepedia_images`. Não editar à mão.",
        f'import type {{ {type_name} }} from "./{kind}.ts";',
        "",
        f"export const {const}: Record<string, {type_name}> = {{",
    ]
    for s in sorted(saved, key=lambda s: s.key):
        entry = {"src": f"/{folder}/{s.slug}.webp", "ratio": s.ratio, **extra}
        if kind == "photos":
            entry["zoom"] = s.zoom
        elif s.dark:
            entry["dark"] = True
        entry["credit"] = s.credit
        lines.append(f"  {json.dumps(s.key, ensure_ascii=False)}: {json.dumps(entry, ensure_ascii=False)},")
    return "\n".join([*lines, "};", ""])


def group_handles(
    handle_of: dict[int, str], real_name: dict[int, str | None]
) -> tuple[dict[str, list[int]], list[str]]:
    """Agrupa os jogadores pelo handle sem maiúsculas, que é a chave da foto no site.
    Handle repetido só fica se for a mesma pessoa (mesmo nome real: CarioK e Cariok);
    senão um ficaria com o rosto do outro."""
    groups: dict[str, list[int]] = {}
    for pid, handle in handle_of.items():
        groups.setdefault(handle.strip().lower(), []).append(pid)
    skipped = []
    for key, pids in list(groups.items()):
        names = {(real_name.get(p) or "").strip().casefold() for p in pids}
        if len(pids) > 1 and (len(names) > 1 or "" in names):
            skipped.append(f"{handle_of[pids[0]]}: handle de {len(pids)} jogadores")
            del groups[key]
    return groups, skipped


def _targets(
    session, handles: list[str] | None
) -> tuple[list[tuple[str, list[str], set[str]]], list[str]]:
    stmt = (
        select(Player.id, Player.handle, Player.real_name, Team.name)
        .join(PlayerSeasonProfile, PlayerSeasonProfile.player_id == Player.id)
        .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
        .join(Team, Team.id == TeamSeason.team_id)
    )
    if handles:
        stmt = stmt.where(Player.handle.in_(handles))
    teams: dict[int, set[str]] = {}
    handle_of: dict[int, str] = {}
    real_name: dict[int, str | None] = {}
    for pid, handle, name, team in session.execute(stmt):
        teams.setdefault(pid, set()).add(team)
        handle_of[pid] = handle
        real_name[pid] = name
    known = dict(session.execute(
        select(ExternalIdentity.entity_id, ExternalIdentity.external_id).where(
            ExternalIdentity.source == DataSource.LEAGUEPEDIA, ExternalIdentity.entity_type == "player"
        )
    ).all())

    groups, skipped = group_handles(handle_of, real_name)

    names = sorted(set(handle_of.values()))
    client = CargoClient()
    try:
        redirects = fetch_redirect_map(client, names)
        by_id = pages_by_id(client, names)
    finally:
        client.close()
    overrides = load_overrides()
    targets = []
    for key, pids in groups.items():
        handle = handle_of[pids[0]]
        fixed = next((known.get(p) or overrides.get(str(p)) for p in pids
                      if known.get(p) or overrides.get(str(p))), None) or overrides.get(key)
        cands = [fixed] if fixed else [p for p in (redirects.get(key), *by_id.get(key.casefold(), [])) if p]
        targets.append((handle, cands or [handle], set().union(*(teams[p] for p in pids))))
    return targets, skipped


def main(argv: list[str] | None = None) -> None:
    # Nicks com acento vietnamita quebram o cp1252 do console do Windows.
    sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(prog="scripts.etl_leaguepedia_images")
    parser.add_argument("--handle", action="append", help="repetível")
    parser.add_argument("--all", action="store_true", help="todo jogador e todo time do banco")
    parser.add_argument("--list", action="store_true", help=f"só grava {_LIST_DIR}/baixar.html")
    parser.add_argument("--from-dir", type=Path, help="pasta com os arquivos baixados à mão")
    args = parser.parse_args(argv)
    if not args.all and not args.handle:
        raise SystemExit("informe --all ou --handle (repetível)")

    session = SessionLocal()
    try:
        targets, skipped = _targets(session, args.handle)
        team_names = sorted({t for _, _, teams in targets for t in teams})
    finally:
        session.close()
    if not targets:
        raise SystemExit("nenhum jogador casou com os filtros")

    photos_dir, logos_dir = _FRONTEND / "public" / "fotos", _FRONTEND / "public" / "logos"
    logos_dir.mkdir(exist_ok=True)
    local = None
    if args.from_dir:
        local = {}
        for f in args.from_dir.rglob("*"):
            if f.is_file():
                data = f.read_bytes()
                local[hashlib.sha1(data).hexdigest()] = data
                local["name:" + file_key(f.name)] = data
    wanted: list[str] | None = [] if args.list else None
    opts = {"local": local, "wanted": wanted}
    client = CargoClient()
    try:
        picked, miss = pick_photos(client, targets)
        photos, miss2 = save_all(client, picked, photos_dir, _PHOTO_HEIGHT, photo=True, **opts)
        picked, miss3 = pick_logos(client, team_names)
        logos, miss4 = save_all(client, picked, logos_dir, _LOGO_HEIGHT, photo=False, **opts)
    finally:
        client.close()
    skipped += miss + miss2 + miss3 + miss4

    if wanted is not None:
        _LIST_DIR.mkdir(parents=True, exist_ok=True)
        # format=original: sem ele o Fandom manda WebP ao navegador e o SHA-1 não bate.
        imgs = "\n".join(
            f'<img src="{html.escape(u + ("&" if "?" in u else "?") + "format=original")}" width="120">'
            for u in wanted
        )
        (_LIST_DIR / "baixar.html").write_text(
            f"<!doctype html><meta charset=utf-8><title>Leaguepedia</title>"
            f"<p>{len(wanted)} imagens. Espere todas carregarem e salve como página completa.</p>\n{imgs}\n",
            encoding="utf-8",
        )
        print(f"{len(wanted)} arquivos em {_LIST_DIR / 'baixar.html'}")
        for note in skipped:
            print(f"    fora: {note}")
        return

    # Headshot do Leaguepedia: rosto no centro, a um terço da altura (o zoom vem de head_zoom).
    face = {"x": 0.5, "y": 0.3}
    (_FRONTEND / "lib" / "photos.data.ts").write_text(
        render_data(photos, kind="photos", folder="fotos", extra=face), encoding="utf-8")
    (_FRONTEND / "lib" / "logos.data.ts").write_text(
        render_data(logos, kind="logos", folder="logos", extra={}), encoding="utf-8")

    print("Leaguepedia imagens")
    print(f"  fotos: {len(photos)}/{len(targets)}  logos: {len(logos)}/{len(team_names)}")
    for note in skipped:
        print(f"    fora: {note}")


if __name__ == "__main__":
    main()
