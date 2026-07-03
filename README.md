# Vertical Drama End-to-End Video Flow — Veo 3.1 First

This package extends the vertical drama skill system into a complete prompt-to-video workflow using Veo 3.1 as the primary video provider.

## Included components

### Skills
1. `character-visual-bible-skill`
2. `storyboard-shotgrid-skill`
3. `shot-start-frame-render-skill`
4. `video-motion-prompt-pack-skill`

### Orchestrator
`orchestrator/agents_workflow.py` demonstrates how to chain skills, validate JSON schemas, prepare image render requests, and prepare Veo 3.1 provider requests.

## Recommended flow
1. Generate episode script JSON from the drama-writing skill.
2. Generate character visual bible.
3. Generate character reference images.
4. Generate 9-shot storyboard.
5. Generate 9 start-frame image requests.
6. Render and approve 9 start frames.
7. Use Veo 3.1 first/last-frame bridge:
   - frame 1 → frame 2
   - frame 2 → frame 3
   - ...
   - frame 8 → frame 9
8. Assemble to 60-second vertical MP4.

## Updated provider stance
Sora/OpenAI video is no longer the active provider path in this package. OpenAI can still be used for orchestration, script planning, and image generation if desired.
