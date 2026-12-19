import pytest
from conftest import ROOT

from wardrobe import CLO, WardrobeError, find_color, load_categories, load_wardrobe


def save(tmp_path, text, encoding="utf-8"):
    path = tmp_path / "wardrobe.csv"
    path.write_bytes(text.encode(encoding))
    return path


def problems(tmp_path, text):
    with pytest.raises(WardrobeError) as error:
        load_wardrobe(save(tmp_path, text))
    return "\n".join(error.value.problems)


def test_example_is_correct(wardrobe):
    assert len(wardrobe) > 25
    assert len({item.name for item in wardrobe}) == len(wardrobe)


def test_usual_values_fill_empty_columns(tmp_path):
    coat, = load_wardrobe(save(tmp_path, "name,category,color\nMy coat,coat,black\n"))
    assert (coat.clo, coat.formality, coat.windproof, coat.pattern) == (CLO[5], 2, False, "plain")


def test_own_values_win(tmp_path):
    coat, = load_wardrobe(save(tmp_path, "name,category,color,warmth,windproof,rain,favorite\nC,coat,black,4,yes,1,yes\n"))
    assert (coat.clo, coat.windproof, coat.rain, coat.favorite) == (CLO[4], True, 1, True)


def test_excel_files_with_semicolons_and_hebrew(tmp_path):
    text = "name;category;color\nמעיל שחור;coat;black\n"
    for encoding in ("utf-8", "utf-8-sig", "cp1255"):
        item, = load_wardrobe(save(tmp_path, text, encoding))
        assert item.name == "מעיל שחור"


def test_messages_name_the_row_and_the_values(tmp_path):
    text = problems(tmp_path, "name,category,color,warmth\nA,cote,red,\nB,coat,red,9\n,coat,red,\nB,coat,red,\n")
    assert "Row 2" in text and "Did you mean 'coat'" in text
    assert "Row 3" in text and "1, 2, 3, 4, 5" in text
    assert "Row 4: 'name' is empty." in text
    assert "Row 5" in text and "already in row 3" in text


def test_missing_column_and_empty_table(tmp_path):
    assert "Missing: color" in problems(tmp_path, "name,category\nA,coat\n")
    assert "no items yet" in problems(tmp_path, "name,category,color\n")


def test_excel_workbook_gets_a_clear_message(tmp_path):
    path = tmp_path / "wardrobe.csv"
    path.write_bytes(b"PK\x03\x04 something")
    with pytest.raises(WardrobeError, match="Save As"):
        load_wardrobe(path)


def test_missing_photo_is_not_an_error(tmp_path):
    item, = load_wardrobe(save(tmp_path, "name,category,color,photo\nA,coat,red,no.png\n"), tmp_path)
    assert item.photo == ""


def test_colors():
    assert find_color("Bright Red") == find_color("red")
    assert find_color("red")[1] and not find_color("navy")[1]
    assert not find_color("something strange")[1]


def test_every_category_has_a_drawing():
    from jinja2 import Environment, FileSystemLoader
    module = Environment(loader=FileSystemLoader(ROOT / "templates")).get_template("drawing.html").module
    assert set(load_categories()) == set(module.shapes)
