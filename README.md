# Sefirah Skills

Four verification skills for precise, composable AI work. Structure prompts, verify outputs preserve inputs, audit acceptance criteria, iterate when they fail.

## Install

### Claude Code
```bash
claude plugin install sefirah-skills@github:Blxckmage/skills
```

### OpenCode
```bash
npx skills@latest add https://github.com/Blxckmage/skills -a opencode
```

### omp
Symlink (auto-updates):
```bash
npx skills@latest add https://github.com/Blxckmage/skills --link
```

Copy (standalone):
```bash
npx skills@latest add https://github.com/Blxckmage/skills --copy
```

### Any agent
```bash
npx skills@latest add Blxckmage/skills -a <agent>
# cursor, codex, devin, windsurf, amp, pi, copilot
```

## Skills

**[gdcro](./skills/gdcro/SKILL.md)** — Structure rough requests into finished GDCRO prompts (GOAL, DONE WHEN, CONTEXT, REFS, OUTPUT) with round-trip pairs.

**[pair-verify](./skills/pair-verify/SKILL.md)** — Round-trip check: recover input from output alone, diff facts for dropped/invented/drifted.

**[verify-and-close](./skills/verify-and-close/SKILL.md)** — Verify parent issues closed by existing code. Audit acceptance criteria against commits.

**[prompt-rebuild](./skills/prompt-rebuild/SKILL.md)** — Fix failed prompts by editing the prompt, not the output. Minimal edits, changelog, rollback.

## Flow

gdcro → pair-verify → prompt-rebuild → verify-and-close

Use standalone or compose. Same boundary rules everywhere.

## License

MIT
