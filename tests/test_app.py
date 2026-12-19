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


def test_my_wardrobe_explains_what_to_do(client, tmp_path, monkeypatch):
    monkeypatch.setattr(web, "DATA", tmp_path)
    answer = client.get("/api/wardrobe/my")
    assert answer.status_code == 400 and "wardrobe.csv" in answer.json["problems"][0]


def test_photos_stay_inside_their_folder(client):
    assert client.get("/photo/example/../wardrobe.csv").status_code == 404
    assert client.get("/photo/other/a.png").status_code == 404
