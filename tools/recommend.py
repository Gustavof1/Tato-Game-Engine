"""Optional suggestions from the player's own words. Never run an installer or select a starter."""

import re
import unicodedata

from tools.build import ToolError
from tools.project_json import load_json


def rule(name, terms, en, pt, guide, example="", kit=""):
    return dict(name=name, terms=terms.split("|"), en=en, pt=pt, guide=guide, example=example, kit=kit)


# Use short, whole phrases in English and Brazilian Portuguese. The public
# prompt maker gets a checked copy of this data, without local paths or code.
RULES = [
    rule("Tato · First person", "fps|first person|primeira pessoa",
         "Test aiming and the eye-level camera.", "Teste a mira e a câmera em primeira pessoa.", "3d", kit="first-person"),
    rule("Tato · Third person", "third person|terceira pessoa|over the shoulder",
         "Try the orbit camera around the hero.", "Teste a câmera em órbita ao redor do personagem.", "3d", kit="third-person"),
    rule("Tato · Isometric", "isometric|isometrico|isometrica",
         "Check how movement follows the screen axes.", "Confira o movimento pelos eixos da tela.", "3d", kit="isometric"),
    rule("Tato · Top-down", "top down|overhead|vista de cima|visao superior|vista superior|visto de cima",
         "Test movement from above.", "Teste o movimento visto de cima.", "levels", kit="top-down"),
    rule("Tato · Platformer", "platformer|platform game|side scroller|side scrolling|plataforma|plataformas|double jump|pulo duplo|skyspool|hop from island|saltar entre ilhas",
         "Tune a jump and landing in side view.", "Ajuste um salto e a aterrissagem em vista lateral.", "2d", kit="platformer"),
    rule("Tato · Chase", "racing|racer|driving|flight|corrida|pilotagem|voo|sunwake",
         "Try steering with a following camera.", "Teste a direção com a câmera de perseguição.", "3d", kit="chase"),
    rule("Tato · Maze", "maze|mazes|labirinto|labirintos|dungeon|dungeons|roguelike|roguelite|masmorra|masmorras",
         "Generate a playable maze with a verified exit.", "Crie um labirinto jogável com saída verificada.",
         "levels", "level maze assets/levels/cave.json --seed 7"),
    rule("Tato · Dialogue", "dialogue|dialog|dialogo|dialogos|conversa|choices|branching|escolhas|visual novel|narrative|narrativa|rpg|mystery|misterio",
         "Prototype a branching conversation and track a choice.", "Teste uma conversa com caminhos diferentes e registre a escolha.",
         "ui", "assets/scripts/tato/dialogue.lua"),
    rule("Tato · Path", "pathfinding|tower defense|stealth|furtividade|patrol|patrols|patrulha|guards|guardas|enemies|inimigos|chase me",
         "Route a patrol around blocked cells.", "Trace uma patrulha que desvia de obstáculos.",
         "levels", "assets/scripts/tato/path.lua"),
    rule("Tato · Behavior", "npc|npcs|guards|guardas|bots|monsters|monstros|companions|companheiros|zombies|zumbis|boss|chefe|neighbors|vizinhos",
         "Give each character its own decision loop.", "Dê um ciclo de decisões a cada personagem.",
         "levels", "assets/scripts/tato/behavior.lua"),
    rule("Tato · Actions", "coop|co op|keyboard|teclado|gamepad|joystick|controller|controle|remap|remapear|one button|unico botao",
         "Map the same action to different controls.", "Associe a mesma ação a controles diferentes.",
         "ui", "assets/scripts/tato/actions.lua"),
    rule("Tato · Timeline", "cutscene|cinematic|cinematics|cinematica|cinematico|cinema|cutscenes|boss|chefe|choreography",
         "Time camera moves, attacks and interruptions.", "Sincronize câmera, ataques e interrupções.",
         "effects", "assets/scripts/tato/timeline.lua"),
    rule("Tiled", "tiled|tilemap|tilemaps|tiles|mapa de blocos|dungeon|masmorra|top down|vista de cima",
         "Import an overhead map with collision and spawn points.", "Importe um mapa visto de cima com colisões e ponto inicial.",
         "levels", "level tiled art/room.tmj assets/levels/room.json"),
    rule("Krita + Tato", "sprite|sprites|2d|hand drawn|quadro a quadro|desenho a mao|desenhado a mao|frame by frame|skyspool",
         "Pack transparent frames into a foot-aligned sprite sheet.", "Alinhe os pés e reúna os quadros em uma folha de sprites.",
         "2d", "media sprites art/run assets/images/run.png --padding 2 --anchor bottom"),
    rule("Pixelorama", "pixel art|pixelart|pixels|pixelado|pixelada|8 bit|16 bit|retro",
         "Keep pixel edges sharp with nearest-neighbor scaling.", "Amplie a arte sem borrar os pixels.",
         "2d", "media image art/player.png assets/images/player.png --width 128 --pixel"),
    rule("Blender", "3d|low poly|lowpoly|glb|skeletal|esqueleto|rigging|3d model|sunwake",
         "Pack models and named animation clips into GLB.", "Exporte modelos e animações nomeadas em GLB.",
         "3d", "media model art/hero.blend assets/models/hero.glb"),
    rule("Material Maker", "texture|textured|textures|textura|texturas|materiais|material|surface|pbr",
         "Create seamless surface maps for a model.", "Crie texturas sem emendas para um modelo.", "3d"),
    rule("Tato + glslang", "shader|shaders|effects|effects heavy|vfx|particles|particle|efeitos|particulas|explosions|explosoes|sparks|faiscas|fire|fogo|neon|magic|magia",
         "Time an effect to an impact and validate the shader.", "Sincronize um efeito com o impacto e valide o shader.", "effects"),
    rule("Audacity + FFmpeg", "audio|music|musica|rhythm|ritmo|ritmico|sonoro|som|sons|sfx|sound|sounds|bells|sinos|soundtrack|trilha sonora",
         "Prepare a cue and test its timing in play.", "Prepare um som e confira o tempo durante o jogo.",
         "audio", "media audio art/bell.flac assets/audio/bell.wav --mono"),
    rule("Tato · UI", "hud|ui|mobile|touch|celular|toque|cards|card game|cartas|inventory|inventario|menu|menus|deckbuilder",
         "Check touch targets and readable labels.", "Confira o tamanho dos botões e a leitura dos textos.",
         "ui", "assets/scripts/tato/ui.lua"),
    rule("Tato · Concepts", "local ai|ai art|ia local|open weights|open source ai|concept art|arte conceitual|diffusers|flux|z image|sdxl",
         "Compare styles using one scene and local model weights.", "Compare estilos com a mesma cena e um modelo local.",
         "images", "concepts --help"),
]


