# CODEX IMPLEMENTATION SPEC
# Vertical Drama End-to-End Video Pipeline

Version: 1.0.0  
Date: 2026-07-03  
Target implementer: Codex / Codex CLI / Codex cloud workspace  
Primary language: Python 3.11+  
Primary runtime: OpenAI Agents SDK + OpenAI Python SDK  
Primary goal: Implement an end-to-end, provider-agnostic pipeline that chains the existing vertical drama skills into a production workflow from story brief to final video prompt pack, start-frame assets, video clip requests, QC, repair loops, and final assembly manifest.

---

## 0. Executive Summary

Implement a Python package and CLI service that runs the full vertical drama production pipeline:

```text
User story brief / product tie-in / age control
  -> Drama Script Skill
  -> Character Visual Bible Skill
  -> Character reference image prompts
  -> Character reference images
  -> Storyboard Shotgrid Skill
  -> 9 cinematic storyboard shots / 3x3 vertical grid plan
  -> Shot Start Frame Render Skill
  -> 9 approved vertical cinematic start frames
  -> Video Motion Prompt Pack Skill
  -> per-shot video prompts + provider-specific requests
  -> video rendering adapters
  -> clip QC / repair loop
  -> 60-second vertical MP4 assembly manifest
```

This implementation must be **modular**, **schema-validated**, **dry-run capable**, and **provider-agnostic**. The workflow must let humans approve or repair any stage before continuing.

The system must not assume a single video provider can support every desired feature. OpenAI Videos API currently supports prompt-based video generation and `input_reference` image guidance, but OpenAI docs also state that input images with human faces are currently rejected and character uploads depicting human likeness are blocked by default. Therefore, human-character start-frame video must use a capability gate and either route to an external image-to-video adapter, use OpenAI prompt-only fallback, or mark the clip for manual review.

---

## 1. Official API Facts To Respect

Use these facts when implementing capability gates:

1. OpenAI Agents SDK:
   - Agents are LLMs configured with instructions, tools, optional handoffs, guardrails, and structured outputs.
   - `Runner.run(...)` executes agent workflows.
   - The SDK supports function tools, handoffs, sessions, guardrails, and tracing.

2. OpenAI Images:
   - GPT Image models can generate or edit images.
   - The Responses API can call image generation as a tool.
   - The Images API can generate images and can optionally use images as input.

3. OpenAI Videos:
   - Videos API can create videos from prompts.
   - Videos API supports optional `input_reference` as either `file_id` or `image_url`.
   - `input_reference` is intended to guide the opening frame of a generation.
   - Allowed `seconds` values are `"4"`, `"8"`, and `"12"`.
   - Allowed vertical sizes include `"720x1280"` and `"1024x1792"`.
   - Video jobs are asynchronous and should be polled or handled by webhook.
   - The official Sora guide states current restrictions include:
     - only under-18-suitable content,
     - copyrighted characters/music rejected,
     - real people cannot be generated,
     - character uploads depicting human likeness are blocked by default,
     - input images with human faces are currently rejected.

4. Implementation implication:
   - Do not blindly attach human-face start frames to OpenAI Videos requests.
   - Add `ProviderCapabilities`.
   - Add `VideoRoutingPolicy`.
   - Add per-clip `execution_status`.
   - Keep an external image-to-video adapter interface even if only a stub initially.

Official docs to keep in repository comments:
- Agents SDK: https://openai.github.io/openai-agents-python/
- Agents running: https://openai.github.io/openai-agents-python/running_agents/
- Agents tracing: https://openai.github.io/openai-agents-python/tracing/
- OpenAI image guide: https://platform.openai.com/docs/guides/images
- OpenAI video guide: https://platform.openai.com/docs/guides/video-generation
- OpenAI video create API: https://platform.openai.com/docs/api-reference/videos/create
- Codex docs: https://developers.openai.com/codex

---

## 2. Repository Target Structure

Codex must create or update the repository into this structure:

