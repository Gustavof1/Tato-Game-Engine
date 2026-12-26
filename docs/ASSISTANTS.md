# Give an assistant Tato

The fastest start is the [prompt in the README](../README.md#start-with-your-idea).
The assistant writes a proposal from the conversation. Tato renders it,
records feedback and gives the assistant a consistent way to build and test.
The engine and design page do not call a model or upload your idea.

**Already have a review?** Give the next assistant the existing game folder
if possible. With only a saved Tato HTML file it can still
[resume the current design](DESIGN.md#switch-assistants) in a fresh workspace.

## Choose the entry point

| Available tools | How to start |
| --- | --- |
| Git and a terminal | Send the [public repository link](https://github.com/Gustavof1/Tato-Game-Engine) and your idea. Ask the agent to read [AGENTS.md](../AGENTS.md), create a separate game and share its HTML proposal first. |
| Local files and a terminal | Extract the full [template ZIP](https://github.com/Gustavof1/Tato-Game-Engine/archive/refs/heads/main.zip), including the hidden `.agents` folder. Run the same [start command](WORKFLOW.md#start-locally) as a clone. |
| A host with skills, without an engine checkout yet | Give it the complete [Tato skill](../.agents/skills/tato-game-engine/SKILL.md). Design in a fresh folder. Bring the resulting `design/` into an authorized engine copy when ready. |
| Chat only | Share the pitch and the skill instructions as text. Ask for a self-contained HTML artifact with topic choices, notes and an export for chat. A chat without execution access can discuss the design. Move to a coding environment to compile and verify it. |

The [prompt builder](https://gustavof1.github.io/Tato-Game-Engine/#start)
can include a camera, look and target platforms. Choose Windows, Linux
or web, including phone browsers. Public source is readable without a
GitHub login. A session's tools determine whether it can fetch files,
edit them and run tests. Keep access tokens out of chat.

## Repository instructions

[AGENTS.md](../AGENTS.md) is the common entry point. The repo also has
thin pointers for [Claude Code](https://code.claude.com/docs/en/memory),
[Gemini CLI](https://geminicli.com/docs/cli/gemini-md/) and
[GitHub Copilot](https://docs.github.com/en/copilot/how-tos/configure-custom-instructions/add-repository-instructions).
If a host doesn't read project files automatically, name AGENTS.md in
your message. The game owns its own brief, decisions, assets and Git history.

## Portable skill

[Codex](https://developers.openai.com/codex/skills/) and
[Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills)
support project skills under `.agents/skills/`. This repo includes one
[Agent Skills](https://agentskills.io/specification) directory. A host that
recognizes the folder can use it directly. For another compatible host,
copy the entire `.agents/skills/tato-game-engine/` directory into its skills
location. Keep `SKILL.md`, `scripts/`, `references/`, `assets/` and `agents/` together.
The five creative guides work as plain Markdown with other assistants too.
Use [the toolkit](TOOLKIT.md) to find one by task and [media tools](MEDIA.md)
to prepare files in a game checkout.

Try this invocation in Codex after the skill is available.

```text
Use $tato-game-engine. I want a puzzle game about guiding boats in fog.
Show me how sound and visibility would work together in the first minute.
```

With just the skill, run its Python entry point from a fresh game folder.
Substitute the actual path to the skill. The current directory receives
the output. All [design commands](DESIGN.md) use the same arguments.

```sh
python "/path/to/tato-game-engine/scripts/tato_design.py" demo
```

## Optional Codex plugin

Use this for access outside a game checkout. The repository also serves
as a [Codex plugin marketplace](https://developers.openai.com/plugins/build/plugins).
Choose one of the following sources.

```sh
codex plugin marketplace add https://github.com/Gustavof1/Tato-Game-Engine.git --ref main
```

For a local source, run this instead from the root of a trusted checkout.
Keep the source directory available.

```sh
codex plugin marketplace add .
```

Then install and check the plugin.

```sh
codex plugin add tato-game-engine@tato
codex plugin list --marketplace tato
```

The plugin carries the same skill, its offline page and its Python tools.
It does not install a compiler, grant Git access or configure a model provider.
For an offline handoff, `python tools/pack_agent.py` creates a skill ZIP and
a plugin ZIP in `dist/agents/`. Use the skill archive with hosts that accept
a skill directory. The plugin archive contains `plugin.json` and `skills/`.
Neither archive includes games, their decisions or the engine source.

This integration runs locally. A hosted ChatGPT app with a live conversation
inside the page would need a separate [Apps SDK service](https://developers.openai.com/apps-sdk/quickstart/)
and its own data-sharing decisions. The current page works without hosting.
Return the review through chat when you choose to share it.
