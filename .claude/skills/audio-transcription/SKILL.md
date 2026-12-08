---
name: audio-transcription
description: Use when transcribing a local audio file on Sean's Mac (voice messages, .caf/.m4a/.mp3/.wav; English or French). Runs Cohere Transcribe 2 locally via MLX.
---

Transcribe a local audio file, offline.

```sh
mise run transcribe FILE en|fr
```

- Compare the text with the duration the script prints. A short transcript on long audio is a failure, not a quiet speaker.
- Flag names and companies as uncertain.
- Translation: transcript first. Show both, keep the flags.

Done when the transcript spans the full duration and uncertain names are flagged.
