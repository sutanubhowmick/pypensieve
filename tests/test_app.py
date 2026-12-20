import io
import socket
from contextlib import closing
from pathlib import Path

import numpy as np
import pytest
import requests
import streamlit as st
from PIL import Image
from streamlit.testing.v1 import AppTest
from test_search import TAGS, FakeReader, add_photos, expected_caption, expected_photo

import pypensieve
from pypensieve import background, launch, search
from pypensieve.app.photo import file_size, large_view
from pypensieve.cli import main
from pypensieve.database import open_database
from pypensieve.home import prepare
from pypensieve.index import only_one

SCRIPT = Path(pypensieve.__file__).with_name("app") / "main.py"
SCORES = np.array([0.9, 0.1, 0.4, 0.6])


class FakeTagger:
    def tag_scores(self, photo):
        return SCORES


@pytest.fixture
def home(tmp_path, monkeypatch):
    home = prepare(tmp_path / "home")
    monkeypatch.setenv("PENSIEVE_HOME", str(home))
    monkeypatch.setattr("pypensieve.models.are_ready", lambda folder: True)
    monkeypatch.setattr(search, "CaptionReader", lambda models: FakeReader())
    monkeypatch.setattr(search, "Tagger", lambda models: FakeTagger())
    st.cache_resource.clear()
    yield home
    st.cache_resource.clear()


@pytest.fixture
def db(home):
    with closing(open_database(home / "pensieve.db")) as db:
        add_photos(db, 80)
        add_photos(db, 10, year=2021)
        yield db


def open_app():
    app = AppTest.from_file(SCRIPT, default_timeout=30).run()
    assert not app.exception
    return app


def press(app, label):
    next(button for button in app.button if button.label == label).click()
    app.run()
    assert not app.exception
    return app


def numbers(app):
    return app.session_state.found


def previews(app):
    return [text.value for text in app.markdown if text.value == "No preview"]


def test_search_by_caption(db):
    app = open_app()
    assert "90 photos ready" in app.caption[0].value
    assert "found" not in app.session_state
    app.text_input[0].set_value("dog on a beach")
    press(app, "Search")
    assert numbers(app) == expected_caption(db)
    assert "most similar photos come first" in " ".join(texts(app))
    assert len(previews(app)) == 24  # these photos have no thumbnails
    press(app, "Show more")
    assert len(previews(app)) == 48
    press(app, "Show more")
    press(app, "Show more")
    assert len(previews(app)) == 90
    assert "Show more" not in labels(app)
    press(app, "Search")
    assert len(previews(app)) == 24


def test_filters(db):
    app = open_app()
    assert app.selectbox[0].options == ["2021", "2020"]
    app.text_input[0].set_value("dog")
    app.selectbox[0].set_value(2021)
    app.multiselect[0].set_value(["dog"])
    press(app, "Search")
    in_year = [i for i in expected_caption(db) if i > 80]
    assert 0 < len(numbers(app)) < 10
    assert set(numbers(app)) < set(in_year)


def test_choices_survive_new_photos(db):
    """Indexing goes on while someone fills in the form."""
    app = open_app()
    app.text_input[0].set_value("dog")
    app.selectbox[0].set_value(2021)
    add_photos(db, 5, year=2022)
    press(app, "Search")
    assert len(numbers(app)) == 10


def test_search_by_photo(db):
    app = open_app()
    app.radio[0].set_value("Example photo").run()
    press(app, "Search")
    assert "Choose an example" in app.error[0].value
    file = io.BytesIO()
    Image.new("RGB", (50, 50), "red").save(file, "JPEG")
    app.file_uploader[0].upload("red.jpg", file.getvalue(), "image/jpeg")
    press(app, "Search")
    assert numbers(app) == expected_photo(db, SCORES)
    app.file_uploader[0].upload("bad.jpg", b"not a photo", "image/jpeg")
    press(app, "Search")
    assert "Cannot read the photo bad" in app.error[0].value.replace("\\", "")
    assert "found" not in app.session_state


def test_empty_caption(db):
    app = press(open_app(), "Search")
    assert "Type what you are looking for" in app.error[0].value


def test_thumbnails_and_names(db, home):
    db.execute("UPDATE photos SET path = 'a_*b*_[1].jpg', taken = NULL WHERE id = 5")
    db.execute("DELETE FROM photos WHERE id != 5")
    db.commit()
    thumbnail = home / "thumbnails" / "0" / "5.jpg"
    thumbnail.parent.mkdir(parents=True)
    Image.new("RGB", (40, 30), "red").save(thumbnail)
    app = open_app()
    app.text_input[0].set_value("dog")
    press(app, "Search")
    assert previews(app) == []
    assert app.caption[-1].value == "No date"
    assert r"a\_\*b\*\_\[1\]\.jpg" in labels(app)