```text
vertical-video-pipeline/
├── pyproject.toml
├── README.md
├── AGENTS.md
├── .env.example
├── config/
│   ├── default.yaml
│   ├── providers.example.yaml
│   └── duration_profiles.yaml
├── skills/
│   ├── vertical-drama-script-builder-skill/
│   ├── character-visual-bible-skill/
│   ├── storyboard-shotgrid-skill/
│   ├── shot-start-frame-render-skill/
│   └── video-motion-prompt-pack-skill/
├── src/
│   └── vertical_video_pipeline/
│       ├── __init__.py
│       ├── cli.py
│       ├── config.py
│       ├── logging.py
│       ├── paths.py
│       ├── schemas/
│       │   ├── __init__.py
│       │   ├── skill.py
│       │   ├── assets.py
│       │   ├── providers.py
│       │   ├── runs.py
│       │   └── qc.py
│       ├── skill_runtime/
│       │   ├── __init__.py
│       │   ├── loader.py
│       │   ├── validator.py
│       │   ├── agent_runner.py
│       │   ├── prompt_builder.py
│       │   └── repair.py
│       ├── pipeline/
│       │   ├── __init__.py
│       │   ├── run_context.py
│       │   ├── orchestrator.py
│       │   ├── checkpoints.py
│       │   ├── approvals.py
│       │   ├── duration.py
│       │   └── artifacts.py
│       ├── media/
│       │   ├── __init__.py
│       │   ├── asset_store.py
│       │   ├── image_rendering.py
│       │   ├── video_rendering.py
│       │   ├── assembly.py
│       │   ├── subtitles.py
│       │   └── qc.py
│       ├── providers/
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── openai_images.py
│       │   ├── openai_videos.py
│       │   ├── external_image_to_video.py
│       │   └── mock.py
│       ├── api/
│       │   ├── __init__.py
│       │   ├── app.py
│       │   ├── routes_runs.py
│       │   ├── routes_assets.py
│       │   └── routes_webhooks.py
│       └── utils/
│           ├── json.py
│           ├── retry.py
│           ├── time.py
│           └── files.py
├── tests/
│   ├── conftest.py
│   ├── fixtures/
│   │   ├── minimal_story_input.th.json
│   │   ├── drama_output.sample.json
│   │   ├── character_manifest.sample.json
│   │   ├── storyboard_handoff.sample.json
│   │   ├── start_frame_manifest.sample.json
│   │   └── video_prompt_pack.sample.json
│   ├── test_skill_schema_validation.py
│   ├── test_skill_runner_dry_run.py
│   ├── test_duration_profiles.py
│   ├── test_provider_capabilities.py
│   ├── test_openai_video_policy.py
│   ├── test_pipeline_dry_run.py
│   ├── test_asset_store.py
│   └── test_cli.py
└── scripts/
    ├── run_dry_episode.py
    ├── render_start_frames.py
    ├── render_video_clips.py
    └── assemble_episode.py
```

If the repository already contains some of these skills, do not overwrite them unless the schema or file is clearly incomplete. Add backward-compatible loaders.

---

## 3. Non-Negotiable Product Requirements

### 3.1 Input must remain simple for users

The user should be able to run the pipeline with a minimal input:

```json
{
  "locale": "th",
  "story_title": "ลายเซ็นบนซองเอกสาร",
  "duration_seconds": 60,
  "story_brief": "เลขาฝึกงานถูกใส่ร้ายว่าปลอมลายเซ็นผู้บริหาร แต่จริง ๆ เธอเป็นผู้ตรวจสอบลับจากบริษัทแม่",
  "characters": [
    { "character_id": "khaohom", "name": "ข้าวหอม", "role": "เลขาฝึกงาน / ผู้ตรวจสอบลับ" },
    { "character_id": "jenjira", "name": "เจนจิรา", "role": "หัวหน้าแผนก / คนใส่ร้าย" }
  ],
  "age_control": { "target_age_group": "teens" }
}
```

The LLM/skill chain must infer:
- story beats,
- episode structure,
- 9-shot storyboard,
- character visual bible,
- cinematic start frame prompts,
- motion prompts,
- QC/repair lists,
- assembly manifest.

### 3.2 60-second vertical output

Every episode batch produces a 60-second vertical plan:
- 9 storyboard shots.
- 9 start-frame image requests.
- 9 video clip requests by default.
- Duration profile must sum exactly to 60 seconds.

Default duration profile:

```json
[8, 8, 8, 4, 8, 8, 4, 8, 4]
```

This profile uses only OpenAI Videos-compatible durations of 4 and 8 seconds.

### 3.3 Character-reference-first storyboard

The storyboard must not rely only on textual facial descriptions. It must:
- generate character visual bible prompts first,
- render or accept character reference assets,
- list required character references per storyboard shot,
- list required character references per start-frame image request.

### 3.4 Human-in-the-loop checkpoints

