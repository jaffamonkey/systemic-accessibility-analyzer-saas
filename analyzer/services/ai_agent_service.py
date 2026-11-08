from __future__ import annotations
import os
from google import genai
from google.genai import types

# Initialize client using environment variable
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

def analyze_violation_with_ai(rule_id: str, message: str, dom_snippet: str, wcag_criterion: str) -> dict:
    """
    Sends an accessibility violation context to Gemini to generate 
    a contextual explanation, severity evaluation, and precise code fix.
    """
    prompt = f"""
    You are an expert accessibility quality engineer auditing web components against WCAG standards.
    
    Analyze the following accessibility violation and provide a structured JSON response:
    - Rule ID: {rule_id}
    - WCAG Criterion: {wcag_criterion}
    - Error Message: {message}
    - Failing DOM Snippet:
    ```html
    {dom_snippet}
    ```

    Provide your response in the following format:
    1. Explanation: Why this fails accessibility requirements in plain terms.
    2. BeforeCode: The corrected snippet showing the flaw.
    3. AfterCode: The accessible, remediated snippet.
    """

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',  # Fast, low-latency model ideal for pipeline tasks
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,       # Low temperature for deterministic, precise code output
                response_mime_type="application/json",
            ),
        )
        return response.text
    except Exception as e:
        print(f"AI Agent evaluation failed: {e}")
        return None