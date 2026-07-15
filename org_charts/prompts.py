"""Prompt construction for org chart image extraction."""

from __future__ import annotations

SYSTEM_PROMPT = (
    "You are an expert at reading org chart images and extracting the exact "
    "reporting hierarchy as JSON. Respond with a single JSON object only — "
    "no prose, no markdown fences, matching the schema exactly."
)

_USER_PROMPT = """Extract the full reporting hierarchy from this org chart image.

RULES:
1. Identify every person/box. Record their name and job title exactly as printed.
2. A reporting line/arrow/nesting from a box UP to another box means the lower
   person reports to the upper person. "roots" = people with NO manager shown
   above them (top of the chart). There can be multiple roots (e.g. co-CEOs,
   or multiple disconnected charts in one image).
3. Each person's "children" array holds ONLY their direct reports — never list
   a person under more than one parent, and never list indirect reports.
4. GARTNER CLIENT COLOR CODING: look for any legend/key in the image (e.g. a
   swatch + label such as "Blue = Gartner Client") and for consistent color
   highlighting applied to specific people's names/boxes/text.
   - If found: set "legend_detected": true, "legend_raw_text" to the legend
     text you saw, and for each person set "is_gartner_client" (true/false
     based on whether their color matches the client legend color) and
     "raw_color" to the color you observed for them (or "none").
   - If NO legend or color-coding exists anywhere in the image: set
     "legend_detected": false, "legend_raw_text": null, and leave
     "is_gartner_client": null and "raw_color": null for every person. Do not guess.
5. Use "notes" on a person only for genuine reading ambiguities (e.g. "title
   partially obscured"). Omit or set null otherwise.
6. If the image contains no readable org chart at all, return:
   {"roots": [], "legend_detected": false, "legend_raw_text": null}

OUTPUT SCHEMA (JSON object, exact keys):
{
  "roots": [
    {
      "name": "Jane Smith",
      "title": "Chief Executive Officer",
      "is_gartner_client": null,
      "raw_color": null,
      "notes": null,
      "children": [
        {
          "name": "John Doe",
          "title": "VP Sales",
          "is_gartner_client": true,
          "raw_color": "blue",
          "notes": null,
          "children": []
        }
      ]
    }
  ],
  "legend_detected": true,
  "legend_raw_text": "Blue = Gartner Client"
}
"""


def build_user_prompt() -> str:
    return _USER_PROMPT


def build_prompts() -> tuple[str, str]:
    return SYSTEM_PROMPT, build_user_prompt()
