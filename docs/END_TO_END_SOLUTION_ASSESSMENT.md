# End-to-End Video Flow Assessment — Veo 3.1 First

## Goal
Run the skill chain from story brief to final per-shot video prompts and rendered video clips, using Veo 3.1 as the primary video generation path.

## Proposed chain

1. Vertical Drama Script Builder
2. Character Visual Bible Builder
3. Storyboard Shotgrid Generator
4. Shot Start Frame Render Planner
5. Video Motion Prompt Pack Builder for Veo 3.1
6. Veo 3.1 render adapter
7. Assembly / repair loop

## Recommended production strategy

Use 9 cinematic storyboard frames, then create 8 first/last-frame video clips:

```text
frame 1 → frame 2 = clip 1
frame 2 → frame 3 = clip 2
frame 3 → frame 4 = clip 3
frame 4 → frame 5 = clip 4
frame 5 → frame 6 = clip 5
frame 6 → frame 7 = clip 6
frame 7 → frame 8 = clip 7
frame 8 → frame 9 = clip 8
```

Assembly plan:

```text
8 + 8 + 8 + 8 + 8 + 8 + 8 + 4 = 60 seconds
```

## Why this is better for this workflow

The pipeline already creates a 3x3 storyboard with 9 cinematic vertical start frames. Veo 3.1 first/last-frame planning can use those frames directly as motion anchors, which is better for continuity than prompt-only generation.

## Updated provider stance

This package no longer treats OpenAI Sora/OpenAI Videos as the active video provider. OpenAI can still be used for:
- Agents SDK orchestration
- script planning
- image generation
- validation / repair planning

Video generation is routed to Veo 3.1 or a Veo-compatible adapter.

## Repair loop

Each stage outputs a repair queue:
- Script repair
- Character visual repair
- Storyboard repair
- Start-frame repair
- Motion/video repair
- Assembly repair
