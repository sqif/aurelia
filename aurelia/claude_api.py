"""The connection to the real, paid AI (Claude). It is off unless local_settings.toml switches it on.

What leaves this computer is only what analyst.py passes in: our rules, the question, the dates,
product names and calculated figures. Never rows, ids or files.
Anthropic's library is loaded only when connect() is used, so the app works without it.
"""

import json

from aurelia.analyst import AIError

MODEL = "claude-sonnet-5-6"  # 2 US dollars per million tokens in, 10 per million out (checked 2026-12-25)
LONGEST_REPLY = 4000  # tokens, including the AI's own thinking. This limits the cost of one reply


def connect(key):
    """Returns a function that analyst.ask() can use as its ai."""
    try:
        import anthropic
    except ImportError:
        raise AIError("Anthropic's library is not installed. Run: python -m pip install -r requirements-ai.txt") from None
    client = anthropic.Anthropic(api_key=key, timeout=60, max_retries=1)

    def ai(system, data, schema):
        # "from None" keeps the original error, which may hold private details, off the screen.
        try:
            reply = client.messages.create(
                model=MODEL, max_tokens=LONGEST_REPLY, system=system,
                messages=[{"role": "user", "content": json.dumps(data, ensure_ascii=False)}],
                output_config={"effort": "low", "format": {"type": "json_schema", "schema": schema}})
        except (anthropic.AuthenticationError, anthropic.PermissionDeniedError):
            raise AIError("The key was not accepted. Check it in local_settings.toml.") from None
        except anthropic.RateLimitError:
            raise AIError("Too many questions at once. Please wait a minute.") from None
        except anthropic.APIConnectionError:
            raise AIError("There is no connection. Check the internet.") from None
        except anthropic.APIStatusError as error:
            if error.status_code >= 500:
                raise AIError("Anthropic's service has a problem. Please try again later.") from None
            raise AIError(f"Anthropic returned error {error.status_code}. The spending limit may be reached, or the "
                          "credit used up.") from None
        if reply.stop_reason != "end_turn":
            raise AIError("Its reply was cut off or declined.")
        texts = [block.text for block in reply.content if block.type == "text"]
        try:
            answer = json.loads(texts[-1])
        except (IndexError, ValueError):
            answer = None
        if not isinstance(answer, dict):
            raise AIError("Its reply could not be read.")
        return answer

    return ai
