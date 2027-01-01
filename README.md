# Matshwaratsela-Render

A deliberately isolated, render-only technical repository for the Mmutla le Tau Blender blockout.

The private **Matshwaratsela** repository remains the source of truth for story research, oral-history records, screenplay drafts, family/community contributions, recordings, and production documentation. This repository contains only the procedural scene builder, static source checks, and render workflow. It does not contain the story archive or verbatim dialogue.

## What is included

- `blender/build_blockout.py` — procedural proxy-scene builder.
- `blender/tests/test_blockout_source.py` — Python syntax and source-structure checks; these do not claim Blender has rendered.
- `.github/workflows/render.yml` — manually dispatched build and optional preview-render workflow.

## Run the workflow

1. Open **Actions → Blender render pipeline → Run workflow**.
2. Leave **Render preview** unchecked to build and upload the native `.blend` scene only.
3. Check **Render preview** to additionally render a six-second H.264 preview on a GitHub-hosted Linux CPU runner.
4. Download the resulting artifact from the workflow run. Artifacts are retained for 14 days.

The workflow pins Blender **4.5.17** and verifies the downloaded archive against Blender's published SHA-256 manifest. Rendering uses Mesa software rendering; no GPU is required.

## Cost and privacy

- No cloud VM, GPU instance, render-farm subscription, storage bucket, or paid third-party service is provisioned.
- Public repositories can use standard GitHub-hosted runners without consuming paid Actions minutes under GitHub's published policy. Other GitHub quotas and artifact limits still apply.
- Do not enable paid overages or paid compute for this project. Review account billing settings and current GitHub limits before relying on any quota.
- Keep the full story archive and contributor material in the private source repository. Do not add recordings, oral-history transcripts, screenplay drafts, source research, secrets, or personal data here.

## Technical status

The source tests validate Python syntax and expected source declarations only. A successful GitHub Actions build is required to establish that Blender can create the native scene; a successful optional render is required before claiming a preview exists. No final character design, cultural approval, or production-ready animation is implied.

## License

No license is included yet. Public visibility alone does not grant permission to reuse or redistribute this code. Add a license only after the project owner chooses one.
