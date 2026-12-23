"""Fotos de jogador e logos de time do Leaguepedia (a mesma base do LoLdle).

Foto: o headshot mais recente da página do jogador (PlayerImages + data do torneio),
só se alguma foto da página for de um time em que ele jogou na nossa base (nome +
time + ano, contra homônimos) e se a página do arquivo disser quem é a pessoa.
Logo: o arquivo `Image` da tabela Teams. Tudo só reduzido, nunca esticado nem
alterado. A licença sai da página de cada arquivo; sem licença, o arquivo fica de fora."""
from __future__ import annotations

import io
import json
import re
import urllib.parse
from dataclasses import dataclass
from typing import Protocol

import httpx
from PIL import Image, ImageChops

from src.performance.infrastructure.etl.leaguepedia.stats import team_name

_CHUNK = 50
_FILE_PAGE = "https://lol.fandom.com/wiki/File:"

# Modelos de licença do Leaguepedia -> (autor, licença) como aparecem em /creditos.
_LICENSES = {
    "copyright game": ("Riot Games", "direitos da Riot Games"),
    "copyright fairuse": ("autor não informado", "direitos reservados, uso justo"),
    "esportsfairuse": ("autor não informado", "direitos reservados, uso justo"),
    "copyright pd": ("autor não informado", "domínio público"),
}


class _Client(Protocol):
    def query(
        self, tables: str, fields: str, *, where: str | None = None,
        order_by: str | None = None, join_on: str | None = None,
    ) -> list[dict]: ...
    def file_pages(self, titles: list[str]) -> dict[str, dict]: ...
    def download(self, url: str) -> bytes: ...


@dataclass(frozen=True)
class Picked:
    key: str  # handle ou nome do time em minúsculas, como o site procura
    name: str
    file: str  # nome do arquivo no Leaguepedia, sem "File:"


@dataclass(frozen=True)
class Saved:
    key: str
    slug: str
    ratio: float
    credit: dict[str, str]
    zoom: float = 1.0
    dark: bool = False  # logo quase preto: o site põe um fundo claro atrás


