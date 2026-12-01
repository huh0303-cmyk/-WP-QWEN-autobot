"""Bounded generation of complete narration/metadata JSON; never salvage fragments."""
import json
import re


def generate_documentary_json(generate, prompt, fields, temperature):
    for attempt in range(2):
        instruction = prompt if attempt == 0 else prompt + (
            '\nYour previous response was invalid JSON or missing required fields. '
            'Return one complete JSON object. Escape embedded quotes and newlines inside strings. '
            'Do not include commentary, markdown, or trailing commas.')
        text = generate(instruction, temperature=temperature)
        try:
            clean = re.sub(r'^```(?:json)?\s*|\s*```$', '', text.strip(), flags=re.IGNORECASE)
            data = json.loads(clean)
            if not isinstance(data, dict):
                continue
            if any(not isinstance(data.get(key), kind) or not data[key] for key, kind in fields.items()):
                continue
            if any(not isinstance(x, str) or not x.strip() for x in data.get('tags', [])):
                continue
            return data
        except (ValueError, TypeError):
            continue
    raise RuntimeError('DOCUMENTARY_JSON_INVALID: two complete-response attempts failed; production blocked before upload')