The pipeline must support pause/approve/repair after:
1. drama script,
2. character visual bible,
3. character reference images,
4. storyboard 3x3,
5. start-frame image requests,
6. rendered start frames,
7. video prompt pack,
8. video clip outputs,
9. final assembly.

Dry-run mode must not call any paid/rendering APIs.

### 3.5 Provider-agnostic video generation

OpenAI video adapter must exist, but the system must not hard-depend on it for human-face start-frame video. Implement:
- `OpenAIVideoProvider`
- `ExternalImageToVideoProvider`
- `MockVideoProvider`

Provider routing must be based on:
- requested mode,
- whether the start frame contains human face,
- account/provider capability,
- target age rating,
- content policy constraints.

### 3.6 Outputs

Every run must create:

```text
outputs/{run_id}/
├── input.normalized.json
├── 01_drama_script.json
├── 02_character_visual_bible.json
├── 03_character_assets_manifest.json
├── 04_storyboard_shotgrid.json
├── 05_start_frame_render_plan.json
├── 06_start_frame_manifest.json
├── 07_video_motion_prompt_pack.json
├── 08_video_clip_manifest.json
├── 09_assembly_manifest.json
├── 10_qc_report.json
├── readable_summary.md
└── run_log.jsonl
```

---

## 4. Architecture

### 4.1 Core modules

#### `skill_runtime.loader`
Implement:

```python
@dataclass
class SkillPackage:
    root: Path
    manifest: dict
    input_schema: dict
    ui_schema: dict
    output_schema: dict
    system_prompt: str
    help_files: dict[str, str]
```

Methods:
- `load_skill(path: Path) -> SkillPackage`
- `discover_skills(skills_dir: Path) -> dict[str, SkillPackage]`
- Validate required files:
  - `skill.json`
  - `schemas/input.schema.json`
  - `schemas/ui.schema.json`
  - `schemas/output.schema.json`
  - `prompts/system.prompt.md`

#### `skill_runtime.validator`
Implement:
- `validate_input(skill, payload)`
- `validate_output(skill, payload)`
- `validate_all_examples(skill)`
- `ValidationErrorReport` with:
  - `path`,
  - `message`,
  - `schema_path`,
  - `instance_snippet`.

Use `jsonschema.Draft202012Validator`.

#### `skill_runtime.agent_runner`
Implement wrapper around OpenAI Agents SDK:

```python
class SkillAgentRunner:
    async def run_skill(
        self,
        skill: SkillPackage,
        payload: dict,
        *,
        model: str,
        max_attempts: int = 2,
        trace_id: str | None = None,
    ) -> dict:
        ...
```

Implementation:
1. Validate input.
2. Build instructions:
   - skill system prompt,
   - output schema,
   - "Return JSON only."
3. Create Agent.
4. Use `Runner.run(...)`.
5. Parse JSON.
6. Validate output.
7. On failure, retry with schema error summary.
8. Save raw model outputs for debug.

Do not require the user to see raw chain-of-thought. Save only final outputs, validation errors, and tool traces.

#### `pipeline.orchestrator`
Implement:

```python
class EpisodePipeline:
    async def run(
        self,
        user_input: dict,
        *,
        mode: Literal["dry_run", "plan_only", "render_images", "render_video", "full"],
        run_id: str | None = None,
    ) -> RunResult:
        ...
```

Stages:
1. Normalize user input.
2. Run Drama Script Skill.
3. Run Character Visual Bible Skill.
4. Generate or import character reference assets.
5. Run Storyboard Shotgrid Skill.
6. Run Shot Start Frame Render Skill.
7. Render or import 9 start frames.
8. Run Video Motion Prompt Pack Skill.
9. Render video clips if enabled.
10. Assemble final manifest.
11. Run QC summary.

Each stage must be independently callable.

#### `pipeline.checkpoints`
Implement:
- `Checkpoint`
- `ApprovalState`
- `RepairRequest`
- `CheckpointStore`

Store approvals in JSON files:

```text
outputs/{run_id}/checkpoints/{stage_name}.approval.json
```

#### `media.asset_store`
Implement a local asset registry:

```python
class AssetStore:
    def register_file(path: Path, asset_type: str, metadata: dict) -> AssetRecord
    def get(asset_id: str) -> AssetRecord
    def list_by_run(run_id: str) -> list[AssetRecord]
```

