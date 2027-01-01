"""Lists, covers and settings survive saving, mistakes and damaged files."""

import io
import json
import re
import sys
from pathlib import Path

import pytest
from PIL import Image

from ovation import store as store_module
from ovation.store import Store, StoreError

ID = "a" * 32


def picture(size=(200, 300), mode="RGB", kind="PNG", **extra):
    out = io.BytesIO()
    Image.new(mode, size, 120).save(out, kind, **extra)
    return out.getvalue()


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "Ovation-data")


def sample(n=3, **extra):
    return {"name": "Best of the year", "items": [{"title": f"Title {i}"} for i in range(n)], **extra}


def test_list_is_still_there_after_reopening(store):
    store.save_list(ID, sample(design="full-house", nums=False, top=5))
    again = Store(store.folder).all_lists()[0]
    assert [i["title"] for i in again["items"]] == ["Title 0", "Title 1", "Title 2"]
    assert (again["design"], again["nums"], again["top"]) == ("full-house", False, 5)


def test_new_looks_are_kept_and_old_lists_look_the_same(store):
    old = store.save_list(ID, sample())
    assert (old["design"], old["font"], old["bare"]) == ("headliner", "original", None)
    store.save_list(ID, sample(design="grand-tier", font="oswald", bare=True))
    again = Store(store.folder).all_lists()[0]
    assert (again["design"], again["font"], again["bare"]) == ("grand-tier", "oswald", True)
    odd = store.save_list(ID, sample(design="nope", font="nope", bare="yes"))
    assert (odd["design"], odd["font"], odd["bare"]) == ("headliner", "original", None)


def test_every_look_in_the_window_can_be_saved():
    static = Path(store_module.__file__).parent / "static"
    page, engine = (static / "app.js").read_text("utf-8"), (static / "engine.js").read_text("utf-8")
    keys = lambda name: tuple(re.findall(r"\['([a-z-]+)','", re.search(rf"const {name}=\[(\[.*?\])\];", page)[1]))
    assert keys("DS") == store_module.DESIGNS
    assert keys("FN") == store_module.FONTS
    fonts = re.search(r"const FONTS=\{(.*?)\};", engine)[1]
    assert tuple(re.findall(r"(\w+):", fonts)) == store_module.FONTS


def test_a_list_can_grow_past_ten(store):
    first = store.save_list(ID, sample(10))
    first["items"].append({"title": "Found in November"})
    store.save_list(ID, first)
    saved = store.all_lists()[0]
    assert len(saved["items"]) == 11
    assert saved["created"] == first["created"]


def test_saving_what_was_read_changes_nothing(store):
    store.save_list(ID, sample())
    path = store.lists / f"{ID}.json"
    before = path.read_bytes()
    store.save_list(ID, store.all_lists()[0])
    assert path.read_bytes() == before


def test_unsafe_values_are_cleaned(store):
    saved = store.save_list(ID, {"items": [{"title": 5, "cover": "../../x.jpg", "r": 99}, "junk"], "top": 99})
    assert len(saved["items"]) == 1
    assert saved["items"][0]["title"] == ""
    assert saved["items"][0]["cover"] is None
    assert saved["items"][0]["r"] == 1.8
    assert saved["top"] == 10


@pytest.mark.parametrize("bad", ["../escape", "", "A" * 32, "a" * 31])
def test_list_names_cannot_leave_the_folder(store, bad):
    with pytest.raises(StoreError):
        store.save_list(bad, sample())


@pytest.mark.parametrize("text", ["{half a file", "[]", '{"items": 4}', '{"items": [], "schema_version": 99}'])
def test_unreadable_list_is_kept_and_reported(store, text):
    path = store.lists / f"{ID}.json"
    path.write_text(text)
    assert store.all_lists() == []
    assert ID in store.notices[0]
    assert path.read_text() == text


def test_list_with_a_bom_opens(store):
    (store.lists / f"{ID}.json").write_text(json.dumps(sample()), encoding="utf-8-sig")
    assert len(store.all_lists()) == 1


def test_undo_delete_restores_the_same_bytes(store, monkeypatch):
    trashed = []
    monkeypatch.setattr(store_module, "send2trash", lambda p: (trashed.append(p), Path(p).unlink()))
    store.save_list(ID, sample())
    path = store.lists / f"{ID}.json"
    before = path.read_bytes()
    store.delete_list(ID)
    assert trashed == [str(path)]
    assert not path.exists()
    store.restore_list(ID)
    assert path.read_bytes() == before


def test_undo_never_replaces_a_newer_file(store, monkeypatch):
    monkeypatch.setattr(store_module, "send2trash", lambda p: Path(p).unlink())
    store.save_list(ID, sample())
    store.delete_list(ID)
    store.save_list(ID, sample(name="Newer"))
    with pytest.raises(StoreError):
        store.restore_list(ID)
    assert store.all_lists()[0]["name"] == "Newer"


def test_covers_are_checked_and_shrunk(store):
    made = store.add_cover(picture((3000, 4500)))
    with Image.open(store.covers / made["cover"]) as im:
        assert im.size == (1333, 2000)
    assert made["r"] == pytest.approx(2 / 3, abs=0.01)
    assert store.add_cover(picture((40, 60), "RGBA"))["cover"].endswith(".png")
    with pytest.raises(StoreError):
        store.add_cover(b"not an image")
    with pytest.raises(StoreError):
        store.add_cover(picture((1, 1)))


def test_sideways_photo_is_turned_upright(store):
    exif = Image.Exif()
    exif[0x0112] = 6
    assert store.add_cover(picture((300, 200), kind="JPEG", exif=exif))["r"] == pytest.approx(2 / 3, abs=0.01)


def test_broken_settings_are_copied_before_reset(store):
    store.settings_file.write_text("{oops")
    again = Store(store.folder)
    assert next(store.folder.glob("settings.broken-*.json")).read_text() == "{oops"
    assert "reset" in again.notices[0]
    again.all_lists()
    assert "reset" in again.notices[0]


@pytest.mark.skipif(sys.platform == "win32", reason="Windows ignores folder permissions set this way")
def test_read_only_folder_is_explained(tmp_path):
    tmp_path.chmod(0o500)
    try:
        with pytest.raises(StoreError, match="can't save"):
            Store(tmp_path / "Ovation-data")
    finally:
        tmp_path.chmod(0o700)
