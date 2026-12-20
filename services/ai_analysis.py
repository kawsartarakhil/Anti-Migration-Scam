
import logging

from connections import ai_client
from config import AI_MODEL


async def analyze_with_ai(ad_text, warnings, language=None):
    warning_text = ", ".join(warnings) if warnings else "None detected"


    try:
        response = await ai_client.chat.completions.create(
            model=AI_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": f"""
LANGUAGE:
- Detect the language of the advertisement.
- Respond entirely in the same language as the advertisement.
- Do not use the user's menu language to determine the response language.
- Translate all headings, labels and explanations into the advertisement's language.
- Do not mix languages.

RESPONSE STYLE:
- Never use Markdown bold markers ( ).
- Keep the response under 100 words.
- Use short sentences and simple language.
- Avoid repeating information.
- Give exactly 3 short verification steps.
- Keep each step to one sentence.

Use this structure, translated into the advertisement's language:

📊 Risk level: LOW / MEDIUM / HIGH

⚠️ Warning signs:
List important warning signs or say no major warning signs were detected.

🔎 Information to verify:
List important missing details.

💡 Explanation:
Explain the risk level in 1-2 short sentences.

✅ Next steps:
1. First verification step.
2. Second verification step.
3. Third verification step.
"""
                },
                {
                    "role": "user",
                    "content": f"""
Advertisement:
{ad_text}

Python detected these phrases:
{warning_text}

Analyze this advertisement.
"""
                }
            ],
            temperature=0.2,
            max_tokens=700
        )

        content = response.choices[0].message.content

        if not content:
            raise ValueError("AI returned an empty response")

        return content

    except Exception:
        logging.exception("AMS AI analysis failed")
        raise
