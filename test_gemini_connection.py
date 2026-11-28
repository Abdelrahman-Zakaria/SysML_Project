
import os
from dotenv import load_dotenv
from google import genai
from agent.config import parse_fallback_models


def main() -> None:
    load_dotenv()

    api_key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
    fallback_models = parse_fallback_models()

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is missing")

    print("Testing Gemini connection...")
    client = genai.Client(api_key=api_key)

    models_to_test = [model] + [m for m in fallback_models if m != model]
    connected = False

    for candidate in models_to_test:
        print(f"Trying model: {candidate}...", flush=True)
        try:
            response = client.interactions.create(
                model=candidate,
                input="Reply with exactly: OK",
                timeout=15,
            )
            print(f"SUCCESS with {candidate}", flush=True)
            print("Response:", response.output_text, flush=True)
            connected = True
            break
        except Exception as exc:
            print(f"FAILED with {candidate}", flush=True)
            print("Exception type:", type(exc).__name__, flush=True)
            print("Error:", str(exc), flush=True)
            for attr in ("code", "status_code", "status"):
                val = getattr(exc, attr, None)
                if val is not None:
                    print(f"{attr}:", val)

    if not connected:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
