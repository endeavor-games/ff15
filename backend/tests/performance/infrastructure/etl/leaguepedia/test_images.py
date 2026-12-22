from __future__ import annotations

import io

import httpx
from PIL import Image

from scripts.etl_leaguepedia_images.__main__ import main, render_data
from src.performance.infrastructure.etl.leaguepedia.cargo_client import CargoClient
from src.performance.infrastructure.etl.leaguepedia.images import (
    Picked,
    Saved,
    fit_webp,
    license_of,
    pick_headshot,
    pictured,
    save_all,
)
from src.performance.infrastructure.etl.rate_limiter import RateLimiter

FAKER_PAGE = """== Summary ==
{{PlayerImageMetadata
|player=Faker
|team=T1
|imagetype=Headshot
}}
== Licensing ==
{{Copyright game}}
[[Category:Player Images - South Korea]]"""


def _png(w: int, h: int) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (w, h), "white").save(out, "PNG")
    return out.getvalue()


def test_fit_webp_reduces_keeping_proportion_and_never_enlarges():
    data, ratio = fit_webp(_png(784, 621), 300)
    img = Image.open(io.BytesIO(data))
    assert img.format == "WEBP" and img.height == 300
    assert abs(img.width / img.height - 784 / 621) < 0.005
    assert ratio == round(img.width / img.height, 4)

    small = Image.open(io.BytesIO(fit_webp(_png(80, 60), 300)[0]))
    assert small.size == (80, 60)


def test_license_and_person_come_from_the_file_page():
    assert license_of(FAKER_PAGE) == ("Riot Games", "direitos da Riot Games")
    assert license_of("== License ==\n{{Copyright fairuse}}")[1] == "direitos reservados, uso justo"
    assert license_of("== Summary ==\nfoto") is None
    assert pictured(FAKER_PAGE) == "Faker"
    assert pictured("{{PlayerImageMetadata\n|playerlink=Chovy\n}}") == "Chovy"


def test_pick_headshot_needs_a_photo_from_one_of_his_teams():
    rows = [{"FileName": "G2 Caps 2026.png", "Team": "G2 Esports"},
            {"FileName": "FNC Caps 2018.png", "Team": "Fnatic"}]
    assert pick_headshot(rows, {"fnatic"})["FileName"] == "G2 Caps 2026.png"
    assert pick_headshot(rows, {"T1"}) is None  # homônimo: não é o nosso jogador
    assert pick_headshot([], {"T1"}) is None


def test_save_all_skips_files_of_someone_else_or_without_license(tmp_path):
    texts = {
        "File:T1 Faker.png": FAKER_PAGE,
        "File:Other.png": FAKER_PAGE.replace("player=Faker", "player=Faker (Jr)"),
        "File:NoLicense.png": "{{PlayerImageMetadata\n|player=Keria\n}}",
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "img.test":
            return httpx.Response(200, content=_png(400, 300))
        titles = request.url.params["titles"].split("|")
        return httpx.Response(200, json={"query": {"pages": {
            str(i): {"title": t, "imageinfo": [{"url": "https://img.test/x.png"}],
                     "revisions": [{"slots": {"main": {"*": texts[t]}}}]}
            for i, t in enumerate(titles) if t in texts}}})

    client = CargoClient(transport=httpx.MockTransport(handler),
                         rate_limiter=RateLimiter(0.0, now=lambda: 0.0, sleep=lambda s: None))
    saved, skipped = save_all(client, [
        Picked("faker", "Faker", "T1 Faker.png"),
        Picked("faker2", "Faker", "Other.png"),
        Picked("keria", "Keria", "NoLicense.png"),
        Picked("gone", "Gone", "Missing.png"),
    ], tmp_path, 150, photo=True)

    assert [s.key for s in saved] == ["faker"]
    assert (tmp_path / "faker.webp").exists()
    assert saved[0].credit["licenseUrl"] == "https://lol.fandom.com/wiki/File:T1_Faker.png"
    assert len(skipped) == 3


def test_render_data_writes_one_line_per_file():
    ts = render_data([Saved("faker", "faker", 1.26, {"player": "Faker"})],
                     kind="photos", folder="fotos", extra={"x": 0.5})
    assert 'import type { Photo } from "./photos.ts";' in ts
    assert '  "faker": {"src": "/fotos/faker.webp", "ratio": 1.26, "x": 0.5, "credit": {"player": "Faker"}},' in ts


def test_cli_requires_a_scope():
    import pytest

    with pytest.raises(SystemExit, match="--all"):
        main([])
