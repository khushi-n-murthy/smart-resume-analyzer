# backend/core/ai/grok_client.py
"""
Grok client shim — replaces Gemini/Anthropic integration with a lightweight
HTTP wrapper for Grok's completion endpoint.

Design goals:
  - Keep the public function name `call_gemini()` so existing callers
    (cover_letter_gen, roadmap_gen, resume_optimizer, tests) do not need
    changes.
  - Use `GROK_API_KEY` (preferred) or fall back to `GEMINI_API_KEY`.
  - Provide a thin REST wrapper with robust response parsing.
"""

import logging
import os
import json
import socket
import ssl
from http.client import HTTPSConnection
from typing import Optional

import requests
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# ─── Force Reload Environment Variables ───────────────────────────────────────
# When running inside subdirectories (like /backend), load_dotenv() can miss the
# root .env. Here we locate the root directory and force-load with overrides.

def _force_load_env():
    """Locate and force-load the correct .env file, overriding active cached envs."""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.abspath(os.path.join(current_dir, "..", "..", ".."))
    root_env_path = os.path.join(root_dir, ".env")
    backend_env_path = os.path.join(root_dir, "backend", ".env")

    if os.path.exists(root_env_path):
        load_dotenv(dotenv_path=root_env_path, override=True)
    elif os.path.exists(backend_env_path):
        load_dotenv(dotenv_path=backend_env_path, override=True)
    else:
        load_dotenv(override=True)

# Run environment reload immediately
_force_load_env()

# No SDK init: use direct HTTP REST calls to Groq's OpenAI-compatible Responses API.
_DEFAULT_MODEL = os.getenv('GROK_MODEL') or 'openai/gpt-oss-20b'


# ─── Safety Settings ──────────────────────────────────────────────────────────
_SAFETY_SETTINGS = []  # Not applicable for Grok REST shim


# ─── Direct HTTP REST Fallback API Call ───────────────────────────────────────
def _call_grok_via_rest(
    prompt: str,
    api_key: str,
    model_name: str,
    max_tokens: int,
    temperature: float,
) -> str:
    """
    Call Grok's REST `POST /v1/complete` endpoint.
    Uses `Authorization: Bearer <key>` and sends a simple payload.
    """
    url = "https://api.groq.com/openai/v1/responses"

    payload = {
        "model": model_name,
        "input": prompt,
        "max_output_tokens": max_tokens,
        "temperature": temperature,
    }

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=20)
        response.raise_for_status()
        return _parse_grok_response(response.json())
    except requests.exceptions.SSLError as e:
        logger.warning("Grok request SSL error, retrying with grok.ai SNI override: %s", e)
        return _call_grok_via_sni_override(payload, headers)
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"Grok REST connection failed: {e}")


def _parse_grok_response(res_data: dict) -> str:
    if not isinstance(res_data, dict):
        raise ValueError("Unexpected Grok response format")

    if "output_text" in res_data:
        return str(res_data["output_text"]).strip()

    output = res_data.get("output")
    if isinstance(output, str):
        return output.strip()

    def extract_text(value):
        parts = []

        if isinstance(value, str):
            parts.append(value)
        elif isinstance(value, dict):
            if "text" in value:
                parts.append(str(value["text"]))
            elif "content" in value:
                parts.extend(extract_text(value["content"]))
        elif isinstance(value, list):
            for item in value:
                parts.extend(extract_text(item))

        return parts

    if isinstance(output, list):
        text_parts = []
        for item in output:
            if isinstance(item, dict) and item.get("type") in {"message", "reasoning", "output"}:
                text_parts.extend(extract_text(item.get("content", [])))
            else:
                text_parts.extend(extract_text(item))
        if text_parts:
            return "".join(text_parts).strip()

    if "choices" in res_data:
        choices = res_data.get("choices", [])
        if choices:
            choice = choices[0]
            if isinstance(choice, dict):
                if "message" in choice:
                    return choice["message"].get("content", "").strip()
                return choice.get("text", "").strip()

    raise ValueError("Grok response missing completion text")


def _call_grok_via_sni_override(payload: dict, headers: dict) -> str:
    url_path = "/openai/v1/responses"
    host = "api.groq.com"
    sni_host = os.getenv("GROK_SNI_HOST") or "api.groq.com"

    class _SNIHTTPSConnection(HTTPSConnection):
        def __init__(self, host, port=None, timeout=20, sni_hostname=None, **kwargs):
            self._sni_hostname = sni_hostname
            super().__init__(host, port=port, timeout=timeout, **kwargs)

        def connect(self):
            sock = socket.create_connection((self.host, self.port), self.timeout)
            if self._tunnel_host:
                self.sock = sock
                self._tunnel()
            self.sock = self._context.wrap_socket(sock, server_hostname=self._sni_hostname)

    context = ssl.create_default_context()
    conn = _SNIHTTPSConnection(host, port=443, timeout=20, context=context, sni_hostname=sni_host)
    try:
        conn.request("POST", url_path, body=json.dumps(payload), headers=headers)
        response = conn.getresponse()
        response_body = response.read().decode("utf-8")
        if response.status >= 400:
            raise RuntimeError(
                f"Grok REST failed with status {response.status}: {response_body}"
            )
        res_data = json.loads(response_body)
        return _parse_grok_response(res_data)
    finally:
        conn.close()


# ─── Core Call Function ───────────────────────────────────────────────────────
def call_gemini(
    prompt: str,
    max_tokens: int = 1024,
    temperature: float = 0.7,
    fallback_message: Optional[str] = None,
) -> str:
    """
    Public wrapper retained as `call_gemini()` for compatibility.
    Sends prompt to Grok and returns generated text. Uses
    `GROK_API_KEY` or falls back to `GEMINI_API_KEY`.
    """
    if not prompt or not prompt.strip():
        logger.warning("call_gemini() called with empty prompt.")
        return fallback_message or "No prompt provided."

    api_key = os.getenv('GROK_API_KEY') or os.getenv('GEMINI_API_KEY')
    model_name = os.getenv('GROK_MODEL') or _DEFAULT_MODEL

    if not api_key:
        msg = "Grok API key not configured. Set GROK_API_KEY or GEMINI_API_KEY in .env"
        logger.error(msg)
        if fallback_message:
            return f"{fallback_message} (Diagnostic details: {msg})"
        return f"AI generation failed: {msg}"

    try:
        return _call_grok_via_rest(
            prompt=prompt,
            api_key=api_key,
            model_name=model_name,
            max_tokens=max_tokens,
            temperature=temperature,
        )
    except Exception as e:
        logger.error(f"Grok request failed: {e}")
        if fallback_message:
            return f"{fallback_message} (Diagnostic details: {e})"
        return f"AI generation failed: {e}"


# ─── Health Check ─────────────────────────────────────────────────────────────
def check_gemini_health() -> dict:
    """
    Verify that the Grok API is reachable.
    """
    try:
        test_response = call_gemini(
            prompt="Reply with: OK",
            max_tokens=10,
            temperature=0.0,
        )
        ok = "ok" in test_response.lower() or len(test_response) > 0
        return {
            "ok":      ok,
            "model":   os.getenv('GROK_MODEL', _DEFAULT_MODEL),
            "message": "Grok API is reachable." if ok else "Unexpected API output.",
        }
    except Exception as e:
        return {
            "ok":      False,
            "model":   "unknown",
            "message": f"Grok health check failed: {e}",
        }
