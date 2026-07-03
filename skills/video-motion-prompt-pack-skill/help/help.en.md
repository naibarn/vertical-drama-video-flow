# Video Motion Prompt Pack Builder for Veo 3.1

This skill builds per-clip video prompts from 9 start frames and outputs a 60-second assembly plan.

## Recommended flow
Use the 9 storyboard frames as first/last-frame pairs:

```text
frame 1 → frame 2 = clip 1
frame 2 → frame 3 = clip 2
...
frame 8 → frame 9 = clip 8
```

The final assembly is trimmed to 60 seconds.

This version removes Sora/OpenAI video as the primary provider and defaults to Veo 3.1.
