"""Transport for OpenAI-compatible multimodal Chat Completions services."""

import json
import os
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

import requests


def endpoint(url):
    u = urlsplit(url)
    if (
        u.scheme not in ("http", "https")
        or not u.hostname
        or u.username is not None
        or u.password is not None
        or u.query
        or u.fragment
    ):
        raise ValueError(
            "Use an http(s) endpoint without credentials, query or fragment."
        )
    return url.rstrip("/")


@dataclass(frozen=True)
class Provider:
    base_url: str
    model: str
    mode: str = "tools"
    key_env: str = "OPENAI_API_KEY"

    def __post_init__(self):
        endpoint(self.base_url)
        if self.mode not in ("tools", "json", "schema"):
            raise ValueError("mode must be tools, schema or json")
        if self.key_env and not re.fullmatch("[A-Za-z_][A-Za-z0-9_]*", self.key_env):
            raise ValueError("key_env must name an environment variable")

    @property
    def url(self):
        root = self.base_url.rstrip("/")
        return (
            root if root.endswith("/chat/completions") else root + "/chat/completions"
        )

    def call(self, messages, tool, validate):
        if not self.model or self.model == "your-vision-model-id":
            raise ValueError("Set OPENAI_MODEL to the vision model ID.")
        key = os.getenv(self.key_env, "") if self.key_env else ""
        if self.key_env and not key:
            raise ValueError(
                "Set "
                + self.key_env
                + " or use an empty key_env for an unauthenticated endpoint."
            )
        headers = {"Authorization": "Bearer " + key} if key else {}
        spec = tool["function"]
        dialog = list(messages)
        payload = dict(model=self.model, messages=dialog, stream=False)
        if self.mode == "tools":
            payload.update(tools=[tool], tool_choice="required")
        elif self.mode == "schema":
            payload.update(
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": spec["name"],
                        "strict": True,
                        "schema": spec["parameters"],
                    },
                },
                temperature=0.1,
                max_tokens=1550,
            )
            if (
                urlsplit(self.base_url).hostname in ("127.0.0.1", "localhost", "::1")
                and "qwen4" in self.model.lower()
            ):
                payload["reasoning_effort"] = "none"
            dialog[0] = dict(dialog[0])
            hint = "Return only a JSON object that matches the supplied schema. No explanation."
            if isinstance(dialog[0]["content"], list):
                dialog[0]["content"] = [dict(type="text", text=hint)] + dialog[0][
                    "content"
                ]
            else:
                dialog[0]["content"] = hint + "\n" + dialog[0]["content"]
        else:
            dialog.append(
                dict(
                    role="user",
                    content="Return a single JSON object containing only the arguments for "
                    + spec["name"]
                    + ". Do not include a function wrapper, Markdown or explanation. JSON schema: "
                    + json.dumps(spec["parameters"]),
                )
            )
        for attempt in range(3):
            try:
                r = requests.post(
                    self.url,
                    json=payload,
                    headers=headers,
                    timeout=(15, 300),
                    allow_redirects=False,
                )
            except requests.RequestException as e:
                raise RuntimeError(
                    "Model service connection failed: " + type(e).__name__
                ) from None
            if r.status_code != 200:
                hint = {
                    401: "Check key_env and credentials.",
                    403: "Check access to the model.",
                    404: "Check the API base URL and model ID.",
                    429: "Rate limit or quota exceeded.",
                }.get(
                    r.status_code,
                    "Check image input support. Try --mode json if tool calling is unavailable.",
                )
                raise RuntimeError(f"Chat Completions HTTP {r.status_code}. {hint}")
            try:
                msg = r.json()["choices"][0]["message"]
                if self.mode == "tools":
                    (call,) = msg["tool_calls"]
                    fn = call["function"]
                    if fn["name"] != spec["name"]:
                        raise ValueError("Unexpected function")
                    args = fn["arguments"]
                elif self.mode == "schema":
                    args = msg.get("content")
                    if not args and urlsplit(self.base_url).hostname in (
                        "localhost",
                        "127.0.0.1",
                        "::1",
                    ):
                        # This local backend sometimes mislabels the entire constrained JSON result.
                        # Accept only one complete JSON object. Never parse embedded text or tool requests.
                        args = msg.get("reasoning_content") or ""
                        if not args.strip().startswith("{"):
                            raise ValueError("Missing structured response")
                    if (
                        not args
                        or r.json()["choices"][0].get("finish_reason") == "length"
                    ):
                        raise ValueError("Incomplete structured response")
                else:
                    args = re.sub(
                        r"^\x60{3}(?:json)?\s*|\s*\x60{3}$", "", msg["content"].strip()
                    )
                if isinstance(args, str):
                    args = json.loads(args)
                if not isinstance(args, dict) or set(args) != set(
                    spec["parameters"]["properties"]
                ):
                    raise ValueError("Use exactly the specified argument names.")
                if len(key) >= 8 and key in json.dumps(args, ensure_ascii=False):
                    raise ValueError("Unexpected credential in response")
                validate(args)
                return args
            except (KeyError, IndexError, ValueError, TypeError, AttributeError) as e:
                reason = str(e) if type(e) is ValueError else "Invalid answer format"
                dialog.append(
                    dict(
                        role="user",
                        content="Correct your output. "
                        + reason
                        + " Return one valid result only.",
                    )
                )
        raise ValueError(
            "Three invalid model responses for " + spec["name"] + ". " + reason
        )
