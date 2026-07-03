# Storyboard Shotgrid Generator

This skill converts a 60-second episode into 9 polished cinematic shots for a 3x3 vertical contact sheet.

## Designed workflow
1. Generate episode script JSON from the drama writing skill.
2. Generate character images from the Character Visual Bible skill.
3. Feed the episode JSON + character image attachments into this skill.
4. Use this skill's JSON handoff in a downstream storyboard/image generation skill.

## Primary design principle
Use character image attachments as the source of facial truth, instead of relying only on text descriptions.
