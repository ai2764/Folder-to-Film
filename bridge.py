"""Release only the selected LM Studio instance, after all shot plans are saved."""
import os
import time
from urllib.parse import urlsplit
import requests


def unload_lm(provider, timeout=60):
    u = urlsplit(provider.base_url)
    if u.hostname not in {"localhost", "127.0.0.1", "::1"} or u.path.rstrip("/") != "/v1":
        raise ValueError("--unload-lm requires a loopback LM Studio /v1 address.")
    base = provider.base_url.rstrip("/")[:-3] + "/api/v1/models"
    key = os.environ.get(provider.key_env) if provider.key_env else None
    if provider.key_env and not key:
        raise ValueError("Missing LM Studio credential.")
    headers = {"Authorization": "Bearer " + key} if key else {}
    def models():
        r = requests.get(base, headers=headers, timeout=(5, 12), allow_redirects=False)
        if r.status_code != 200:
            raise RuntimeError("Cannot check LM Studio instances. H3 has not started.")
        rows = r.json()["models"]
        if not isinstance(rows, list):
            raise ValueError("Unexpected LM Studio response")
        return [(m["key"], i["id"]) for m in rows for i in m["loaded_instances"]]

    rows = models()
    ids = [identifier for key, identifier in rows if provider.model == identifier]
    if not ids:
        ids = [identifier for key, identifier in rows if key == provider.model]
    if not ids:
        return "Already unloaded"
    if len(ids) != 1:
        raise ValueError("Multiple instances. Select one LM Studio instance by ID.")
    ident = ids[0]
    r = requests.post(base + "/unload", headers=headers, json={"instance_id": ident},
                      timeout=(5, 60), allow_redirects=False)
    if not 200 <= r.status_code < 300:
        raise RuntimeError("LM Studio could not unload the model. H3 has not started.")
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        if all(identifier != ident for _, identifier in models()):
            return "Unloaded " + ident
        time.sleep(.4)
    raise RuntimeError("LM Studio has not released the model. H3 has not started.")
