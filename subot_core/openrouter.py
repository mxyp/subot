"""Small OpenRouter client used to decide whether a listing is noteworthy.

The client deliberately has no retry loop.  A worker owns retry policy and can
retry both transport errors and :class:`OpenRouterDecisionError` instances.
"""

import json
from collections.abc import Mapping

from curl_cffi import requests


ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"


class OpenRouterDecisionError(RuntimeError):
    """The model response was not a valid decision response."""


class OpenRouterClient:
    """Call OpenRouter and return the model's exact ``true``/``false`` decision.

    ``system_prompt`` and ``rules`` are sent as separate system messages. The
    listing is sent as JSON data in a user message; prompt policy belongs only
    in the system messages.
    """

    def __init__(
        self,
        *,
        api_key,
        model_id,
        system_prompt,
        rules,
        web_search_max_results,
        web_search_max_total_results,
        web_fetch_max_uses,
        web_fetch_max_content_tokens,
        reasoning_effort=None,
        timeout=60.0,
        endpoint=ENDPOINT,
    ):
        # Every value is validated by config.get_openrouter_settings and
        # prompts.load_llm_prompts before the worker builds this client.
        self.api_key = api_key
        self.model = model_id
        self.system_prompt = system_prompt
        self.rules = rules
        self.web_search_max_results = web_search_max_results
        self.web_search_max_total_results = web_search_max_total_results
        self.web_fetch_max_uses = web_fetch_max_uses
        self.web_fetch_max_content_tokens = web_fetch_max_content_tokens
        self.reasoning_effort = reasoning_effort
        self.timeout = timeout
        self.endpoint = endpoint

    def _tools(self):
        return [
            {
                "type": "openrouter:web_search",
                "parameters": {
                    "max_results": self.web_search_max_results,
                    "max_total_results": self.web_search_max_total_results,
                },
            },
            {
                "type": "openrouter:web_fetch",
                "parameters": {
                    "max_uses": self.web_fetch_max_uses,
                    "max_content_tokens": self.web_fetch_max_content_tokens,
                },
            },
        ]

    @staticmethod
    def _listing_content(listing):
        if not isinstance(listing, Mapping):
            raise OpenRouterDecisionError("listing must be a mapping")
        try:
            encoded = json.dumps(
                {k: v for k, v in listing.items() if k != "image_url"},
                ensure_ascii=False, sort_keys=True, separators=(",", ":")
            )
        except (TypeError, ValueError) as error:
            raise OpenRouterDecisionError("listing cannot be encoded") from error

        return encoded

    def payload_for(self, listing):
        """Build the request payload for *listing* without making a request."""

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": self.system_prompt},
                {"role": "system", "content": self.rules},
                {"role": "user", "content": self._listing_content(listing)},
            ],
            "tools": self._tools(),
        }
        if self.reasoning_effort is not None:
            payload["reasoning"] = {"effort": self.reasoning_effort}
        return payload

    @staticmethod
    def _content_from_response(response):
        try:
            data = response.json()
        except (TypeError, ValueError) as error:
            raise OpenRouterDecisionError("OpenRouter returned invalid JSON") from error

        if not isinstance(data, dict):
            raise OpenRouterDecisionError("OpenRouter response has no choices")
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            raise OpenRouterDecisionError("OpenRouter response has no choices")
        first = choices[0]
        if not isinstance(first, dict):
            raise OpenRouterDecisionError("OpenRouter response has no message")
        message = first.get("message")
        if not isinstance(message, dict):
            raise OpenRouterDecisionError("OpenRouter response has no message")
        content = message.get("content")
        if not isinstance(content, str):
            raise OpenRouterDecisionError("OpenRouter response has no text content")
        return content

    def decide(self, listing):
        """Return ``True`` or ``False`` for *listing*.

        HTTP/client exceptions are intentionally allowed to propagate.  The
        worker can then apply its retry policy without this client hiding the
        distinction between transport failure and an invalid model response.
        """

        response = requests.post(
            self.endpoint,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json=self.payload_for(listing),
            timeout=self.timeout,
        )
        response.raise_for_status()
        content = self._content_from_response(response)
        if content == "true":
            return True
        if content == "false":
            return False
        raise OpenRouterDecisionError("OpenRouter response was not true or false")


__all__ = ["ENDPOINT", "OpenRouterClient", "OpenRouterDecisionError"]