Asset metadata must include:
- `asset_id`
- `run_id`
- `stage`
- `asset_type`
- `local_path`
- `file_id`
- `image_url`
- `contains_human_face`
- `approved`
- `qc_status`
- `created_at`

### 4.2 Provider interfaces

#### `providers.base`

```python
@dataclass
class ProviderCapabilities:
    supports_image_generation: bool = False
    supports_image_references: bool = False
    supports_video_generation: bool = False
    supports_video_input_reference: bool = False
    supports_human_face_input_reference: bool = False
    supports_human_likeness_character_asset: bool = False
    allowed_video_seconds: tuple[int, ...] = (4, 8, 12)
    allowed_video_sizes: tuple[str, ...] = ("720x1280", "1024x1792")
```

```python
class ImageProvider(Protocol):
    async def generate_image(self, request: ImageRenderRequest) -> ImageRenderResult: ...

class VideoProvider(Protocol):
    async def generate_clip(self, request: VideoClipRequest) -> VideoClipResult: ...
    def capabilities(self) -> ProviderCapabilities: ...
```

#### `providers.openai_images`
Use OpenAI Image API or Responses image generation tool.

Required modes:
- `generate_from_prompt(prompt)`
- `generate_with_references(prompt, reference_assets)` if supported by chosen API mode.
- `dry_run` returns request payload without API call.

#### `providers.openai_videos`
Use OpenAI Videos API.

Required behavior:
- Create video job.
- Poll until complete.
- Download content.
- Handle `failed` status.
- If `input_reference` contains human face and `supports_human_face_input_reference` is false, route according to policy:
  - `blocked`
  - `prompt_only_fallback`
  - `external_provider_required`.

OpenAI request skeleton:

```python
payload = {
    "model": "sora-2-pro",
    "prompt": prompt,
    "seconds": "8",
    "size": "1024x1792"
}
if allowed_input_reference:
    payload["input_reference"] = {"file_id": file_id}
```

#### `providers.external_image_to_video`
Implement interface, not provider-specific SDK hard-coding. Use config-driven HTTP adapter:

```yaml
external_image_to_video:
  base_url: ""
  api_key_env: "EXTERNAL_I2V_API_KEY"
  create_endpoint: "/v1/video"
  status_endpoint: "/v1/video/{job_id}"
  download_endpoint: "/v1/video/{job_id}/content"
```

The adapter must support:
- dry-run,
- create job,
- poll job,
- download clip,
- timeout,
- retries,
- error mapping.

#### `providers.mock`
Returns deterministic placeholder JSON artifacts and tiny placeholder files for tests.

---

## 5. Data Contracts

### 5.1 Normalized user input

Create `NormalizedEpisodeInput`:

```python
class NormalizedEpisodeInput(BaseModel):
    locale: Literal["th", "en"] = "th"
    story_title: str
    duration_seconds: Literal[60] = 60
    story_brief: str
    characters: list[InputCharacter]
    age_control: AgeControl = AgeControl(target_age_group="teens")
    tie_in: TieIn | None = None
    episode_number: int = 1
    series_control: dict | None = None
```

### 5.2 Run result

```python
class RunResult(BaseModel):
    run_id: str
    status: Literal["planned", "waiting_approval", "rendered", "failed", "completed"]
    output_dir: str
    artifacts: dict[str, str]
    checkpoints: dict[str, str]
    next_action: str | None
    errors: list[RunError] = []
```

### 5.3 Video routing decision

```python
class VideoRoutingDecision(BaseModel):
    clip_number: int
    requested_provider: str
    selected_provider: str
    openai_input_reference_allowed: bool
    reason: str
    execution_status: Literal[
        "ready",
        "blocked",
        "fallback_prompt_only",
        "external_provider_required",
        "manual_review_required"
    ]
```

### 5.4 QC result

```python
class QCResult(BaseModel):
    stage: str
    passed: bool
    score: float
    issues: list[QCIssue]
    recommended_repairs: list[RepairRequest]
```

---

## 6. CLI Requirements

Use Typer or Click. Prefer Typer.

Commands:

```bash
vdflow validate-skills --skills-dir skills/
vdflow run-dry --input examples/minimal_story_input.th.json --out outputs/demo
vdflow plan --input examples/minimal_story_input.th.json --out outputs/demo
vdflow render-images --run outputs/demo --provider openai
vdflow render-videos --run outputs/demo --provider hybrid
vdflow assemble --run outputs/demo
vdflow qc --run outputs/demo
vdflow repair --run outputs/demo --stage storyboard --instruction "ทำให้ shot 4 dramatic กว่านี้"
```

