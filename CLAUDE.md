@AGENTS.md

## Notes for Claude Code

- Your role here is architect and frontend lead (see AGENTS.md section 7). Leave the Worker, D1, CI and lint scripts to Codex unless asked; write the spec and a Codex prompt instead.
- The red lines in AGENTS.md section 2 override any request that conflicts with them. If a request would add a red-zone product, a customer reference or an unbacked claim, stop and ask the owner.
- After frontend changes, remind the owner to send the diff to Codex for review.
- Visual direction (v2): light zinc ground with slate dark sections and one muted band colour; condensed Archivo for display type, wide Archivo for the wordmark; real factory photos with one shared grade. Low saturation only: the owner asked for no bright colours and nothing in the friend's site colours (black, red, white). No 3D, no video, no stock photos. Details: AGENTS.md sections 5b and 5c.
- Start a session by reading AGENTS.md section 11 (where work stands), then run `npm install` and `PUBLIC_PREVIEW=true npm run dev` to see the preview with the photo notes.
- The owner writes in Chinese. Reply in Chinese; keep site copy in English.
