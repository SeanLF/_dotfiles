---
name: audio-transcription
description: Use when transcribing a local audio file on Sean's Mac (voice messages, .caf/.m4a/.mp3/.wav; English or French). Runs Cohere Transcribe 2 locally via MLX.
---

Transcribe a local audio file, offline.

```sh
mise run transcribe FILE en|fr
```

- The language is required: auto-detect is weak on clips under 3 s.
- Never use Parakeet for non-English. No language flag. It drifts into English.
- Compare the text with the duration the script prints. A short transcript on long audio is a failure, not a quiet speaker.
- Flag names and companies as uncertain.
- Translation: transcript first. Show both, keep the flags.
- First run downloads ~2.6 GB of weights.

Done when the transcript spans the full duration and uncertain names are flagged.
