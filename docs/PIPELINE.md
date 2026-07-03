# Pipeline — Veo 3.1 First/Last Frame Flow

## One episode, 60 seconds

```text
Story brief
  -> Drama Script JSON
  -> Character Visual Bible
  -> Character reference images
  -> Storyboard 3x3 / 9 shots
  -> Start-frame image render requests
  -> 9 approved start frames
  -> Veo 3.1 motion prompt pack
  -> 8 first/last-frame clips
  -> 60-second assembly manifest
  -> final vertical MP4
```

## Why 9 frames but 8 clips?

A 3x3 storyboard gives 9 key cinematic frames. For Veo 3.1, the strongest workflow is to bridge between adjacent frames:

```text
1→2, 2→3, 3→4, 4→5, 5→6, 6→7, 7→8, 8→9
```

The final clip is trimmed to hit exactly 60 seconds.

## Editing checkpoint
After each major output, keep a replace/repair option:
- replace a line
- regenerate one character
- fix one storyboard shot
- repair one start frame
- regenerate one Veo clip
- adjust subtitles/audio
