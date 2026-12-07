
import base64
import json
import os
import hashlib
import urllib.request
from datetime import datetime, timezone

SOURCES = {
    "NodesRadar": {
        "url": "https://radarhub.top/v2ray.txt",
        "tested_upstream": True
    },
    "Au1rxx": {
        "url": "https://github.com/Au1rxx/free-vpn-subscriptions/raw/main/output/v2ray-base64.txt",
        "tested_upstream": True
    },
    "Zhuhai": {
        "url": "https://raw.githubusercontent.com/zhuhaiuk/free-nodes/main/nodes.txt",
        "tested_upstream": False
    }
}

PROTOCOLS = (
    "vless://", "vmess://", "ss://",
    "trojan://", "hysteria2://", "hy2://",
    "tuic://", "anytls://"
)

def fetch(url):
    req = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(req, timeout=45) as r:
        return r.read().decode("utf-8", errors="ignore")

def decode(text):
    text = text.strip()
    if "://" in text:
        return text
    try:
        compact = "".join(text.split())
        compact += "=" * (-len(compact) % 4)
        result = base64.b64decode(compact).decode(
            "utf-8", errors="ignore"
        )
        if "://" in result:
            return result
    except Exception:
        pass
    return text

def parse(text):
    result = []
    for line in decode(text).splitlines():
        line = line.strip()
        if line.startswith(PROTOCOLS):
            result.append(line)
    return result

def fingerprint(node):
    return hashlib.sha256(
        node.encode("utf-8")
    ).hexdigest()

def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def main():
    os.makedirs("output", exist_ok=True)
    os.makedirs("data", exist_ok=True)

    now = datetime.now(timezone.utc).isoformat()

    tested_feed = {}
    candidates = {}
    report = {}

    for name, info in SOURCES.items():
        try:
            nodes = parse(fetch(info["url"]))

            target = tested_feed if info["tested_upstream"] else candidates

            for node in nodes:
                key = fingerprint(node)
                if key not in target:
                    target[key] = {
                        "link": node,
                        "sources": []
                    }
                if name not in target[key]["sources"]:
                    target[key]["sources"].append(name)

            report[name] = {
                "status": "success",
                "received": len(nodes),
                "unique": len(set(nodes)),
                "upstream_tested": info["tested_upstream"]
            }

        except Exception as e:
            report[name] = {
                "status": "failed",
                "error": str(e)
            }

    if not tested_feed and not candidates:
        raise RuntimeError("All sources failed")

    def make_subscription(items, filename):
        links = [item["link"] for item in items.values()]
        if not links:
            return
        raw = "\n".join(links).encode("utf-8")
        encoded = base64.b64encode(raw).decode("ascii")
        with open(filename, "w", encoding="utf-8") as f:
            f.write(encoded + "\n")

    make_subscription(
        tested_feed,
        "output/shadowrocket-upstream-tested.txt"
    )

    make_subscription(
        candidates,
        "output/candidates.txt"
    )

    write_json("data/source_report.json", {
        "updated_at": now,
        "region": "Worldwide",
        "sources": report,
        "tested_feed_unique": len(tested_feed),
        "candidate_unique": len(candidates),
        "independent_testing": False
    })

    print(json.dumps(report, ensure_ascii=False, indent=2))
    print("Tested upstream feed:", len(tested_feed))
    print("Additional candidates:", len(candidates))

if __name__ == "__main__":
    main()
