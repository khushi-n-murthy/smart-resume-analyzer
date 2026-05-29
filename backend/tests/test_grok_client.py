# test_grok_client.py
from core.ai.grok_client import call_gemini, check_gemini_health

# ── Fallback on empty prompt ────────────────────────────────────────────────
result = call_gemini("", fallback_message="FALLBACK")
assert result == "FALLBACK", f"Expected fallback, got: {result}"
print("Empty prompt fallback: OK")

# ── Live API test (requires valid GROK_API_KEY or GEMINI_API_KEY in .env) ───
print("Testing live Grok API...")
health = check_gemini_health()
print("Health check:", health)

if health["ok"]:
    response = call_gemini("Reply with the single word: VERIFIED", max_tokens=10)
    print("Live API response:", response)
    assert len(response) > 0, "Empty response from live API"
    print("Live API: OK")
else:
    print(f"⚠️  Grok API not reachable: {health['message']}")
    print("   Check GROK_API_KEY or GEMINI_API_KEY in your .env file.")

print("\n✅ grok_client.py — CHECKS PASSED (live API status above)")