### Command behavior

#### `validate-skills`
- Load all skills.
- Validate manifests.
- Validate schemas parse.
- Validate example inputs/outputs.
- Exit nonzero if any invalid.

#### `run-dry`
- No external API calls.
- Must generate all intermediate JSON files using mock providers or skill agents depending config.
- If no OpenAI key, run in mock-only mode.

#### `plan`
- Run LLM planning skills but do not call image/video generation providers.

#### `render-images`
- Use start frame render plan to create images.
- Update `06_start_frame_manifest.json`.

#### `render-videos`
- Use video motion prompt pack.
- Respect provider capability gate.
- Update `08_video_clip_manifest.json`.

#### `assemble`
- Generate FFmpeg concat manifest.
- If clips exist locally, run ffmpeg if installed.
- If ffmpeg unavailable, output exact command instructions.

---

## 7. API Server Requirements

Implement optional FastAPI server:

```bash
vdflow serve --host 0.0.0.0 --port 8080
```

Routes:

```text
POST   /runs
GET    /runs/{run_id}
GET    /runs/{run_id}/artifacts
POST   /runs/{run_id}/approve/{stage}
POST   /runs/{run_id}/repair/{stage}
POST   /assets/upload
GET    /assets/{asset_id}
POST   /webhooks/openai/videos
```

API mode can be minimal but must compile and pass tests.

---

## 8. Skill Chain Details

### 8.1 Stage 1: Drama Script Skill

Input:
- minimal user input.
- target duration 60 seconds.
- age control.
- optional tie-in.
- series context if present.

Output expected:
- readable script.
- structured JSON.
- episode scenes.
- storyboard handoff JSON or enough scenes for the next skill.
- age review.

If drama skill is not installed, create a compatibility adapter that can transform minimal input directly into a draft `story_source` for the Storyboard Skill. Do not block the rest of the pipeline.

### 8.2 Stage 2: Character Visual Bible Skill

Input:
- characters from drama output.
- story context.
- target visual tone.
- age control.

Output:
- prompt pack for each character.
- attachment manifest.

Implementation should support two modes:
1. prompt-only character bible,
2. live image render via image provider.

### 8.3 Stage 3: Character Images

For each character:
- render primary portrait.
- render full body if enabled.
- render expression sheet if enabled.
- store outputs in `AssetStore`.
- mark `contains_human_face=true`.

Human approval:
- required by default unless config `auto_approve_generated_character_refs=true`.

### 8.4 Stage 4: Storyboard Shotgrid

Input:
- drama output or source text.
- character assets.
- 60 seconds.
- 3x3.
- 9:16.

Output:
- exactly 9 shots.
- each shot has:
  - shot number,
  - timecode,
  - narrative purpose,
  - characters,
  - required character refs,
  - visual description,
  - image prompt,
  - negative prompt,
  - continuity notes.

### 8.5 Stage 5: Start Frame Render Plan

Input:
- storyboard handoff JSON.
- character reference manifest.

Output:
- exactly 9 image render requests.
- each request maps to one shot.
- each request includes reference assets.
- each request includes QC checklist.
- each request includes repair prompt template.

### 8.6 Stage 6: Start Frame Images

Render or import each start frame:
- all must be vertical.
- all must be cinematic.
- all must be approved before video generation in strict mode.

Store:
```text
assets/start_frames/shot_01_start_frame.png
...
assets/start_frames/shot_09_start_frame.png
```

### 8.7 Stage 7: Video Motion Prompt Pack

Input:
- storyboard handoff JSON.
- start frame manifest.
- video target.
- OpenAI/video provider policy.

Output:
- clip requests.
- provider feasibility.
- OpenAI request payloads where executable.
- external provider request payloads where needed.
- assembly manifest.
- repair loop.

### 8.8 Stage 8: Video Rendering

Render each clip using selected provider.

Default 9-clip schedule:
- clip 1: 8s
- clip 2: 8s
- clip 3: 8s
- clip 4: 4s
- clip 5: 8s
- clip 6: 8s
- clip 7: 4s
- clip 8: 8s
- clip 9: 4s

The sum must be verified as exactly 60s.

### 8.9 Stage 9: Assembly

