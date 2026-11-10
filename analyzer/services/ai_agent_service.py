from __future__ import annotations
import os
import time
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

class AccessibilityCodeFix(BaseModel):
    rule_id: str = Field(description="The accessibility rule identifier.")
    explanation: str = Field(description="Plain-term explanation of why the original code fails.")
    before_code: str = Field(description="The original failing HTML snippet.")
    after_code: str = Field(description="The remediated, accessible HTML snippet.")
    wcag_criterion: str = Field(description="Relevant WCAG success criterion.")

def get_ai_code_fix(rule_id: str, message: str, dom_snippet: str, max_retries: int = 3) -> AccessibilityCodeFix | None:
    prompt = f"""
    Analyze this accessibility failure and provide a remediation code fix:
    - Rule ID: {rule_id}
    - Diagnostic Message: {message}
    - Failing DOM:
    ```html
    {dom_snippet}
    ```
    """
    
    delay = 1.0 # Initial backoff delay in seconds
    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model='gemini-3.8-flash',
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=AccessibilityCodeFix,
                    temperature=0.1,
                ),
            )
            return response.parsed
        except Exception as e:
            error_str = str(e)
            # Check if it's a transient 503 or rate limit error
            if "503" in error_str or "UNAVAILABLE" in error_str or "high demand" in error_str:
                if attempt < max_retries - 1:
                    print(f"⚠️ Gemini is experiencing high demand (Attempt {attempt + 1}/{max_retries}). Retrying in {delay}s...")
                    time.sleep(delay)
                    delay *= 2  # Exponential backoff (1s -> 2s -> 4s)
                    continue
            print(f"❌ AI generation failed: {e}")
            break
            
    # Graceful fallback if all retries fail
    return AccessibilityCodeFix(
        rule_id=rule_id,
        explanation="AI code fix temporarily unavailable due to high server demand. Please try clicking the button again shortly.",
        before_code=dom_snippet or "<!-- Failing element snippet unavailable -->",
        after_code="<!-- Review WCAG guidelines for this rule -->",
        wcag_criterion="N/A"
    )