import pytest

import app as web


@pytest.fixture
def client():
    return web.app.test_client()


def test_home_page(client):
    page = client.get("/").text
    assert "Wardrobe Packer" in page and "Load example" in page


def test_example_works_without_internet(client, example):
    answer = client.post("/api/plan", json=example)
    assert answer.status_code == 200
    html = answer.json["html"]
    assert "What to pack" in html and "What to wear" in html and "Black wool coat" in html
    assert "weather is made up" in html
    assert html.count('class="part"') == 18
    assert html.count('class="day"') == 6 and html.count(" hidden>") == 5 and "Day <b class=\"day-number\">1</b> of 6" in html


def test_swap(client, example):
    made = client.post("/api/plan", json=example).json
    swapped = client.post("/api/swap", json={"id": made["id"], "number": 0})
    assert swapped.status_code == 200 and swapped.json["html"] != made["html"]
    assert client.post("/api/swap", json={"id": "old", "number": 0}).status_code == 409


def test_day_table(client, example):
    days = client.post("/api/days", json=example).json["days"]
    assert len(days) == 6 and days[0]["daytimes"] == ["city"] and days[1]["evenings"] == ["free", "restaurant"]


def test_moving_an_evening_moves_its_outfit(client, example):
    example["days"] = {"2027-01-24": {"evening": "restaurant"}, "2027-01-25": {"evening": "free"}}
    html = client.post("/api/plan", json=example).json["html"]
    sunday = html.split('class="day"')[1]
    assert "Something dressier for the restaurant" in sunday


def test_problems_are_shown(client, example):
    answer = client.post("/api/plan", json={"segments": []})
    assert answer.status_code == 400 and "at least one place" in answer.json["problems"][0]
    example["example"] = False
    answer = client.post("/api/plan", json=example)
    assert answer.status_code == 502 and "internet" in answer.json["problems"][0]


def test_names_are_escaped(client, example, tmp_path, monkeypatch):
    (tmp_path / "my").mkdir()
    (tmp_path / "my" / "wardrobe.csv").write_text(
        "name,category,color\n<script>x</script>,tshirt,red\nJ,jeans,blue\nS,sneakers,white\n", encoding="utf-8")
    monkeypatch.setattr(web, "DATA", tmp_path)
    example["wardrobe"] = "my"
    html = client.post("/api/plan", json=example).json["html"]
    assert "<script>" not in html and "&lt;script&gt;" in html


def test_missing_items_come_first(client, example, tmp_path, monkeypatch):
    (tmp_path / "my").mkdir()
    (tmp_path / "my" / "wardrobe.csv").write_text(
        "name,category,color\nT,tshirt,red\nJ,jeans,blue\nS,sneakers,white\n", encoding="utf-8")
    monkeypatch.setattr(web, "DATA", tmp_path)
    example["wardrobe"] = "my"
    html = client.post("/api/plan", json=example).json["html"]
    assert "Missing from your wardrobe" in html
    assert html.index("Missing from your wardrobe") < html.index('class="columns"')


def test_my_wardrobe_explains_what_to_do(client, tmp_path, monkeypatch):
    monkeypatch.setattr(web, "DATA", tmp_path)
    answer = client.get("/api/wardrobe/my")
    assert answer.status_code == 400 and "wardrobe.csv" in answer.json["problems"][0]
    assert "CSV UTF-8" in answer.json["problems"][0]


def test_page_explains_how_to_add_a_wardrobe(client):
    page = client.get("/").text
    assert "How to add my wardrobe" in page and "data/my/wardrobe.csv" in page and "CSV UTF-8" in page


def test_a_new_wardrobe_file_works_without_a_restart(client, tmp_path, monkeypatch):
    monkeypatch.setattr(web, "DATA", tmp_path)
    assert client.get("/api/wardrobe/my").status_code == 400
    (tmp_path / "my").mkdir()
    (tmp_path / "my" / "wardrobe.csv").write_text("name,category,color\nT,tshirt,red\n", encoding="utf-8")
    assert client.get("/api/wardrobe/my").json["items"] == ["T"]


def test_photos_stay_inside_their_folder(client):
    assert client.get("/photo/example/../wardrobe.csv").status_code == 404
    assert client.get("/photo/other/a.png").status_code == 404


def send(client, *files):
    import io
    return client.post("/api/upload", data={"files": [(io.BytesIO(content), name) for name, content in files]},
                       content_type="multipart/form-data")


TABLE = b"name,category,color,photo\nRed top,tshirt,red,top.png\nJeans,jeans,blue,\nShoes,sneakers,white,shoes.png\n"


def test_upload_saves_table_and_photos(client, tmp_path, monkeypatch):
    monkeypatch.setattr(web, "DATA", tmp_path)
    answer = send(client, ("wardrobe.csv", TABLE), ("top.png", b"\x89PNG photo"), ("extra.jpg", b"photo"))
    assert answer.status_code == 200 and answer.json["items"] == 3
    assert (tmp_path / "my" / "photos" / "top.png").read_bytes() == b"\x89PNG photo"
    notes = " ".join(answer.json["notes"])
    assert "Shoes" in notes and "extra.jpg" in notes
    assert client.get("/api/wardrobe/my").json["items"] == ["Red top", "Jeans", "Shoes"]


def test_upload_keeps_a_backup(client, tmp_path, monkeypatch):
    monkeypatch.setattr(web, "DATA", tmp_path)
    send(client, ("first.csv", TABLE))
    answer = send(client, ("second.csv", b"name,category,color\nCoat,coat,black\n"))
    assert "backup" in " ".join(answer.json["notes"])
    assert (tmp_path / "my" / "wardrobe_backup.csv").read_bytes() == TABLE


def test_a_table_with_problems_changes_nothing(client, tmp_path, monkeypatch):
    monkeypatch.setattr(web, "DATA", tmp_path)
    send(client, ("wardrobe.csv", TABLE))
    answer = send(client, ("wardrobe.csv", b"name,category,color\nCoat,cote,black\n"), ("new.png", b"photo"))
    assert answer.status_code == 400 and "Did you mean 'coat'" in answer.json["problems"][0]
    assert (tmp_path / "my" / "wardrobe.csv").read_bytes() == TABLE
    assert not (tmp_path / "my" / "photos" / "new.png").exists()


def test_upload_explains_wrong_files(client, tmp_path, monkeypatch):
    monkeypatch.setattr(web, "DATA", tmp_path)
    problems = " ".join(send(client, ("wardrobe.xlsx", b"PK"), ("photo.heic", b"x")).json["problems"])
    assert "one wardrobe table" in problems and "CSV UTF-8" in problems and ".heic" in problems
    assert "only one" in send(client, ("a.csv", TABLE), ("b.csv", TABLE)).json["problems"][0]


def test_upload_never_writes_outside_its_folder(client, tmp_path, monkeypatch):
    monkeypatch.setattr(web, "DATA", tmp_path / "data")
    assert send(client, ("wardrobe.csv", TABLE), ("../../evil.png", b"x")).status_code == 200
    send(client, ("wardrobe.csv", TABLE), ("..\\..\\evil2.png", b"x"))  # saved inside, or refused
    assert not list(tmp_path.glob("evil*")) and not list((tmp_path / "data").glob("evil*"))
    assert (tmp_path / "data" / "my" / "photos" / "evil.png").exists()
    answer = send(client, ("wardrobe.csv", TABLE), ("a<b>.png", b"x"))
    assert answer.status_code == 400 and "rename it" in answer.json["problems"][0]