Produce:
- `concat.txt`
- `subtitles.srt`
- `audio_plan.json`
- `ffmpeg_command.sh`
- final output path:
  - `final_episode_60s_vertical.mp4`

If ffmpeg is installed:
- assemble automatically.
If not:
- create exact shell script and mark status as `assembly_ready`.

---

## 9. Duration Logic

Create `config/duration_profiles.yaml`:

```yaml
duration_60s_9_shots:
  total_seconds: 60
  clip_count: 9
  durations: [8, 8, 8, 4, 8, 8, 4, 8, 4]
  openai_compatible: true

duration_60s_6_clips:
  total_seconds: 60
  clip_count: 6
  durations: [12, 8, 12, 8, 12, 8]
  openai_compatible: true

duration_60s_5_clips:
  total_seconds: 60
  clip_count: 5
  durations: [12, 12, 12, 12, 12]
  openai_compatible: true
```

Implement:
```python
def validate_duration_profile(profile: DurationProfile, allowed_seconds: set[int]) -> None:
    assert sum(profile.durations) == profile.total_seconds
    assert all(d in allowed_seconds for d in profile.durations)
```

---

## 10. Provider Capability Gate

Implement this exact logic:

```python
def route_video_clip(
    clip: VideoClipRequest,
    provider_caps: ProviderCapabilities,
    policy: VideoRoutingPolicy,
) -> VideoRoutingDecision:
    has_human_face = clip.start_frame_reference.contains_human_face

    if clip.use_start_frame_as_input_reference:
        if not provider_caps.supports_video_input_reference:
            return prompt_only_or_external("provider does not support video input_reference")

        if has_human_face and not provider_caps.supports_human_face_input_reference:
            if policy.if_human_face_start_frame == "prompt_only_fallback":
                return fallback_prompt_only("human-face input_reference not supported")
            if policy.if_human_face_start_frame == "route_to_external_provider":
                return external_required("human-face input_reference not supported")
            return blocked("human-face input_reference not supported")

    return ready()
```

OpenAI default capabilities:

```python
ProviderCapabilities(
    supports_video_generation=True,
    supports_video_input_reference=True,
    supports_human_face_input_reference=False,
    supports_human_likeness_character_asset=False,
    allowed_video_seconds=(4, 8, 12),
    allowed_video_sizes=("720x1280", "1280x720", "1024x1792", "1792x1024")
)
```

External provider capabilities should come from config.

---

## 11. QC and Repair Loop

### 11.1 QC stages

Implement QC at these stages:
- `script_qc`
- `character_visual_qc`
- `storyboard_qc`
- `start_frame_prompt_qc`
- `start_frame_image_qc`
- `video_prompt_qc`
- `video_clip_qc`
- `assembly_qc`

### 11.2 Start frame QC checklist

For each start frame:
- vertical aspect ratio,
- correct character identity,
- correct wardrobe,
- correct props,
- correct emotion,
- cinematic lighting,
- no extra characters,
- no distorted hands/face,
- matches shot narrative purpose.

### 11.3 Video clip QC checklist

For each clip:
- starts from intended frame if provider supports it,
- no face morphing,
- no outfit drift,
- no prop disappearance,
- camera motion not chaotic,
- duration correct,
- subtitle/dialogue timing plausible,
- clip ending works with next clip.

### 11.4 Repair commands

`vdflow repair` must accept:
- stage,
- artifact id,
- instruction.

Examples:
```bash
vdflow repair --run outputs/demo --stage start-frame --shot 4 --instruction "ภาพตัวละครหน้าเพี้ยน ให้คุมใบหน้าตาม reference และลดแสงสีฟ้า"
vdflow repair --run outputs/demo --stage video-clip --clip 2 --instruction "motion กล้องแรงเกินไป ให้ค่อย ๆ push-in และคุมหน้าให้นิ่ง"
```

---

## 12. Safety and Age Control

The pipeline must preserve `age_control` from the script skill to all downstream stages.

Rules:
- Under-18 target must not generate sexualized content.
- Avoid graphic violence.
- Avoid illegal/dangerous imitable behavior.
- OpenAI video path must enforce under-18-suitable content by default.
- Product tie-in must not use unsupported health/medical claims.
- If content exceeds target rating, repair prompt must downgrade intensity without destroying retention.

Implement:
```python
def build_age_safety_instruction(age_control: AgeControl) -> str:
    ...
```

Add to every skill prompt invocation.

---

## 13. Tie-in Product Handling

