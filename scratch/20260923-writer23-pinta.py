#!/usr/bin/env python3
"""Writer 23 task 3 (DECISIONS 268): rewrite "pinta" meaning appearance in dialogue.

Each edit is (file, old, new, expected count); the count is checked before
anything is written. "tipos de mala pinta" (84312379587652772) stays.
"""
from pathlib import Path

SRC = Path("/Users/dan/Code/tes3-es/src")
MW = SRC / "Espanol - Morrowind" / "31_Dialogue"
TR = SRC / "Espanol - Tribunal" / "22_Dialogue"

EDITS: list[tuple[Path, str, str, int]] = [
    # pequeño consejo, South Wall x7 ("if they like your looks")
    (MW / "2063_pequeño_consejo.json", "si les gusta tu pinta, soltarán la lengua",
     "si les gusta tu aspecto, soltarán la lengua", 7),
    # pequeño consejo 686310959678021230 ("you look and move like someone in the Trade")
    (MW / "2063_pequeño_consejo.json", "por la pinta y el modo de moverte, pareces del Oficio",
     "por tu aspecto y tu modo de moverte, pareces del Oficio", 1),
    # Hello
    (MW / "3549_Hello.json", "\"No tienes buena pinta. Bien hecho.\"",
     "\"No te ves muy bien. Bien hecho.\"", 1),
    (MW / "3549_Hello.json", "\"No tienes buena pinta. ¡Bien hecho!\"",
     "\"No te ves muy bien. ¡Bien hecho!\"", 1),
    (MW / "3549_Hello.json", "\"No tienes buena pinta. Deberías ver a un sanador.\"",
     "\"No te ves bien. Deberías ver a un sanador.\"", 1),
    (MW / "3549_Hello.json", "\"No tienes buena pinta para nada. Has agarrado algo terrible.\"",
     "\"No te ves nada bien. Has agarrado algo terrible.\"", 2),
    (MW / "3549_Hello.json",
     "\"Tus heridas no tienen demasiada mala pinta, pero deberías encontrar cura de todos modos.\"",
     "\"Tus heridas no se ven tan mal, pero deberías curarte de todos modos.\"", 1),
    (MW / "3549_Hello.json", "\"Eso tiene mala pinta, forastero.",
     "\"Eso se ve mal, forastero.", 1),
    # Greeting 9, Hla Oad ("You look like an adventurer")
    (MW / "2867_Greeting_9.json", "Tienes pinta de aventurero.", "Tienes cara de aventurero.", 1),
    # Gremio de Ladrones ("You're a likely looking case for jink or slink")
    (MW / "1515_Gremio_de_Ladrones.json", "Tienes pinta de servir para la plata o para las sombras.",
     "Tienes cara de servir para la plata o para las sombras.", 1),
    # Tribunal pequeño consejo ("You look like you can take care of yourself")
    (TR / "0757_pequeño_consejo.json", "Tienes pinta de saber cuidarte solo.",
     "Se ve que sabes defenderte.", 1),
    (TR / "0757_pequeño_consejo.json", "Pero tienes pinta de saber cuidarte solo.",
     "Pero se ve que sabes defenderte.", 1),
    # Tribunal últimos rumores
    (TR / "0761_últimos_rumores.json", "No me gusta la pinta que tiene ese tal Dovor Oren.",
     "No me gusta el aspecto de ese tal Dovor Oren.", 1),
    (TR / "0761_últimos_rumores.json", "¿ves a esa gente de allá abajo, con pinta de pobres desamparados sin hogar?",
     "¿ves a esa gente de allá abajo que parece pobre, desamparada y sin hogar?", 1),
    (TR / "0761_últimos_rumores.json", "pero tiene pinta de veterano y cara de hombre honrado",
     "pero tiene aspecto de veterano y cara de hombre honrado", 1),
]


def main() -> None:
    texts: dict[Path, str] = {}
    for path, old, new, count in EDITS:
        text = texts.get(path) or path.read_text(encoding="utf-8")
        found = text.count(old)
        if found != count:
            raise SystemExit(f"{path.name}: {old!r} found {found}, expected {count}")
        texts[path] = text.replace(old, new)
    for path, text in texts.items():
        path.write_text(text, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
