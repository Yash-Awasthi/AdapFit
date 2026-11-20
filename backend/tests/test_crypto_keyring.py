"""Crypto module gaps: bad key specs, the production guard, and the key-file race.

These are the branches a running server reaches only when its configuration is
wrong, which is exactly when the error message matters.
"""

import os
import stat
import sys

import pytest

from app.core import crypto


# keyring() is cached for the life of the process, which is right for a server and
# wrong for tests that change the environment between cases.
@pytest.fixture(autouse=True)
def _fresh_keyring():
    crypto.keyring.cache_clear()
    yield
    crypto.keyring.cache_clear()


def test_a_key_spec_entry_must_be_id_and_32_bytes(monkeypatch):
    monkeypatch.setenv("DATA_ENCRYPTION_KEYS", "short:AAAA")
    with pytest.raises(ValueError, match="32 bytes"):
        crypto.keyring()


def test_a_key_spec_entry_must_have_an_id(monkeypatch):
    monkeypatch.setenv("DATA_ENCRYPTION_KEYS", ":" + "A" * 44)
    with pytest.raises(ValueError, match="id:base64"):
        crypto.keyring()


def test_a_key_id_longer_than_32_characters_is_refused(monkeypatch):
    monkeypatch.setenv("DATA_ENCRYPTION_KEYS", "k" * 33 + ":" + "A" * 44)
    with pytest.raises(ValueError, match="id:base64"):
        crypto.keyring()


def test_blank_entries_in_the_key_spec_are_skipped(monkeypatch):
    monkeypatch.setenv("DATA_ENCRYPTION_KEYS", "," + crypto.new_key().join(["one:", ""]) + ",")
    ring = crypto.keyring()
    assert [kid for kid, _key in ring] == ["one"]


def test_production_without_keys_refuses_to_start(monkeypatch):
    monkeypatch.delenv("DATA_ENCRYPTION_KEYS", raising=False)
    monkeypatch.setenv("ENVIRONMENT", "production")
    with pytest.raises(RuntimeError, match="DATA_ENCRYPTION_KEYS is required"):
        crypto.keyring()


def test_the_dev_key_file_is_created_once_and_reused(tmp_path, monkeypatch):
    monkeypatch.delenv("DATA_ENCRYPTION_KEYS", raising=False)
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setattr(crypto, "_dev_key_file", lambda: tmp_path / "dev.key")

    first = crypto.keyring()
    second = crypto.keyring()

    assert first == second
    assert first[0][0] == "dev"
    written = tmp_path / "dev.key"
    assert written.exists()
    if sys.platform != "win32":
        # Windows only carries the read-only bit, so the mode is not observable there.
        assert stat.S_IMODE(written.stat().st_mode) == stat.S_IRUSR | stat.S_IWUSR


def test_a_key_file_another_process_created_first_is_used_as_is(tmp_path, monkeypatch):
    """Two workers starting together: the loser of the link race must read the winner's key."""
    monkeypatch.delenv("DATA_ENCRYPTION_KEYS", raising=False)
    monkeypatch.setenv("ENVIRONMENT", "development")
    path = tmp_path / "dev.key"
    monkeypatch.setattr(crypto, "_dev_key_file", lambda: path)

    winner = "dev:" + crypto.new_key()
    path.write_text(winner, encoding="utf-8")
    os.chmod(path, 0o600)

    assert crypto.keyring() == crypto._parse(winner)


def test_an_unknown_key_id_is_named_in_the_error(monkeypatch):
    monkeypatch.setenv("DATA_ENCRYPTION_KEYS", "current:" + crypto.new_key().split(":")[-1])
    sealed = crypto.seal(b"payload")
    # Rewrite the key id byte so the blob names a key this process does not have.
    forged = sealed[:5] + b"retired" + sealed[5 + sealed[4] :]
    forged = forged[:4] + bytes([len("retired")]) + forged[5:]
    with pytest.raises(KeyError, match="retired"):
        crypto.open_sealed(forged)


def test_an_unsealed_blob_round_trips_unchanged():
    """Rows written before encryption was switched on must survive a read."""
    assert crypto.open_sealed(b"plain old row") == b"plain old row"
    assert crypto.key_id_of(b"plain old row") == ""
    assert crypto.is_sealed(b"plain old row") is False


def test_sealed_round_trip_and_key_id():
    sealed = crypto.seal(b"payload", b"aad")
    assert crypto.is_sealed(sealed) is True
    assert crypto.key_id_of(sealed) == "dev"
    assert crypto.open_sealed(sealed, b"aad") == b"payload"


def test_a_sealed_blob_with_the_wrong_ad_does_not_open():
    sealed = crypto.seal(b"payload", b"aad")
    with pytest.raises(Exception):
        crypto.open_sealed(sealed, b"other")


def test_a_key_spec_parses_to_one_entry_per_id():
    spec = "current:" + crypto.new_key()
    assert [kid for kid, _key in crypto._parse(spec)] == ["current"]


def test_active_key_id_names_the_first_key_in_the_ring(monkeypatch):
    monkeypatch.setenv("DATA_ENCRYPTION_KEYS", "current:" + crypto.new_key())
    assert crypto.active_key_id() == "current"


def test_losing_the_key_file_race_reads_the_winners_key(tmp_path, monkeypatch):
    """os.link raises FileExistsError when another worker writes the file in between."""
    monkeypatch.delenv("DATA_ENCRYPTION_KEYS", raising=False)
    monkeypatch.setenv("ENVIRONMENT", "development")
    path = tmp_path / "dev.key"
    monkeypatch.setattr(crypto, "_dev_key_file", lambda: path)
    winner = "dev:" + crypto.new_key()

    def link_loses_the_race(_src, dst):
        # The other worker's file appears between the existence check and the link.
        open(dst, "w", encoding="utf-8").write(winner)  # noqa: SIM115
        raise FileExistsError

    monkeypatch.setattr(crypto.os, "link", link_loses_the_race)

    ring = crypto.keyring()

    # The loser reads the winner's key, and its own temporary file is cleaned up.
    assert ring[0][0] == "dev"
    assert crypto._parse(path.read_text(encoding="utf-8"))[0][1] == ring[0][1]
    assert sorted(p.name for p in tmp_path.iterdir()) == ["dev.key"]
