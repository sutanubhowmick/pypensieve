from test_search import add_photos, db, everything  # noqa: F401

from pypensieve.library import count_by_month, count_by_tag, find_photos, tagged, taken_in


def test_months(db, tmp_path):  # noqa: F811
    for photo_id, taken in enumerate(
        ("2019-01-01 00:00:00", "2019-12-31 23:59:59", "2018-12-31 23:59:59", None), 1
    ):
        db.execute("UPDATE photos SET taken = ? WHERE id = ?", (taken, photo_id))
    db.execute("UPDATE photos SET status = 'waiting' WHERE id = 5")
    assert count_by_month(db) == {2020: {5: 25}, 2019: {1: 1, 12: 1}, 2018: {12: 1}}
    assert list(count_by_month(db)) == [2020, 2019, 2018]
    assert taken_in(db, 2019) == [2, 1]
    assert taken_in(db, 2019, 12) == [2]
    assert taken_in(db, 2019, 2) == []
    assert taken_in(db, 2020) == list(range(30, 5, -1))


def test_tags(db):  # noqa: F811
    ids, scores, _ = everything(db)
    expected = sorted(ids[scores[:, 1] > 0.5].tolist(), reverse=True)
    assert tagged(db, "dog") == expected
    assert count_by_tag(db)["dog"] == len(expected)
    assert list(count_by_tag(db).values()) == sorted(count_by_tag(db).values(), reverse=True)
    assert tagged(db, "nothing") == []


def test_find_photos(db, tmp_path):  # noqa: F811
    assert [photo.id for photo in find_photos(db, tmp_path, [7, 999, 2])] == [7, 2]