def labels(app):
    return [button.label for button in app.button]


def texts(app):
    return [text.value.replace("\\", "") for text in app.markdown]


@pytest.fixture
def originals(db, tmp_path):
    """Three photos that really exist, in a folder of their own."""
    folder = tmp_path / "photos"
    folder.mkdir()
    db.execute("DELETE FROM photos WHERE id > 3")
    db.execute("UPDATE libraries SET path = ?", (str(folder),))
    for photo_id, name in ((1, "a.jpg"), (2, "b.heic"), (3, "c.png")):
        Image.new("RGB", (3000, 1000), "red").save(folder / name)
        db.execute(
            "UPDATE photos SET path = ?, width = 3000, height = 1000, size = 2500000, "
            "taken_from = 'file' WHERE id = ?",
            (name, photo_id),
        )
    db.commit()
    return folder


def open_first_photo(app):
    app.text_input[0].set_value("dog")
    press(app, "Search")
    first = app.session_state.found[0]
    next(button for button in app.button if button.key == f"photo-{first}").click()
    app.run()
    assert not app.exception
    return first


def test_photo_window(db, originals):
    app = open_app()
    first = open_first_photo(app)
    name = {1: "a.jpg", 2: "b.heic", 3: "c.png"}[first]
    assert f"**{name}**" in texts(app)
    assert "2020-05-06 07:08 (date of the file)" in texts(app)
    assert "3,000 × 1,000 pixels, 2.5 MB" in texts(app)
    assert str(originals).replace("\\", "") in texts(app)
    scores = db.execute("SELECT scores FROM features WHERE photo_id = ?", (first,)).fetchone()
    scores = np.frombuffer(scores[0], "<f2")
    tags = [TAGS[i] for i in np.argsort(-scores) if scores[i] > 0.5]
    assert (", ".join(tags) or "No tags") in texts(app)
    assert not app.warning


def test_file_size():
    assert [file_size(size) for size in (61_400, 2_500_000)] == ["61 KB", "2.5 MB"]


def test_next_photo(originals):
    app = open_app()
    open_first_photo(app)
    buttons = {button.label: button for button in app.button}
    assert buttons["Previous"].disabled and not buttons["Next"].disabled
    press(app, "Next")
    assert app.session_state.position == 1


def test_photo_window_stays_closed(originals):
    """Other clicks on the page must not open the window again."""
    app = open_app()
    open_first_photo(app)
    press(app, "Search")
    assert "Open original" not in labels(app)


def test_photo_window_without_the_original(originals):
    app = open_app()
    for file in originals.iterdir():
        file.unlink()
    open_first_photo(app)
    assert "cannot be opened" in app.warning[0].value


@pytest.mark.parametrize("name", ["a.jpg", "b.heic", "c.png"])
def test_large_view(originals, name):
    data, width, height = large_view(str(originals / name), 0)
    assert (width, height) == (1800, 600)
    with Image.open(io.BytesIO(data)) as photo:
        assert (photo.format, photo.size) == ("JPEG", (1800, 600))


@pytest.fixture
def started(monkeypatch):
    """The folders for which the worker was started. It does not really start."""
    homes = []
    monkeypatch.setattr(background, "start", homes.append)
    return homes


@pytest.fixture
def new_user(tmp_path, monkeypatch):
    """Nothing is chosen yet, and the user's own settings are not touched."""
    monkeypatch.delenv("PENSIEVE_HOME", raising=False)
    monkeypatch.setattr("pypensieve.home.SETTINGS", tmp_path / "settings.json")
    monkeypatch.setattr("pypensieve.home.DEFAULT", tmp_path / "Pensieve")
    (tmp_path / "my photos").mkdir()
    return tmp_path


def test_first_visit(new_user, started):
    app = open_app()
    assert app.header[0].value == "Welcome"
    app.text_input[0].set_value(f"'{new_user / 'my photos'}' ")  # as copied in Finder
    press(app, "Start")
    home = new_user / "Pensieve"
    assert started == [home]
    with closing(open_database(home / "pensieve.db")) as db:
        assert db.execute("SELECT path FROM libraries").fetchone()[0] == str(new_user / "my photos")
    assert [metric.label for metric in app.metric][0] == "Ready"  # the Library screen opened
    switch(app, "timeline")
    assert "No photos are ready yet" in app.error[0].value


