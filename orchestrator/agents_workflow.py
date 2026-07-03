"""
Agents SDK orchestration skeleton for the vertical drama video pipeline.

This module defaults to dry-run planning. Real image/video calls should be enabled only
after prompts, age suitability, and provider routing are approved.
"""
from __future__ import annotations

import asyncio
import base64
import json
import re
from pathlib import Path
from typing import Any, Dict, Optional

import jsonschema
import yaml
from openai import AsyncOpenAI

try:
    from agents import Agent, Runner, trace
except Exception:
    Agent = None
    Runner = None
    trace = None


def load_json(path: str | Path) -> Dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_text(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8")


def load_skill(skill_dir: str | Path) -> Dict[str, Any]:
    skill_dir = Path(skill_dir)
    return {
        "dir": skill_dir,
        "skill": load_json(skill_dir / "skill.json"),
        "instructions": load_text(skill_dir / "prompts" / "system.prompt.md"),
        "input_schema": load_json(skill_dir / "schemas" / "input.schema.json"),
        "output_schema": load_json(skill_dir / "schemas" / "output.schema.json"),
    }


def validate_against_schema(data: Dict[str, Any], schema: Dict[str, Any], label: str) -> None:
    jsonschema.Draft202012Validator(schema).validate(data)


def parse_json_output(text: str) -> Dict[str, Any]:
    text = str(text).strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?", "", text)
        text = re.sub(r"```$", "", text).strip()
    return json.loads(text)


async def run_skill_agent(
    skill: Dict[str, Any],
    input_payload: Dict[str, Any],
    *,
    model: str = "gpt-5.5",
    max_attempts: int = 2,
) -> Dict[str, Any]:
    if Agent is None or Runner is None:
        raise RuntimeError("openai-agents is not installed. Run: pip install -r requirements.txt")

    validate_against_schema(input_payload, skill["input_schema"], f"{skill['skill']['name']} input")

    instructions = skill["instructions"] + "\n\nReturn ONLY valid JSON matching this output schema:\n" + json.dumps(
        skill["output_schema"], ensure_ascii=False
    )

    agent = Agent(
        name=skill["skill"].get("display_name", skill["skill"]["name"]),
        instructions=instructions,
        model=model,
    )

    payload_text = json.dumps(input_payload, ensure_ascii=False, indent=2)
    last_error: Optional[Exception] = None

    for attempt in range(1, max_attempts + 1):
        result = await Runner.run(agent, payload_text)
        try:
            output = parse_json_output(result.final_output)
            validate_against_schema(output, skill["output_schema"], f"{skill['skill']['name']} output")
            return output
        except Exception as exc:
            last_error = exc
            payload_text = (
                "Your previous output failed JSON/schema validation. "
                f"Error: {exc}\n\nReturn corrected JSON only.\n\nOriginal input:\n"
                + json.dumps(input_payload, ensure_ascii=False, indent=2)
            )

    raise RuntimeError(f"Skill failed validation after {max_attempts} attempts: {last_error}")


async def create_image_from_request(
    client: AsyncOpenAI,
    request: Dict[str, Any],
    *,
    output_dir: Path,
    dry_run: bool = True,
) -> Dict[str, Any]:
    shot = request["shot_number"]
    out_path = output_dir / f"shot_{shot:02d}_start_frame.png"

    if dry_run:
        return {
            "shot_number": shot,
            "asset_id": request.get("expected_output_asset_id", f"shot_{shot:02d}_start_frame"),
            "local_path": str(out_path),
            "contains_human_face": True,
            "approved": False,
            "dry_run": True,
            "prompt": request["prompt"],
        }

    params = request.get("render_parameters", {})
    result = await client.images.generate(
        model=params.get("model", "gpt-image-2"),
        prompt=request["prompt"],
        size=params.get("size", "1024x1536"),
        quality=params.get("quality", "high"),
        n=params.get("n", 1),
    )
    img_b64 = result.data[0].b64_json
    out_path.write_bytes(base64.b64decode(img_b64))
    return {
        "shot_number": shot,
        "asset_id": request.get("expected_output_asset_id", f"shot_{shot:02d}_start_frame"),
        "local_path": str(out_path),
        "contains_human_face": True,
        "approved": True,
        "dry_run": False,
    }


def openai_video_input_reference_allowed(frame: Dict[str, Any], enforce: bool = True) -> bool:
    """Current OpenAI Videos API rejects input images with human faces; keep this gate explicit."""
    if not enforce:
        return True
    return not bool(frame.get("contains_human_face", True))



async def create_video_clip_veo31(
    client: AsyncOpenAI,
    clip: Dict[str, Any],
    *,
    output_dir: Path,
    dry_run: bool = True,
) -> Dict[str, Any]:
    """Prepare or submit a Veo 3.1 clip request.

    This function is provider-contract oriented. Wire the actual Veo 3.1 endpoint in production.
    In dry-run mode it returns the request payload only.
    """
    provider_request = clip["provider_request"].get("veo31_request", {})
    payload: Dict[str, Any] = {
        "model": provider_request.get("model", "veo-3.1"),
        "mode": provider_request.get("mode", "first_last_frame_to_video"),
        "prompt": provider_request.get("prompt", clip["prompt"]),
        "duration_seconds": provider_request.get("duration_seconds", clip["duration_seconds"]),
        "aspect_ratio": provider_request.get("aspect_ratio", "9:16"),
        "resolution": provider_request.get("resolution", "1080p"),
        "generate_audio": provider_request.get("generate_audio", True),
        "first_frame": provider_request.get("first_frame") or clip.get("start_frame_reference"),
        "last_frame": provider_request.get("last_frame") or clip.get("end_frame_reference"),
        "reference_images": provider_request.get("reference_images", []),
    }

    if dry_run:
        return {
            "clip_number": clip["clip_number"],
            "dry_run": True,
            "veo31_payload": payload,
            "status": "planned",
        }

    raise NotImplementedError("Wire the concrete Veo 3.1 provider endpoint here.")


async def run_episode_pipeline(config_path: str, episode_input_path: str) -> Dict[str, Any]:
    config = yaml.safe_load(Path(config_path).read_text(encoding="utf-8"))
    dry_run = bool(config.get("dry_run", True))
    model = config.get("model_for_planning", "gpt-5.5")

    episode_input = load_json(episode_input_path)
    out_dir = Path("outputs")
    out_dir.mkdir(exist_ok=True)

    skill_registry = {}
    for key, skill_path in config.get("paths", {}).items():
        p = Path(skill_path)
        if p.exists():
            skill_registry[key] = load_skill(p)

    client = AsyncOpenAI()

    # This is a skeleton: wire skill outputs into the next skill's input.
    # Keep checkpoints between stages for user edits/approval.
    results: Dict[str, Any] = {
        "dry_run": dry_run,
        "episode_input": episode_input,
        "loaded_skills": list(skill_registry.keys()),
        "recommended_flow": [
            "drama_skill -> episode_json",
            "character_skill -> character visual prompts",
            "render character references",
            "storyboard_skill -> 9-shot storyboard_handoff_json",
            "start_frame_skill -> 9 start frame image requests",
            "render/approve start frames",
            "video_prompt_skill -> clip requests + assembly manifest",
            "render clips with selected provider",
            "assemble final mp4",
        ],
        "openai_video_note": "If start frames contain human faces and restrictions are enforced, OpenAI video input_reference will be omitted or routed externally.",
    }
    return results


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.example.yaml")
    parser.add_argument("--episode-input", required=True)
    args = parser.parse_args()
    print(json.dumps(asyncio.run(run_episode_pipeline(args.config, args.episode_input)), ensure_ascii=False, indent=2))