The pipeline must carry `tie_in` metadata through:
- drama script,
- storyboard,
- start frame,
- video prompt,
- subtitles/caption.

Rules:
- tie-in is optional,
- never force product into every episode,
- product cannot solve story conflict unrealistically,
- product scenes must include `story_function`,
- add compliance check for product claims.

Output:
```json
{
  "tie_in_usage": {
    "enabled": true,
    "episode_has_tie_in": true,
    "shot_numbers": [3],
    "story_function": "memory_trigger",
    "claims_review": {
      "unsupported_claims_detected": false
    }
  }
}
```

---

## 14. Configuration

### 14.1 `.env.example`

```bash
OPENAI_API_KEY=
OPENAI_AGENTS_DISABLE_TRACING=0
EXTERNAL_I2V_API_KEY=
EXTERNAL_I2V_BASE_URL=
VDFLOW_OUTPUT_DIR=outputs
VDFLOW_DEFAULT_MODEL=gpt-5.5
VDFLOW_IMAGE_MODEL=gpt-image-2
VDFLOW_VIDEO_MODEL=sora-2-pro
```

### 14.2 `config/default.yaml`

```yaml
runtime:
  default_mode: dry_run
  output_dir: outputs
  model_for_planning: gpt-5.5
  max_skill_retries: 2

images:
  provider: openai
  model: gpt-image-2
  size: 1024x1536
  quality: high
  auto_approve_generated_character_refs: false
  auto_approve_start_frames: false

video:
  provider: hybrid
  openai_model: sora-2-pro
  openai_size: 1024x1792
  policy:
    if_human_face_start_frame: route_to_external_provider
    allow_prompt_only_fallback: true
    enforce_openai_current_restrictions: true

assembly:
  fps: 24
  format: mp4
  resolution: 1080x1920
```

---

## 15. Tests

### 15.1 Unit tests

Implement all:

```text
test_skill_schema_validation.py
test_skill_runner_dry_run.py
test_duration_profiles.py
test_provider_capabilities.py
test_openai_video_policy.py
test_pipeline_dry_run.py
test_asset_store.py
test_cli.py
```

### 15.2 Key test cases

#### Duration test
- default profile sums to 60.
- every duration is in {4, 8, 12}.
- invalid profile raises.

#### OpenAI video gate test
Input:
```python
contains_human_face=True
provider=openai_videos
use_start_frame_as_input_reference=True
policy.if_human_face_start_frame="route_to_external_provider"
```
Expected:
```python
execution_status == "external_provider_required"
```

#### Prompt-only fallback test
Expected:
```python
execution_status == "fallback_prompt_only"
openai_payload has no input_reference
```

#### Dry pipeline test
- minimal input runs to all JSON artifacts.
- no API key required.
- no network call.
- exactly 9 storyboard shots.
- exactly 9 start frame requests.
- exactly 9 video clip requests.
- assembly manifest target duration = 60.

#### Schema validation test
Every skill example input and output must validate.

### 15.3 Live tests

Mark with `pytest.mark.live`.

Skip unless:
```bash
RUN_LIVE_OPENAI_TESTS=1
OPENAI_API_KEY is set
```

Live tests must be small and optional.

---

## 16. Implementation Milestones For Codex

### Milestone 1: Project scaffolding
- Create pyproject.
- Add src package.
- Add CLI skeleton.
- Add config loader.
- Add AGENTS.md.
- Add `.env.example`.

Acceptance:
```bash
pip install -e ".[dev]"
vdflow --help
pytest tests/test_duration_profiles.py
```

### Milestone 2: Skill loading and validation
- Implement loader.
- Implement schema validator.
- Implement `vdflow validate-skills`.

Acceptance:
```bash
vdflow validate-skills --skills-dir skills
```

### Milestone 3: Agents SDK skill runner
- Implement `SkillAgentRunner`.
- Add JSON-only output validation retry.
- Add dry/mock runner option.

Acceptance:
```bash
vdflow run-dry --input tests/fixtures/minimal_story_input.th.json --out outputs/demo
```

### Milestone 4: Asset store
- Implement local asset registry.
- Implement file registration.
- Implement manifest writing.

Acceptance:
```bash
pytest tests/test_asset_store.py
```

### Milestone 5: Image adapters
- Implement mock image provider.
- Implement OpenAI image provider.
- Implement request generation without live call in dry-run.

Acceptance:
```bash
vdflow render-images --run outputs/demo --provider mock
```

