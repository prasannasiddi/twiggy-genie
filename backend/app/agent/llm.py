
from google import genai
from google.genai import types

from app.config import GEMINI_API_KEY


if not GEMINI_API_KEY:
    raise RuntimeError(
        "GEMINI_API_KEY is missing. Add it to backend/.env."
    )


client = genai.Client(api_key=GEMINI_API_KEY)

MODEL_NAME = "gemini-3.5-flash-lite"


def generate_response(
    conversation: list[dict[str, str]],
    system_instruction: str,
) -> str:
    """
    Generate a Gemini response using the supplied conversation.

    Conversation entries use:
    - role: user or model
    - content: message text
    """

    contents = [
        types.Content(
            role=message["role"],
            parts=[types.Part.from_text(text=message["content"])],
        )
        for message in conversation
    ]

    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.2,
                max_output_tokens=1024,
            ),
        )

    except Exception as exc:
        error_message = str(exc)
        error_lower = error_message.lower()

        if (
            "503" in error_message
            or "unavailable" in error_lower
            or "overloaded" in error_lower
        ):
            raise RuntimeError(
                "The AI service is temporarily unavailable. "
                "Please try again later. No order was placed."
            ) from exc

        if "429" in error_message or "resource_exhausted" in error_lower:
            raise RuntimeError(
                "The AI service free-tier request limit may have been "
                "reached. Please wait before trying again. "
                "No order was placed."
            ) from exc

        raise RuntimeError(
            "The AI service could not complete your request."
        ) from exc

    if not response.text:
        raise RuntimeError("Gemini returned an empty response.")

    return response.text
