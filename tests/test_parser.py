import json

from custom_components.digi_mio_conto.coordinator import (
    _extract_phone_number,
    _parse_login_result,
    parse_meta,
)


def test_parse_meta_extracts_json_block():
    html = '<script>var meta = {"resultsCredit":{"value":"2.15"}};</script>'
    assert parse_meta(html)["resultsCredit"]["value"] == "2.15"


def test_parse_login_result_accepts_json_string():
    assert _parse_login_result('"ok"') == "ok"


def test_extract_phone_number_from_sim_info_html():
    html = "<h3>Dettagli per il numero <strong>3533576215</strong></h3>"
    assert _extract_phone_number(html) == "3533576215"
