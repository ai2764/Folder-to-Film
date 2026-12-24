"""Connect the fixed renderer to LM Studio or an OpenAI-compatible service."""

from runtime import ROOT, enter

if __name__ == "__main__":
    enter()
import os
import sys

import requests

from film import load, pika_graph, preflight, save
from provider import Provider, endpoint


def discover(base, key_env):
    key = os.environ.get(key_env, "") if key_env else ""
    if key_env and not key:
        raise ValueError("Missing environment variable " + key_env)
    headers = {"Authorization": "Bearer " + key} if key else {}

    def query(url):
        r = requests.get(url, headers=headers, timeout=(5, 20), allow_redirects=False)
        r.raise_for_status()
        return r.json()

    ids = [
        x["id"]
        for x in query(base + "/models")["data"]
        if "embedding" not in x["id"].lower()
    ]
    if base.endswith("/v1") and base.split("/")[2].split(":")[0] in (
        "127.0.0.1",
        "localhost",
    ):
        try:
            rows = query(base[:-3] + "/api/v1/models")["models"]
        except (requests.RequestException, ValueError, KeyError):
            return ids
        if any("capabilities" in r for r in rows):
            ids = [
                m["id"]
                for r in rows
                if (r.get("capabilities") or {}).get("vision")
                for m in r.get("loaded_instances", [])
                if m.get("id")
            ]
    return list(dict.fromkeys(ids))


def ask(name, default):
    return input(f"{name} [{default}] ").strip() or default


def main():
    overrides = [
        k for k in ("OPENAI_MODEL", "OPENAI_BASE_URL", "COMFY_URL") if k in os.environ
    ]
    if overrides:
        raise ValueError("Unset these overrides before setup: " + ", ".join(overrides))
    target = ROOT / "settings.local.json"
    old = load(target) if target.exists() else {}
    print("LM Studio   /   OpenAI compatible")
    base = endpoint(
        ask("API", old.get("base_url", "http://127.0.0.1:1234/v1"))
    ).removesuffix("/chat/completions")
    key_env = os.getenv("FTF_KEY_ENV", "")
    ids = discover(base, key_env)
    if not ids:
        raise ValueError("Start your model server and load a vision model.")
    for i, k in enumerate(ids):
        print(f"  {i + 1}   {k}")
    choice = ask("Model", "1")
    if not choice.isdecimal() or not 1 <= int(choice) <= len(ids):
        raise ValueError("Choose a listed model number.")
    model = ids[int(choice) - 1]
    server = endpoint(ask("ComfyUI", old.get("comfy_url", "http://127.0.0.1:8188")))
    print("Pika H3 Flex   /   Ref2VA   /   6 steps")
    Provider(base, model, "schema", key_env)
    preflight(server, pika_graph())
    if target.exists() and ask("Replace local settings? y/N", "n").lower() != "y":
        return
    save(
        target,
        dict(
            base_url=base, model=model, key_env=key_env, mode="schema", comfy_url=server
        ),
    )
    print("Saved. Try " + ("python" if os.name == "nt" else "python3") + " agent examples/Sailboat")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, requests.RequestException) as e:
        sys.exit("Connection failed. Check both servers. " + str(e))