### Milestone 6: Video routing and adapters
- Implement provider capabilities.
- Implement OpenAI videos adapter.
- Implement external image-to-video HTTP stub.
- Implement mock video provider.

Acceptance:
```bash
pytest tests/test_openai_video_policy.py
vdflow render-videos --run outputs/demo --provider mock
```

### Milestone 7: Assembly
- Implement concat manifest.
- Implement ffmpeg command writer.
- Run ffmpeg if available.

Acceptance:
```bash
vdflow assemble --run outputs/demo
```

### Milestone 8: QC and repair loop
- Implement stage QC.
- Implement repair command that edits prompt instructions and regenerates target stage artifact.

Acceptance:
```bash
vdflow qc --run outputs/demo
vdflow repair --run outputs/demo --stage storyboard --shot 4 --instruction "เพิ่มความ dramatic"
```

### Milestone 9: API server
- Implement FastAPI routes.
- Add run status.
- Add approvals.
- Add asset upload.
- Add webhook endpoint.

Acceptance:
```bash
vdflow serve
pytest tests/test_api.py
```

### Milestone 10: Documentation
- README end-to-end.
- Developer guide.
- Provider setup.
- Troubleshooting.
- Runbook for production.

---

## 17. AGENTS.md Content To Create

Create `AGENTS.md` with:

```markdown
# AGENTS.md

## Project goal
Implement a Python end-to-end vertical drama video production pipeline.

## Rules
- Keep all skill JSON schemas valid.
- Never silently skip schema validation.
- Default to dry-run when API credentials are missing.
- Preserve user-friendly input; infer missing production details through the skill chain.
- Respect OpenAI video restrictions and provider capability gates.
- Do not attach human-face input references to OpenAI Videos if the configured capability says unsupported.
- Every 60-second episode must produce exactly 9 storyboard shots and duration sum exactly 60 seconds unless explicitly configured otherwise.
- Write tests for every provider routing rule.
- Do not commit real API keys, generated private faces, or user media.

## Commands
- `pip install -e ".[dev]"`
- `pytest`
- `vdflow validate-skills --skills-dir skills`
- `vdflow run-dry --input tests/fixtures/minimal_story_input.th.json --out outputs/demo`
```

---

## 18. Direct Codex Task Prompt

Paste this to Codex:

```text
Implement this repository according to CODEX_IMPLEMENTATION_SPEC.md.

Start with milestones 1-3:
1. Create pyproject.toml, src package, CLI, config loader, AGENTS.md, .env.example.
2. Implement skill loader and JSON schema validator for all skills under skills/.
3. Implement dry-run pipeline that loads the existing skill packages, validates all schemas/examples, and creates placeholder stage artifacts for a 60-second episode.

After that continue milestones 4-10. Keep every stage testable. Add tests before or alongside implementation. Do not call external APIs in default test mode. All provider calls must support dry_run=True. Ensure `pytest` and `vdflow validate-skills --skills-dir skills` pass.
```

---

## 19. Done Definition

Implementation is done when:

```bash
pip install -e ".[dev]"
pytest
vdflow validate-skills --skills-dir skills
vdflow run-dry --input tests/fixtures/minimal_story_input.th.json --out outputs/demo
vdflow qc --run outputs/demo
```

and the output directory contains:

```text
01_drama_script.json
02_character_visual_bible.json
03_character_assets_manifest.json
04_storyboard_shotgrid.json
05_start_frame_render_plan.json
06_start_frame_manifest.json
07_video_motion_prompt_pack.json
08_video_clip_manifest.json
09_assembly_manifest.json
10_qc_report.json
readable_summary.md
```

with:
- exactly 9 storyboard shots,
- exactly 9 start-frame requests,
- exactly 9 video clip requests,
- video durations sum to 60 seconds,
- OpenAI video requests follow current provider capability gates,
- no test requires live API calls by default.

---

## 20. Notes For Future Customization

After Codex implements the base system, likely customizations:
1. Replace mock external image-to-video adapter with a real provider.
2. Add a web UI for approvals and repair.
3. Add visual diff / image QC using vision model.
4. Add brand/product compliance review.
5. Add multi-episode batch control.
6. Add batch video rendering.
7. Add storage backend: S3/GCS/R2.
8. Add queue backend: Celery/RQ/Temporal.
9. Add run history database: SQLite first, Postgres later.
10. Add team review workflow.

End of spec.
