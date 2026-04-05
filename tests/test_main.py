import io
import json
import sys
from unittest.mock import Mock

import pytest

from groq import GroqError

import main as m


def test_extract_json_array_plain():
    assert m.extract_json_array('[1]') == "[1]"


def test_extract_json_array_fenced():
    raw = '```json\n[{"a": 1}]\n```'
    assert m.extract_json_array(raw) == '[{"a": 1}]'


def _item(
    original: str,
    category: str = "other",
    direction=None,
    amount=None,
    confidence: float = 0.5,
):
    return {
        "original": original,
        "category": category,
        "merchant_or_counterparty": None,
        "direction": direction,
        "amount": amount,
        "currency": "BRL",
        "confidence": confidence,
    }


def test_validate_results_ok():
    lines = ["Uber"]
    data = [_item("Uber", "ride_hailing", "out", None, 0.9)]
    out = m.validate_results(lines, data)
    assert len(out) == 1


def test_validate_results_not_list():
    with pytest.raises(ValueError, match="array"):
        m.validate_results(["a"], {})


def test_validate_results_wrong_len():
    with pytest.raises(ValueError, match="Esperado"):
        m.validate_results(["a", "b"], [_item("a")])


def test_validate_results_item_not_dict():
    with pytest.raises(ValueError, match="objeto"):
        m.validate_results(["a"], [[]])


def test_validate_results_missing_key():
    bad = _item("a")
    del bad["amount"]
    with pytest.raises(ValueError, match="chave"):
        m.validate_results(["a"], [bad])


def test_validate_results_bad_category():
    with pytest.raises(ValueError, match="invalida"):
        m.validate_results(["a"], [_item("a", category="nope")])


def test_validate_results_original_mismatch():
    with pytest.raises(ValueError, match="original"):
        m.validate_results(["a"], [_item("b")])


def test_validate_results_bad_direction():
    with pytest.raises(ValueError, match="direction"):
        m.validate_results(["a"], [_item("a", direction="sideways")])


def test_validate_results_amount_bool_rejected():
    with pytest.raises(ValueError, match="amount"):
        m.validate_results(["a"], [_item("a", amount=True)])


def test_validate_results_confidence_not_number():
    with pytest.raises(ValueError, match="confidence"):
        m.validate_results(["a"], [_item("a", confidence="high")])


def test_validate_results_confidence_out_of_range():
    with pytest.raises(ValueError, match="\\[0, 1\\]"):
        m.validate_results(["a"], [_item("a", confidence=2.0)])


def test_read_records_from_file(tmp_path):
    path = tmp_path / "in.txt"
    path.write_text("one\n\ntwo  \n", encoding="utf-8")
    assert m.read_records(["prog", str(path)], sys.stdin) == ["one", "two"]


def test_read_records_from_stdin():
    stdin = io.StringIO("  x\n")
    assert m.read_records(["prog"], stdin) == ["x"]


def test_process_model_response_ok():
    lines = ["Uber"]
    payload = [
        {
            "original": "Uber",
            "category": "ride_hailing",
            "merchant_or_counterparty": "Uber",
            "direction": "out",
            "amount": None,
            "currency": "BRL",
            "confidence": 1.0,
        }
    ]
    raw = json.dumps(payload)
    out = m.process_model_response(raw, lines)
    assert out[0]["category"] == "ride_hailing"


def test_process_model_response_empty_raises():
    with pytest.raises(ValueError, match="vazia"):
        m.process_model_response("", ["a"])


def test_fetch_classification_returns_content():
    client = Mock()
    msg = Mock(content=' [{"x": 1}] ')
    choice = Mock(message=msg)
    reply = Mock(choices=[choice])
    client.chat.completions.create.return_value = reply
    text = m.fetch_classification(["line"], client=client)
    assert text == '[{"x": 1}]'
    client.chat.completions.create.assert_called_once()


def test_fetch_classification_propagates_groq_error():
    client = Mock()
    client.chat.completions.create.side_effect = GroqError("fail")
    with pytest.raises(GroqError):
        m.fetch_classification(["a"], client=client)
