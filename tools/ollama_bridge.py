"""WSL loopback bridge for the installed Ollama service; standard library only."""

import json
import sys
import urllib.request


def main():
    request = json.load(sys.stdin)
    path = request["path"]
    if path not in {"/api/tags", "/api/show", "/api/chat", "/api/ps"}:
        raise ValueError("Unsupported local Ollama operation.")
    body = request.get("body")
    req = urllib.request.Request("http://127.0.0.1:11434" + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=request.get("timeout", 300)) as response:
            result = json.load(response)
        if path == "/api/chat" and "message" in result:
            result["message"] = {key: result["message"].get(key) for key in ("role", "content")}
        if path == "/api/show":
            result = {key: result.get(key) for key in ("details", "capabilities", "parameters", "model_info")}
        print(json.dumps(result, ensure_ascii=True))
    except Exception as error:
        print(json.dumps({"bridge_error": type(error).__name__, "message": str(error)[:300]}))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