def test_wrong_folders(new_user, started):
    app = open_app()
    for photos, message in {
        "": "Type your photo folder",
        "Pictures": "full path",
        str(new_user / "nowhere"): "not found",
    }.items():
        app.text_input[0].set_value(photos)
        press(app, "Start")
        assert message in app.error[0].value
    assert not (new_user / "Pensieve").exists()
    app.text_input[0].set_value(str(new_user / "my photos"))
    app.text_input[1].set_value(str(new_user / "Dropbox" / "Pensieve"))
    press(app, "Start")
    assert "press Start again" in app.error[0].value
    assert started == [] and not (new_user / "Dropbox").exists()
    press(app, "Start")
    assert started == [new_user / "Dropbox" / "Pensieve"]


def test_missing_pensieve_folder(new_user):
    (new_user / "settings.json").write_text('{"home": "/nowhere/Pensieve"}')
    assert "folder is missing" in open_app().error[0].value


def library_screen(home, step, **numbers):
    background.write(home, step, **numbers)
    return switch(open_app(), "library")


def test_library_screen(db, home, started):
    db.execute("UPDATE photos SET status = 'waiting' WHERE id < 4")
    db.execute("UPDATE photos SET status = 'failed', error = 'broken' WHERE id = 5")
    db.commit()
    app = library_screen(home, "paused")
    assert [metric.value for metric in app.metric] == ["86", "3", "1"]
    assert "Paused" in app.info[0].value
    assert any("broken" in text for text in texts(app))
    press(app, "Continue")
    assert started == [home]


def test_library_is_up_to_date(db, home, started):
    app = library_screen(home, "finished", new=2, changed=0, removed=1, closed=["/secret"])
    assert "2 new, 0 changed and 1 removed" in app.success[0].value
    assert "/secret" in texts(app)
    press(app, "Look for new and changed photos")
    assert started == [home]


@pytest.mark.parametrize(
    "step, numbers",
    [
        ("starting", {}),
        ("listing", {"count": 1200}),
        ("checking", {"done": 0, "total": 100}),
        ("downloading", {"done": 50, "total": 100, "left": None}),
        ("downloading", {"done": 50, "total": 100, "left": 90.0}),
        ("loading", {}),
        ("photos", {"done": 1, "total": 10, "left": 50.0}),
        ("photos", {"done": 9, "total": 10, "left": 7500.0}),
    ],
)
def test_progress(db, home, step, numbers):
    with only_one(home):  # as the worker does
        app = library_screen(home, step, **numbers)
        assert "Continue" not in labels(app)
        press(app, "Pause")
        assert "Pausing" in app.info[0].value
    assert (home / background.PAUSE).exists()


def test_interrupted_and_failed(db, home):
    app = library_screen(home, "photos", done=1, total=2, left=1.0)  # nobody has the lock
    assert "interrupted" in app.warning[0].value
    app = library_screen(home, "failed", error="No space")
    assert "No space" in app.error[0].value
    with only_one(home):
        app = library_screen(home, "paused")
        assert "another window" in app.info[0].value
        assert not {"Pause", "Continue"} & set(labels(app))


def test_missing_models(db, monkeypatch):
    monkeypatch.setattr("pypensieve.models.are_ready", lambda folder: False)
    app = open_app()
    assert "models are missing" in app.error[0].value
    assert len(shown_photos(switch(app, "timeline"))) == 10  # browsing needs no models


def test_the_server(home):
    with closing(socket.socket()) as busy:  # the usual port is taken
        busy.bind((launch.ADDRESS, 0))
        busy.listen()
        launch_port, launch.PORT = launch.PORT, busy.getsockname()[1]
        try:
            server, url = launch.start()
        finally:
            launch.PORT = launch_port
    try:
        assert url.startswith("http://127.0.0.1:")
        assert "<title>" in requests.get(url, timeout=10).text
    finally:
        launch.stop(server)
    assert server.poll() is not None


def test_server_that_cannot_start(monkeypatch, capsys):
    monkeypatch.setattr(launch, "SCRIPT", Path("missing.py"))
    assert main([]) == 1
    assert "could not start" in capsys.readouterr().err


def pills(app, start):
    return next(pills for pills in app.pills if pills.label.startswith(start))


def switch(app, screen):
    app.switch_page(f"screens/{screen}.py").run()
    assert not app.exception
    return app


def shown_photos(app):
    keys = [button.key for button in app.button if button.key]
    return [int(key.removeprefix("photo-")) for key in keys if key.startswith("photo-")]


def test_timeline(db):
    db.execute("UPDATE photos SET taken = '2021-12-31 23:59:59' WHERE id = 3")
    db.commit()
    app = switch(open_app(), "timeline")
    assert pills(app, "Year").options == ["2021 (11)", "2020 (79)"]
    assert shown_photos(app) == [3, *range(90, 80, -1)]  # the newest year, newest first
    pills(app, "Month").set_value(12).run()
    assert shown_photos(app) == [3]
    pills(app, "Year").set_value(2020).run()
    assert len(shown_photos(app)) == 24
    assert press(app, "Show more") and len(shown_photos(app)) == 48


