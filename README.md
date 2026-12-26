# Tato Game Engine

[![Make games with AI on Windows, Linux and the web](https://gustavof1.github.io/Tato-Game-Engine/assets/img/social.png)](https://gustavof1.github.io/Tato-Game-Engine/)

**Make a game with your AI assistant.** Describe one moment you want to
play. Choose whether the first version has graphics or simple blocks.
Tato builds the same 2D or 3D game for **Windows,
Linux and the web**, including compatible **mobile browsers**.

[Explore game styles](https://gustavof1.github.io/Tato-Game-Engine/#styles) · [Create a prompt](https://gustavof1.github.io/Tato-Game-Engine/#start) · [First-game guide](https://gustavof1.github.io/Tato-Game-Engine/guide/) · [Português](https://gustavof1.github.io/Tato-Game-Engine/pt-br/)

### Play two games built with Tato

- **[Sunwake · 3D](https://gustavof1.github.io/Tato-Game-Engine/#sunwake)** — Steer through 18 gates over a tropical coast. Press Space or tap Roll on the blue flash. Fly through upside down to earn 300 extra points.
- **[Skyspool · 2D](https://gustavof1.github.io/Tato-Game-Engine/#skyspool)** — Jump and double jump across 13 islands. Collect every star on two jumps in a row to earn a wing that saves you from a fall.

Try **1**, **2** and **3** or tap the style buttons during a flight or jump.
Your run continues as the artwork changes. Choose **Make your own version**
for a prompt that gives your assistant the game files and your idea.

## Start with your idea

Paste the repo link and your idea into a coding assistant. One sentence
is enough to start.

```text
Use https://github.com/Gustavof1/Tato-Game-Engine and follow AGENTS.md.
I want to guide boats through fog by ringing bells on a moonlit coast.
Let's design it together, then try it on my computer and friends' phones.
```

A coding assistant with files and a terminal can create a separate game,
run its tests and send you two files to open in your browser. A chat-only
assistant can help with the design. If it can't reach GitHub, give it the
[downloaded ZIP](https://github.com/Gustavof1/Tato-Game-Engine/archive/refs/heads/main.zip).
[See how to connect your assistant](docs/ASSISTANTS.md).

## What happens next?

1. **Design together.** Open `Game-Design.html`. Ask your assistant to
   illustrate the same scene in different styles, send reference images,
   or describe your own look. Save your choices and send the review back,
   or reply in chat.
2. **Choose what to play first.** A block test uses plain shapes to try
   movement and collisions without finished art. Prefer graphics right
   away? Skip the block preview and ask for one scene with the art and
   animation you chose. [Try the same jump three ways](https://gustavof1.github.io/Tato-Game-Engine/#skyspool).
3. **Play and refine.** Open `Play.html` in a desktop browser. Tell the
   assistant what feels right and what to change. Share a desktop build or
   a web link when you’re ready. [How the offline preview works](docs/PREVIEW.md).

**Continuing later?** Give the assistant your game folder. Ask it to run
`python tools/tato.py status` to find the next step. A saved review can also
[restore the design](docs/DESIGN.md#switch-assistants) if you switch chats.

## Pick a starting point

Choose a [platformer, top-down, isometric, first-person, third-person or
chase camera](docs/KITS.md). Mix hand-drawn sprites, pixel art, textured
models, smooth surfaces, flat shading and cel shading. You can also start
with a blank scene.

The [prompt maker](https://gustavof1.github.io/Tato-Game-Engine/#start)
suggests tools as you describe your game. Keep the ones you like.
For a dungeon crawler, your assistant can [generate a maze](docs/LEVELS.md)
or import a Tiled map. For a platformer it can [line up character poses](docs/MEDIA.md)
or import [Aseprite animations](docs/ANIMATION.md).

Still choosing a look? Ask for the same scene in two styles. Use your own
art, an assistant's image tool or [local image models](.agents/skills/tato-game-engine/references/images.md).
The [creative toolkit](docs/TOOLKIT.md) also covers 3D, effects, sound and menus.

[Design reviews](docs/DESIGN.md) · [Art and audio](docs/ASSETS.md) · [Engine features](docs/ENGINE.md) · [Desktop setup](docs/BUILD.md) · [Web and mobile browsers](docs/WEB.md)

Tato’s original code uses the **[BSD Zero Clause license](LICENSE)**.
You can use, change and sell it without crediting Tato. Keep the
[third-party notices](THIRD_PARTY.md) for the libraries you distribute.