def slug(key: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", key.lower()).strip("-") or "x"


def license_of(text: str) -> tuple[str, str] | None:
    """(autor, licença) pelo primeiro modelo da seção de licença da página do arquivo."""
    section = re.search(r"==\s*Licens\w*\s*==(.*)", text, re.S | re.I)
    found = section and re.search(r"\{\{\s*([^}|]+)", section.group(1))
    if not found:
        return None
    name = found.group(1).strip()
    return _LICENSES.get(name.lower(), ("autor não informado", name))


def pictured(text: str) -> str | None:
    """Quem a página do arquivo diz que está na foto."""
    found = re.search(r"\|\s*(?:player|playerlink)\s*=\s*([^|\n}]+)", text)
    return found.group(1).strip() if found else None


def pick_headshot(rows: list[dict], team_names: set[str]) -> dict | None:
    """`rows`: as fotos da página, da mais recente para a mais antiga."""
    teams = {team_name(t).casefold() for t in team_names}
    if not any(team_name(r.get("Team") or "").casefold() in teams for r in rows):
        return None
    return rows[0] if rows else None


def fit_webp(data: bytes, height: int) -> tuple[bytes, float]:
    """Reduz até `height` de altura mantendo a proporção (nunca amplia) e grava em WebP."""
    img = Image.open(io.BytesIO(data))
    img.load()
    img = img.convert("RGBA" if "A" in img.getbands() or "transparency" in img.info else "RGB")
    if img.height > height:
        img = img.resize((max(1, round(img.width * height / img.height)), height), Image.LANCZOS)
    out = io.BytesIO()
    img.save(out, "WEBP", quality=86, method=6)
    return out.getvalue(), round(img.width / img.height, 4)


# Largura típica da cabeça (fração da altura da foto) num headshot do Leaguepedia.
_HEAD_SPAN = 0.46


def head_zoom(data: bytes) -> float:
    """Zoom que deixa a cabeça do tamanho típico: as fotos vêm recortadas mais perto ou
    mais longe do rosto. Mede a largura do recorte (fundo transparente) a um quarto da
    altura abaixo do topo da cabeça. Sem fundo transparente, não mexe."""
    img = Image.open(io.BytesIO(data))
    if "A" not in img.getbands():
        return 1.0
    alpha = img.getchannel("A").point(lambda v: 255 if v > 128 else 0)
    box = alpha.getbbox()
    if box is None or alpha.getextrema()[0] == 255:  # vazia ou sem nada transparente
        return 1.0
    row = alpha.crop((0, min(img.height - 1, box[1] + img.height // 4), img.width,
                      min(img.height, box[1] + img.height // 4 + 1))).getbbox()
    if row is None:
        return 1.0
    span = (row[2] - row[0]) / img.height
    return round(min(1.3, max(0.75, _HEAD_SPAN / span)), 3)


def file_key(name: str) -> str:
    """Nome do arquivo como o navegador salva ou o wiki escreve: sem "_", sem o " (1)"
    das cópias repetidas, sem maiúsculas, sem "%27" e sem a extensão (o CDN manda WebP)."""
    name = re.sub(r"\.\w+$", "", urllib.parse.unquote(name).replace("_", " "))
    return re.sub(r" \(\d+\)$", "", name).casefold()


def mostly_dark(data: bytes) -> bool:
    """Logo que some no fundo escuro do site: mais de um quarto quase preto, ou
    quase metade de uma cor escura, como o azul da DRX."""
    img = Image.open(io.BytesIO(data)).convert("RGBA")
    r, g, b, a = img.split()
    drawn = a.point(lambda v: 255 if v > 128 else 0)
    black = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v < 70 else 0)
    dim = img.convert("RGB").convert("L").point(lambda v: 255 if v < 50 else 0)
    n_drawn = drawn.histogram()[255]

    def share(mask: Image.Image) -> float:
        return ImageChops.multiply(mask, drawn).histogram()[255] / n_drawn

    return n_drawn > 0 and (share(black) > 0.25 or share(dim) > 0.45)


def pages_by_id(client: _Client, handles: list[str]) -> dict[str, list[str]]:
    """Todas as páginas de jogador com esse nick (há vários Viper, vários Doran)."""
    found: dict[str, list[str]] = {}
    for i in range(0, len(handles), _CHUNK):
        quoted = ", ".join(json.dumps(h, ensure_ascii=False) for h in handles[i : i + _CHUNK])
        for row in client.query("Players", "Players.ID, Players.OverviewPage",
                                where=f"Players.ID IN ({quoted})"):
            if row.get("OverviewPage"):
                found.setdefault((row.get("ID") or "").casefold(), []).append(row["OverviewPage"])
    return found


def pick_photos(
    client: _Client, targets: list[tuple[str, list[str], set[str]]]
) -> tuple[list[Picked], list[str]]:
    """`targets`: (handle, páginas candidatas no Leaguepedia, nomes dos times dele na nossa base).
    Entra a única página com foto de um desses times."""
    rows_by_page: dict[str, list[dict]] = {}
    pages = sorted({page for _, cands, _ in targets for page in cands})
    for i in range(0, len(pages), _CHUNK):
        quoted = ", ".join(json.dumps(p, ensure_ascii=False) for p in pages[i : i + _CHUNK])
        rows = client.query(
            "PlayerImages=PI, Tournaments=T",
            "PI.FileName, PI.Link, PI.Team, T.DateStart",
            where=f'PI.Link IN ({quoted}) AND PI.ImageType="Headshot"',
            order_by="T.DateStart DESC",
            join_on="PI.Tournament=T.OverviewPage",
        )
        for row in rows:
            rows_by_page.setdefault((row.get("Link") or "").casefold(), []).append(row)

    picked: list[Picked] = []
    skipped: list[str] = []
    for handle, cands, teams in targets:
        found = {}
        for page in dict.fromkeys(cands):
            row = pick_headshot(rows_by_page.get(page.casefold(), []), teams)
            if row is not None:
                found[page] = row
        if len(found) == 1:
            page, row = found.popitem()
            picked.append(Picked(handle.strip().lower(), page, row["FileName"]))
        else:
            why = "mais de uma página serve" if found else "sem headshot de um time dele"
            skipped.append(f"{handle} <{' | '.join(cands)}>: {why} ({', '.join(sorted(teams))})")
    return picked, skipped


def pick_logos(client: _Client, team_names: list[str]) -> tuple[list[Picked], list[str]]:
    rows: list[dict] = []
    for i in range(0, len(team_names), _CHUNK):
        quoted = ", ".join(json.dumps(n, ensure_ascii=False) for n in team_names[i : i + _CHUNK])
        rows += client.query("Teams", "Teams.Name, Teams.OverviewPage, Teams.Image",
                             where=f"Teams.Name IN ({quoted}) OR Teams.OverviewPage IN ({quoted})")
    # "paiN Gaming" (Brasil) e "Pain Gaming" (Europa) só diferem na caixa: o nome exato vem antes.
    exact = {r.get(f) or "": r for r in rows if r.get("Image") for f in ("OverviewPage", "Name")}
    by_name = {k.casefold(): r for k, r in reversed(exact.items())}
    picked = []
    for name in team_names:
        row = exact.get(name) or by_name.get(name.casefold())
        # O "profile" de muitos times traz o nome escrito ao lado; o "square" é só o símbolo.
        # Sem imagem na tabela Teams, o arquivo costuma existir com o nome do time.
        image = row["Image"] if row else f"{name}logo profile.png"
        picked.append(Picked(name.strip().lower(), name, image.replace("logo profile.", "logo square.")))
    return picked, []


def save_all(
    client: _Client, picked: list[Picked], out_dir, height: int, *, photo: bool,
    local: dict[str, bytes] | None = None, wanted: list[str] | None = None,
) -> tuple[list[Saved], list[str]]:
    """Confere a página de cada arquivo e grava `<slug>.webp` em `out_dir`.

    `local` (SHA-1 e "name:" + file_key -> bytes): usa arquivos já baixados à mão em vez de baixar.
    `wanted`: só anota a URL de cada arquivo aprovado, sem gravar nada."""
    pages = client.file_pages([f"File:{p.file}" for p in picked])
    saved: list[Saved] = []
    skipped: list[str] = []
    for p in picked:
        page = pages.get(f"File:{p.file}")
        if page is None:
            skipped.append(f"{p.name}: arquivo {p.file} não existe")
            continue
        lic = license_of(page["text"])
        if lic is None and not photo:  # a página do logo só tem a categoria
            lic = (p.name, "marca do time, a página não informa licença")
        if lic is None:
            skipped.append(f"{p.name}: {p.file} sem licença na página")
            continue
        who = pictured(page["text"])
        # "Viper (Park Do-hyeon)" pode vir só como "Viper": a página já veio do time + ano.
        if photo and (who or "").casefold() not in {p.name.casefold(), p.name.split(" (")[0].casefold()}:
            skipped.append(f"{p.name}: a página de {p.file} diz que é {who!r}")
            continue
        if wanted is not None:
            wanted.append(page["url"])
            continue
        if local is not None:
            raw = local.get(page["sha1"])
            # O CDN tira metadados de alguns PNGs e o SHA-1 muda: vale o mesmo nome e tamanho.
            # Um nome que redireciona ("MAD Lions" -> "MAD Lions KOI") vem com a URL do arquivo de destino.
            by_name = (local.get("name:" + file_key(p.file))
                       or local.get("name:" + file_key(page["url"].split("/revision/")[0].rsplit("/", 1)[-1])))
            if raw is None and by_name and Image.open(io.BytesIO(by_name)).size == page.get("size"):
                raw = by_name
            if raw is None:
                skipped.append(f"{p.name}: {p.file} não está na pasta")
                continue
        else:
            try:
                raw = client.download(page["url"])
            except httpx.HTTPStatusError as e:  # o CDN do Fandom barra robôs (desafio da Cloudflare)
                skipped.append(f"{p.name}: download de {p.file} recusado ({e.response.status_code})")
                continue
        data, ratio = fit_webp(raw, height)
        zoom = head_zoom(data) if photo else 1.0
        name = slug(p.key)
        (out_dir / f"{name}.webp").write_bytes(data)
        author, license_name = lic
        link = _FILE_PAGE + p.file.replace(" ", "_")
        saved.append(Saved(p.key, name, ratio, {
            "player" if photo else "team": p.name,
            "author": author,
            "license": license_name,
            "licenseUrl": link,
            "source": link,
        }, zoom, not photo and mostly_dark(data)))
    return saved, skipped
