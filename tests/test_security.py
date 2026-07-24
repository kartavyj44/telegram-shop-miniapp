import pytest
from helpers import TOKEN, build_init_data

from bot.security import parse_init_data


def test_parse_init_data_accepts_valid_signature():
    data = parse_init_data(build_init_data(TOKEN))
    assert data.user.id == 1
    assert data.user.username == "alice"


def test_parse_init_data_rejects_tampered_payload():
    tampered = build_init_data(TOKEN).replace("id%22%3A1", "id%22%3A999")
    with pytest.raises(ValueError):
        parse_init_data(tampered)


def test_parse_init_data_rejects_wrong_bot_token():
    signed_by_another_bot = build_init_data("999999:someone-elses-token")
    with pytest.raises(ValueError):
        parse_init_data(signed_by_another_bot)
