from pathlib import Path
import json
import jsonschema

ROOT = Path(__file__).resolve().parents[1]
errors = []

for skill_dir in (ROOT / "skills").iterdir():
    if not skill_dir.is_dir():
        continue
    input_schema = json.loads((skill_dir / "schemas" / "input.schema.json").read_text(encoding="utf-8"))
    output_schema = json.loads((skill_dir / "schemas" / "output.schema.json").read_text(encoding="utf-8"))
    for example in (skill_dir / "examples").glob("*.json"):
        data = json.loads(example.read_text(encoding="utf-8"))
        schema = output_schema if "output" in example.name else input_schema
        try:
            jsonschema.Draft202012Validator(schema).validate(data)
            print("OK  ", skill_dir.name, example.name)
        except Exception as exc:
            errors.append((skill_dir.name, example.name, str(exc)))
            print("FAIL", skill_dir.name, example.name, exc)

if errors:
    raise SystemExit(1)
