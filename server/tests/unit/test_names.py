"""Names compare through name_key only (plan 005 D10.4); find_name_clashes is the rule of migration 0005 and
`names check` (D5.5)."""

import unicodedata

from app.shared.names import Entry, find_name_clashes, name_key


def test_name_key_ignores_case_and_unicode_form() -> None:
    assert name_key("Logs/FITS-782") == name_key("logs/fits-782") == "logs/fits-782"
    nfd = unicodedata.normalize("NFD", "Café")
    assert nfd != "Café" and name_key(nfd) == name_key("CAFÉ") == "café"
    assert name_key("Straße") == name_key("STRASSE")  # casefold, not lower()
    assert name_key("plain/ascii-1.md") == "plain/ascii-1.md"


def _e(path: str, kind: str = "folder", project: str = "p") -> Entry:
    return Entry(project, path, kind)


def test_two_spellings_of_a_folder_clash() -> None:
    assert find_name_clashes([_e("Logs"), _e("docs"), _e("logs")]) == [(_e("Logs"), _e("logs"))]


def test_two_spellings_of_a_file_clash() -> None:
    a, b = _e("Notes/A.md", "file"), _e("notes/a.MD", "file")
    assert find_name_clashes([a, b]) == [(a, b)]


def test_a_folder_and_a_file_with_one_name_clash() -> None:
    folder, file = _e("Logs/run"), _e("logs/RUN", "file")
    assert find_name_clashes([folder, file]) == [(folder, file)]
    assert folder.label() == "Logs/run/ (folder)" and file.label() == "logs/RUN (file)"


def test_three_spellings_pair_with_the_first() -> None:
    a, b, c = _e("A"), _e("a"), _e("A", "file")
    assert find_name_clashes([a, b, c]) == [(a, b), (a, c)]


def test_root_and_other_projects_never_clash() -> None:
    assert find_name_clashes([_e(""), _e("", "folder"), _e("Logs", project="p"), _e("logs", project="q")]) == []


def test_no_clash() -> None:
    assert find_name_clashes([_e("Logs"), _e("Logs/a.md", "file"), _e("docs")]) == []
