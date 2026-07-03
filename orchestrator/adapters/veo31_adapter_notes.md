# Veo 3.1 Adapter Notes

This pipeline now treats Veo 3.1 as the primary video provider.

## Recommended render mode
Use first/last-frame bridge mode:
- frame 1 → frame 2 = clip 1
- frame 2 → frame 3 = clip 2
- ...
- frame 8 → frame 9 = clip 8

Render 8-second clips where supported, then assemble:
8 + 8 + 8 + 8 + 8 + 8 + 8 + 4 = 60 seconds.

## Adapter contract
The adapter should accept:
- prompt
- first_frame asset
- optional last_frame asset
- reference images
- duration_seconds
- aspect_ratio
- resolution
- generate_audio

The current implementation may keep this as a dry-run/provider-agnostic request until a concrete Veo 3.1 endpoint is wired.
