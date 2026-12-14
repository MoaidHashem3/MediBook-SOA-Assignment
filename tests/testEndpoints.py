import json
import requests

with open("postman/medibook-26.postman_collection.json", encoding="utf-8") as f:
    collection = json.load(f)

vars_map = {v["key"]: v["value"] for v in collection.get("variable", [])}


def resolve_url(url_obj):
    raw = url_obj["raw"] if isinstance(url_obj, dict) else str(url_obj)
    for k, v in vars_map.items():
        raw = raw.replace(f"{{{{{k}}}}}", v)
    return raw


def walk_items(items):
    for item in items:
        if "item" in item:
            walk_items(item["item"])
        elif "request" in item:
            req = item["request"]
            method = req["method"]
            url = resolve_url(req["url"])
            headers = {h["key"]: h["value"] for h in req.get("header", [])}
            body_raw = req.get("body", {}).get("raw")

            try:
                resp = requests.request(
                    method=method,
                    url=url,
                    headers=headers or None,
                    data=body_raw.encode("utf-8") if body_raw else None,
                    timeout=3,
                )
                print(
                    f"{item['name']} -> {method} {url} | Status: {resp.status_code}")
                print("  Body:", resp.text)
            except requests.ConnectionError:
                print(
                    f"{item['name']} -> {method} {url} | UNREACHABLE (service not running)")


walk_items(collection["item"])
