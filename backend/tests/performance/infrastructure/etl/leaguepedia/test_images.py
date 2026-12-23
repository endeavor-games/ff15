from __future__ import annotations

import io

import httpx
from PIL import Image

from scripts.etl_leaguepedia_images.__main__ import group_handles, main, render_data
from src.performance.infrastructure.etl.leaguepedia.cargo_client import CargoClient
from src.performance.infrastructure.etl.leaguepedia.images import (
    Picked,
    Saved,
    file_key,
    fit_webp,
    head_zoom,
    license_of,
    mostly_dark,
    pick_headshot,
    pick_logos,
    pick_photos,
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


def _cutout(head_width: int) -> bytes:
    """Recorte 100x100 com fundo transparente e um busto de `head_width` px de largura."""
    img = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
    img.paste((200, 150, 120, 255), ((100 - head_width) // 2, 10, (100 + head_width) // 2, 100))
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


def _logo(color: tuple[int, int, int]) -> bytes:
    img = Image.new("RGBA", (40, 20), (0, 0, 0, 0))
    img.paste((*color, 255), (5, 5, 35, 15))
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


def test_mostly_dark_flags_black_logos_and_ignores_the_transparent_background():
    assert mostly_dark(_logo((10, 10, 10)))
    assert mostly_dark(_logo((0, 0, 170)))  # azul-escuro da DRX some no fundo
    assert not mostly_dark(_logo((230, 0, 30)))  # vermelho do T1 aparece no fundo escuro
    ts = render_data([Saved("g2", "g2", 2.6, {"team": "G2"}, dark=True)],
                     kind="logos", folder="logos", extra={})
    assert '"dark": true' in ts


def test_head_zoom_evens_out_how_close_each_photo_is_cropped():
    assert head_zoom(_cutout(46)) == 1.0
    assert head_zoom(_cutout(60)) < 1.0 < head_zoom(_cutout(36))
    assert head_zoom(_cutout(100)) == 0.75  # limite: não encolhe demais
    assert head_zoom(_png(80, 60)) == 1.0  # sem fundo transparente


def test_license_and_person_come_from_the_file_page():
    assert license_of(FAKER_PAGE) == ("Riot Games", "direitos da Riot Games")
    assert license_of("== License ==\n{{Copyright fairuse}}")[1] == "direitos reservados, uso justo"
    assert license_of("== Licensing ==\n{{EsportsFairuse}}")[1] == "direitos reservados, uso justo"
    assert license_of("== Summary ==\nfoto") is None
    assert pictured(FAKER_PAGE) == "Faker"
    assert pictured("{{PlayerImageMetadata\n|playerlink=Chovy\n}}") == "Chovy"


def test_pick_headshot_needs_a_photo_from_one_of_his_teams():
    rows = [{"FileName": "G2 Caps 2026.png", "Team": "G2 Esports"},
            {"FileName": "FNC Caps 2018.png", "Team": "Fnatic"}]
    assert pick_headshot(rows, {"fnatic"})["FileName"] == "G2 Caps 2026.png"
    assert pick_headshot(rows, {"T1"}) is None  # homônimo: não é o nosso jogador
    assert pick_headshot([], {"T1"}) is None
    assert pick_headshot([{"Team": "Evil Geniuses.NA"}], {"Evil Geniuses"})
    assert pick_headshot([{"Team": "FearX"}], {"FearX"})  # banco com o nome antigo


def _fake_client(texts: dict[str, str]) -> CargoClient:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "img.test":
            return httpx.Response(403)  # o CDN barrando robôs
        titles = request.url.params["titles"].split("|")
        return httpx.Response(200, json={"query": {"pages": {
            str(i): {"title": t, "imageinfo": [{"url": f"https://img.test/{t}", "sha1": "h-" + t,
                                                   "width": 200, "height": 100}],
                     "revisions": [{"slots": {"main": {"*": texts[t]}}}]}
            for i, t in enumerate(titles) if t in texts}}})

    return CargoClient(transport=httpx.MockTransport(handler),
                       rate_limiter=RateLimiter(0.0, now=lambda: 0.0, sleep=lambda s: None))


def test_files_downloaded_by_hand_are_matched_by_sha1(tmp_path):
    client = _fake_client({"File:A.png": FAKER_PAGE, "File:B.png": FAKER_PAGE})
    picked = [Picked("faker", "Faker", "A.png"), Picked("faker2", "Faker", "B.png")]

    wanted: list[str] = []
    assert save_all(client, picked, tmp_path, 100, photo=True, wanted=wanted)[0] == []
    assert wanted == ["https://img.test/File:A.png", "https://img.test/File:B.png"]

    saved, skipped = save_all(client, picked, tmp_path, 100, photo=True,
                              local={"h-File:A.png": _png(200, 100)})
    assert [s.key for s in saved] == ["faker"] and (tmp_path / "faker.webp").exists()
    assert skipped == ["Faker: B.png não está na pasta"]

    saved, skipped = save_all(client, picked[:1], tmp_path, 100, photo=True)
    assert saved == [] and "recusado (403)" in skipped[0]


def test_file_whose_sha1_changed_on_the_cdn_is_matched_by_name_and_size(tmp_path):
    client = _fake_client({"File:T1 Faker.png": FAKER_PAGE})
    picked = [Picked("faker", "Faker", "T1 Faker.png")]
    assert file_key("T1_Faker (1).png") == file_key("T1 Faker.png")

    saved, _ = save_all(client, picked, tmp_path, 100, photo=True,
                        local={"name:" + file_key("T1_Faker (1).png"): _png(200, 100)})
    assert [s.key for s in saved] == ["faker"]
    saved, skipped = save_all(client, picked, tmp_path, 100, photo=True,
                              local={"name:" + file_key("T1_Faker.png"): _png(50, 50)})
    assert saved == [] and "não está na pasta" in skipped[0]  # outro tamanho: outra imagem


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
            str(i): {"title": t, "imageinfo": [{"url": f"https://img.test/{t}", "sha1": t}],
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
    assert '  "faker": {"src": "/fotos/faker.webp", "ratio": 1.26, "x": 0.5, "zoom": 1.0, "credit": {"player": "Faker"}},' in ts


def test_cli_requires_a_scope():
    import pytest

    with pytest.raises(SystemExit, match="--all"):
        main([])


def test_pick_photos_keeps_the_only_page_with_a_photo_from_his_team():
    class Client:
        def query(self, tables, fields, *, where=None, order_by=None, join_on=None):
            return [
                {"FileName": "HLE Viper 2025.png", "Link": "Viper (Park Do-hyeon)", "Team": "Hanwha Life Esports"},
                {"FileName": "X Viper 2019.png", "Link": "Viper (He Hao)", "Team": "Other"},
                {"FileName": "A Doran.png", "Link": "Doran (A)", "Team": "T1"},
                {"FileName": "B Doran.png", "Link": "Doran (B)", "Team": "T1"},
            ]

    picked, skipped = pick_photos(Client(), [
        ("Viper", ["Viper (He Hao)", "Viper (Park Do-hyeon)"], {"Hanwha Life Esports"}),
        ("Doran", ["Doran (A)", "Doran (B)"], {"T1"}),
    ])
    assert picked == [Picked("viper", "Viper (Park Do-hyeon)", "HLE Viper 2025.png")]
    assert "mais de uma página" in skipped[0]


def test_same_person_under_two_handle_casings_is_one_photo_target():
    groups, skipped = group_handles(
        {1: "Cariok", 2: "CarioK", 3: "Viper", 4: "viper"},
        {1: "Marcos Santos", 2: "Marcos Santos", 3: "Park Do-hyeon", 4: "Lee Jae-won"},
    )
    assert groups == {"cariok": [1, 2]}
    assert skipped == ["Viper: handle de 2 jogadores"]


def test_pick_logos_takes_the_square_mark_and_guesses_it_when_teams_has_no_image():
    class Client:
        def query(self, tables, fields, *, where=None, order_by=None, join_on=None):
            return [
                {"Name": "Fnatic", "OverviewPage": "Fnatic", "Image": "Fnaticlogo profile.png"},
                {"Name": "Gen.G", "OverviewPage": "Gen.G", "Image": "Gen.Glogo square.png"},
                {"Name": "DRX", "OverviewPage": "DRX", "Image": ""},
            ]

    picked, skipped = pick_logos(Client(), ["Fnatic", "Gen.G", "DRX", "Los Grandes"])
    assert [(p.key, p.file) for p in picked] == [
        ("fnatic", "Fnaticlogo square.png"),
        ("gen.g", "Gen.Glogo square.png"),
        ("drx", "DRXlogo square.png"),
        ("los grandes", "Los Grandeslogo square.png"),
    ]
    assert skipped == []


def test_pick_logos_prefers_the_exact_name_over_a_case_twin():
    class Client:
        def query(self, tables, fields, *, where=None, order_by=None, join_on=None):
            return [
                {"Name": "paiN Gaming", "OverviewPage": "PaiN Gaming", "Image": "PaiN Gaminglogo square.png"},
                {"Name": "Pain Gaming", "OverviewPage": "PainGaming", "Image": "PainGamingsquare.png"},
            ]

    picked, _ = pick_logos(Client(), ["paiN Gaming"])
    assert picked[0].file == "PaiN Gaminglogo square.png"


def test_file_key_matches_the_webp_the_cdn_sends_with_an_encoded_name():
    assert file_key("Anyone%27s_Legendlogo_square.webp") == file_key("Anyone's Legendlogo square.png")


def test_a_redirected_logo_is_matched_by_the_file_name_in_its_url(tmp_path):
    class Client:  # "MAD Lionslogo square.png" redireciona para o arquivo do MAD Lions KOI
        def file_pages(self, titles):
            return {"File:MAD Lionslogo square.png": {
                "url": "https://cdn.test/images/8/84/MAD_Lions_KOIlogo_square.png/revision/latest?cb=1",
                "sha1": "x", "size": (200, 100), "text": "#REDIRECT"}}

    picked = [Picked("mad lions koi", "MAD Lions KOI", "MAD Lionslogo square.png")]
    saved, _ = save_all(Client(), picked, tmp_path, 100, photo=False,
                        local={"name:" + file_key("MAD_Lions_KOIlogo_square.webp"): _png(200, 100)})
    assert [s.key for s in saved] == ["mad lions koi"]
