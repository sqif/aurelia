"""The connection to the real AI, tested for free: a stand-in replaces Anthropic's library, so nothing is sent."""

import json
import sys
from types import SimpleNamespace as Thing

import pytest

from aurelia import claude_api, settings
from aurelia.analyst import CHOOSE_SCHEMA, WRITE_SCHEMA, AIError

KEY = "test-key-not-real"


def library(reply=None, error=None):
    """A stand-in for the 'anthropic' library. It remembers what it was asked to send."""
    lib = Thing(sent=[], opened_with=None)
    for name in ("AuthenticationError", "PermissionDeniedError", "RateLimitError", "APIConnectionError"):
        setattr(lib, name, type(name, (Exception,), {}))
    lib.APIStatusError = type("APIStatusError", (Exception,), {"status_code": 400})

    def create(**request):
        lib.sent.append(request)
        if error:
            raise getattr(lib, error)(f"private details {KEY}")
        return reply

    def client(**options):
        lib.opened_with = options
        return Thing(messages=Thing(create=create))

    lib.Anthropic = client
    return lib


def reply(text='{"answers_question": true, "answer": "Hello."}', stop="end_turn"):
    return Thing(stop_reason=stop, content=[Thing(type="thinking", thinking=""), Thing(type="text", text=text)])


def test_a_question_goes_out_in_the_documented_form_and_comes_back_as_a_dict(monkeypatch):
    lib = library(reply())
    monkeypatch.setitem(sys.modules, "anthropic", lib)
    ai = claude_api.connect(KEY)
    assert ai("the rules", {"question": "Hi"}, WRITE_SCHEMA) == {"answers_question": True, "answer": "Hello."}
    request, = lib.sent
    assert request["model"] == "claude-sonnet-5-6"
    assert request["system"] == "the rules"
    assert request["messages"] == [{"role": "user", "content": json.dumps({"question": "Hi"})}]
    assert request["output_config"] == {"effort": "low", "format": {"type": "json_schema", "schema": WRITE_SCHEMA}}
    assert 0 < request["max_tokens"] <= 4000  # limits the cost of one reply
    assert lib.opened_with["api_key"] == KEY and lib.opened_with["max_retries"] <= 1
    assert KEY not in str(lib.sent)


@pytest.mark.parametrize("error, words", [
    ("AuthenticationError", "key"), ("PermissionDeniedError", "key"), ("RateLimitError", "wait"),
    ("APIConnectionError", "internet"), ("APIStatusError", "spending limit")])
def test_each_problem_gets_a_plain_message_without_private_details(monkeypatch, error, words):
    monkeypatch.setitem(sys.modules, "anthropic", library(error=error))
    with pytest.raises(AIError) as raised:
        claude_api.connect(KEY)("rules", {}, WRITE_SCHEMA)
    assert words in str(raised.value) and KEY not in str(raised.value) and "private" not in str(raised.value)


@pytest.mark.parametrize("bad", [reply(stop="max_tokens"), reply(stop="refusal"), reply("not json"),
                                 reply("[1, 2]"), Thing(stop_reason="end_turn", content=[])])
def test_a_cut_off_or_unreadable_reply_is_never_used(monkeypatch, bad):
    monkeypatch.setitem(sys.modules, "anthropic", library(bad))
    with pytest.raises(AIError):
        claude_api.connect(KEY)("rules", {}, WRITE_SCHEMA)


def test_without_the_library_the_message_says_what_to_install(monkeypatch):
    monkeypatch.setitem(sys.modules, "anthropic", None)
    with pytest.raises(AIError, match="requirements-ai.txt"):
        claude_api.connect(KEY)


def test_the_schemas_use_only_words_the_api_accepts():
    def words(schema):
        if isinstance(schema, dict):
            if schema.get("type") == "object":
                assert schema["additionalProperties"] is False
                assert set(schema["required"]) == set(schema["properties"])
                return {"type", "required", "additionalProperties"}.union(*map(words, schema["properties"].values()))
            return set(schema) | (words(schema["items"]) if "items" in schema else set())
        return set()
    for schema in (CHOOSE_SCHEMA, WRITE_SCHEMA):
        assert words(schema) <= {"type", "properties", "required", "additionalProperties", "items", "enum"}


# ---- Off by default ----

@pytest.mark.parametrize("text", ["", "ai_analyst = true", 'anthropic_key = "abc"', 'ai_analyst = false\nanthropic_key = "abc"',
                                  'ai_analyst = "true"\nanthropic_key = "abc"', 'ai_analyst = true\nanthropic_key = " "',
                                  "ai_analyst = true\nanthropic_key = 5", "ai_analyst = tru"])
def test_the_ai_is_off_unless_switched_on_with_a_key(tmp_path, text):
    path = tmp_path / "local_settings.toml"
    path.write_text(text, encoding="utf-8")
    assert settings.ai_key(path) is None


def test_the_ai_is_off_without_a_settings_file_and_in_the_example_file(tmp_path):
    assert settings.ai_key(tmp_path / "none.toml") is None
    assert settings.ai_key(settings.SETTINGS_FILE.with_name("local_settings.example.toml")) is None


def test_the_ai_is_on_with_both(tmp_path):
    path = tmp_path / "local_settings.toml"
    path.write_text(f'ai_analyst = true\nanthropic_key = "{KEY}"', encoding="utf-8")
    assert settings.ai_key(path) == KEY


def test_a_fault_at_anthropic_does_not_blame_the_spending_limit(monkeypatch):
    lib = library(error="APIStatusError")
    lib.APIStatusError.status_code = 529
    monkeypatch.setitem(sys.modules, "anthropic", lib)
    with pytest.raises(AIError) as raised:
        claude_api.connect(KEY)("rules", {}, WRITE_SCHEMA)
    assert "later" in str(raised.value) and "limit" not in str(raised.value)
