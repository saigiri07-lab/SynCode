from pathlib import Path

import pytest

from app.analysis.repository_scanner import discover_repository_files


def test_discover_repository_files(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "README.md").write_text("# Demo Project", encoding="utf-8")
    (tmp_path / "src" / "main.py").write_text("print('Hello')", encoding="utf-8")
    (tmp_path / "tests" / "test_main.py").write_text("def test_main(): pass", encoding="utf-8")

    result = discover_repository_files(str(tmp_path))
    paths = {item["path"] for item in result}

    assert "README.md" in paths
    assert str(Path("src") / "main.py") in paths
    assert str(Path("tests") / "test_main.py") in paths


def test_ignored_directories(tmp_path):
    ignored_dir = tmp_path / "venv"
    ignored_dir.mkdir()
    (ignored_dir / "ignored.py").write_text("print('ignored')", encoding="utf-8")
    (tmp_path / "main.py").write_text("print('included')", encoding="utf-8")

    result = discover_repository_files(str(tmp_path))
    paths = {item["path"] for item in result}

    assert "main.py" in paths
    assert not any("venv" in path for path in paths)


def test_invalid_repository_path():
    with pytest.raises(FileNotFoundError):
        discover_repository_files("nonexistent_repository_folder")


def test_path_is_file(tmp_path):
    file_path = tmp_path / "sample.py"
    file_path.write_text("print('test')", encoding="utf-8")
    with pytest.raises(NotADirectoryError):
        discover_repository_files(str(file_path))


def test_env_and_private_key_files_are_excluded(tmp_path):
    (tmp_path / ".env").write_text("SECRET=do-not-read", encoding="utf-8")
    (tmp_path / ".env.example").write_text("SECRET=placeholder", encoding="utf-8")
    (tmp_path / "server.pem").write_text("private material", encoding="utf-8")
    (tmp_path / "id_ed25519").write_text("private material", encoding="utf-8")
    (tmp_path / "main.py").write_text("print('safe')", encoding="utf-8")

    paths = {item["path"] for item in discover_repository_files(str(tmp_path))}

    assert paths == {"main.py"}


def test_nested_program_files_are_discovered_deterministically(tmp_path):
    (tmp_path / "src" / "nested").mkdir(parents=True)
    (tmp_path / "src" / "nested" / "worker.py").write_text("def run(): pass", encoding="utf-8")
    (tmp_path / "src" / "main.py").write_text("def main(): pass", encoding="utf-8")

    result = discover_repository_files(str(tmp_path))
    paths = [item["path"].replace("\\", "/") for item in result]

    assert paths == ["src/main.py", "src/nested/worker.py"]
