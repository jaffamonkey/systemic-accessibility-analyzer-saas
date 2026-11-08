from __future__ import annotations
import os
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

def get_ai_code_fix(rule_id: str, message: str, dom_snippet: str) -> AccessibilityCodeFix | None:
    prompt = f"""
    Analyze this accessibility failure and provide a remediation code fix:
    - Rule ID: {rule_id}
    - Diagnostic Message: {message}
    - Failing DOM:
    ```html
    {dom_snippet}
    ```
    """
    try:
        response = client.models.generate_content(
            model='gemini-3.8-flash',  # Updated model name
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=AccessibilityCodeFix,
                temperature=0.1,
            ),
        )
        return response.parsed
    except Exception as e:
        print(f"AI generation failed: {e}")
        return None