def match(text, language="en"):
    """Return evidence from a bounded pitch. Keep suggestions easy to override."""
    if not isinstance(text, str) or not text.strip():
        raise ToolError("Give a game description or fill the idea in design/plan.json.")
    plain = unicodedata.normalize("NFKD", text.lower())
    plain = "".join(c for c in plain if not unicodedata.combining(c))
    words = " " + " ".join(re.findall("[a-z0-9]+", plain)) + " "
    ranked = []
    # Portuguese "no celular" means "on mobile", an affirmative request.
    negatives = ("sem", "nao", "without", "not") + (() if language == "pt-BR" else ("no",))
    for item in RULES:
        hits = []
        for phrase in item["terms"]:
            if f" {phrase} " in words and not any(f" {neg} {phrase} " in words for neg in negatives):
                hits.append(phrase)
        if hits:
            ranked.append((item, hits))
    ranked.sort(key=lambda result: -len(result[1]))
    camera = next((item["kit"] for item, _ in ranked if item["kit"]), None)
    return [(item, hits) for item, hits in ranked if not item["kit"] or item["kit"] == camera][:6]


def suggest(text, language="en"):
    options = []
    for item, hits in match(text, language):
        entry = {"tool": item["name"], "why": item["pt" if language == "pt-BR" else "en"],
                 "matched": hits, "guide": item["guide"]}
        example = item["example"]
        if item["kit"]:
            entry["starter"] = item["kit"]
        elif example.startswith("assets/"):
            entry["read"] = example
        elif example:
            entry["example"] = "python tools/tato.py " + example
        options.append(entry)
    return {"optional": options, "next": ("Confira as sugestões com o jogador antes de usar. " if language == "pt-BR"
            else "Review the matches with the player before use. ") + "python tools/tato.py toolkit"}


def for_plan(root):
    plan = load_json(root / "design/plan.json")
    if not isinstance(plan, dict):
        raise ToolError("Expected a design plan with an idea.")
    return suggest(plan.get("idea"), plan.get("language"))