def test_tags(db):
    app = switch(open_app(), "tags")
    options = pills(app, "4 tags").options
    counts = dict(
        db.execute("SELECT name, count(*) FROM photo_tags JOIN tags ON id = tag_id GROUP BY id")
    )
    assert options == sorted(
        (f"{name} ({count})" for name, count in counts.items()),
        key=lambda text: (-int(text.split("(")[1][:-1]), text),
    )
    app.text_input[0].set_value("PALM").run()
    pills(app, "1 tags").set_value("Palm tree").run()
    ids = [row[0] for row in db.execute("SELECT photo_id FROM photo_tags WHERE tag_id = 3")]
    assert shown_photos(app) == sorted(ids, reverse=True)[:24]
    app.text_input[0].set_value("zebra").run()
    assert "None of your photos" in app.info[0].value


def test_search_is_remembered(db):
    """Another screen and back: the results and the form are still there."""
    app = open_app()
    app.text_input[0].set_value("dog on a beach")
    app.multiselect[0].set_value(["dog"])
    press(app, "Search")
    found = numbers(app)
    switch(app, "timeline")
    switch(app, "search")
    assert shown_photos(app) == found[:24]
    assert app.text_input[0].value == "dog on a beach"
    assert app.multiselect[0].value == ["dog"]


def test_chosen_tag_disappears(db):
    app = open_app()
    app.multiselect[0].set_value(["car"])
    app.text_input[0].set_value("dog")
    press(app, "Search")
    switch(app, "tags")
    db.execute("DELETE FROM photo_tags WHERE tag_id = 2")
    db.commit()
    switch(app, "search")


def test_window_after_the_list_changed(db):
    """New photos at the front of the list must not open the wrong photo."""
    app = switch(open_app(), "timeline")
    button = next(button for button in app.button if button.key == "photo-85")
    db.execute("UPDATE photos SET taken = '2021-12-31 23:59:59' WHERE id = 3")
    db.commit()
    button.click()
    app.run()
    assert app.session_state.position == 6


def tick(app, photo_id):
    next(box for box in app.checkbox if box.key == f"select-{photo_id}").set_value(
        photo_id not in app.session_state.selected
    ).run()
    assert not app.exception


def test_selection_is_kept(db):
    """Across screens and lists, also for photos that are not on the screen."""
    app = switch(open_app(), "timeline")
    assert "Copy to a folder" not in labels(app)
    tick(app, 85)
    tick(app, 90)
    tick(app, 90)
    pills(app, "Year").set_value(2020).run()
    tick(app, 80)
    assert "2 selected" in texts(app)
    switch(app, "tags")
    switch(app, "timeline")
    assert app.session_state.selected == [85, 80]
    pills(app, "Year").set_value(2021).run()
    assert [box.key for box in app.checkbox if box.value] == ["select-85"]
    press(app, "Select all shown")
    assert sorted(app.session_state.selected) == list(range(80, 91))
    press(app, "Clear selection")
    assert not any(box.value for box in app.checkbox)
    assert "Copy to a folder" not in labels(app)


def test_copy_to_a_folder(originals, tmp_path, monkeypatch):
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    app = switch(open_app(), "timeline")
    press(app, "Select all shown")
    press(app, "Copy to a folder")
    assert "Copy 3 selected" in " ".join(texts(app))
    assert app.text_input[0].value == str(tmp_path / "Desktop" / "Pensieve copies")


def test_copy_function(home, originals, tmp_path, monkeypatch):
    def script(home, folder):
        import streamlit as st

        from pypensieve.app.selection import copy
        from pypensieve.app.text import plain
        from pypensieve.errors import PensieveError

        st.session_state.selected = [3, 1]
        try:
            st.session_state.copied = copy(home, folder)
        except PensieveError as error:
            st.error(plain(str(error)))

    target = tmp_path / "copies"
    app = AppTest.from_function(script, args=(home, str(target))).run()
    assert not app.exception
    assert app.session_state.copied[1].copied == 2
    assert sorted(path.name for path in target.iterdir()) == ["a.jpg", "c.png"]
    for wrong, message in {str(originals / "x"): "outside", "copies": "full path"}.items():
        app = AppTest.from_function(script, args=(home, wrong)).run()
        assert message in app.error[0].value
        assert not app.get("progress")  # the bar must not stay next to the message
    assert not (originals / "x").exists()
