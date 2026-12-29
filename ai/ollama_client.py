
import json
import urllib.request
import urllib.error


OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
MODEL = "qwen2.5:1.5b"


def _send_request(payload):
    data = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        OLLAMA_URL,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            result = json.loads(response.read().decode("utf-8"))

        return result.get("response", "").strip()

    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Ollama returned HTTP {error.code}: {details}"
        ) from error

    except urllib.error.URLError as error:
        raise RuntimeError(
            f"Could not connect to Ollama: {error}"
        ) from error

    except TimeoutError as error:
        raise RuntimeError(
            "The AI model took too long to respond."
        ) from error


def generate_response(prompt, system=None):
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.3
        }
    }

    if system:
        payload["system"] = system

    return _send_request(payload)


def generate_json(prompt, schema, system=None):
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "format": schema,
        "options": {
            "temperature": 0.1
        }
    }

    if system:
        payload["system"] = system

    raw_response = _send_request(payload)

    try:
        return json.loads(raw_response)

    except json.JSONDecodeError as error:
        raise RuntimeError(
            "The AI returned invalid structured data. "
            "Please try again."
        ) from error
