#!/usr/bin/env python3
"""Writer 20, task 9: unify the spoken-topic speakerless twin-drift groups.

Reads tmp/twin-drift-speakerless.tsv (twin_drift.py's output), and for each
spoken group named in TARGETS sets the `text` of every id in the group to the
chosen Spanish. A target is keyed by (Spanish topic id, start of the English
line). Every id's current text must be one of the group's variants, so a
stale run changes nothing. With --write it edits src/; without, it prints.

TARGETS maps to either a string (every copy takes it) or a function of the
current text (the %Faction group, whose article follows the faction filter).
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

SRC = [Path("src/Espanol - Morrowind"), Path("src/Espanol - Tribunal"),
       Path("src/Espanol - Bloodmoon")]

Target = str | Callable[[str], str]

TARGETS: dict[tuple[str, str], Target] = {
    ("Almalexia", "You are a foreigner"):
        "Eres de fuera, y hay que ser indulgente contigo. Pero hasta alguien de fuera "
        "debe saber que esas bromas no son de buen gusto.",
    ("Greeting 1", "None of the Skaal"):
        "Ningún skaal hablará contigo mientras vivas bajo la sombra de la bestia. Habla "
        "con Ojo-de-Viento si crees que te has curado; hasta entonces, no te queremos aquí.",
    ("Greeting 1", "What do you w"):
        "¿Qué quie...? Oye, ¿eso que te huelo es alcohol?",
    ("Greeting 9", "What's your question?"):
        "¿Qué quieres preguntar?",
    ("Greeting 9", "You're in an eggmine"):
        "Estás en una mina de huevos, forastero, así que ten cuidado. El explorador kwama "
        "y el guerrero kwama no atacan a los mineros, porque están acostumbrados a nuestro "
        "olor. Pero a los intrusos sí los atacan. Y tú hueles a intruso.",
    ("Morag Tong", "Guided by ancient traditions"):
        "La Morag Tong se rige por tradiciones ancestrales y estrictos códigos de conducta, "
        "y solo recluta a candidatos de probada destreza y honor.",
    ("Service Refusal", "I don't believe you are of sufficiently high rank"):
        "No creo que tengas un rango lo bastante alto, %PCName, para disfrutar de mis "
        "servicios sin par. Pero haz méritos, y quizá algún día tú también disfrutes de "
        "esta fortuna excepcional.",
    ("Service Refusal", "I'm not going to buy that Skooma"):
        "No voy a comprarte ese skooma. Deshazte de eso y entonces podremos comerciar.",
    ("Service Refusal", "Pity. You're not a member of the %faction"):
        lambda old: old.replace("¡Qué lástima! ", "Qué lástima. ", 1),
    ("Stalhrim", "Is that the stuff we found in the mine?"):
        "¿Eso es lo que encontramos en la mina? Raro, ¿eh? Se ve igual que el hielo, pero "
        "no pudimos hacerle ni una mella.",
    ("dientes del viento", "You bear Malipu-Ataman's Belt."):
        "Llevas el cinturón de Malipu-Ataman. Te diré lo que sé. Hmm. No conozco ningún "
        "lugar con ese nombre. Pero sí hay un lugar llamado \"Dientes de Airan\" en el Valle "
        "del Viento. Estas dos rocas en punta marcan la entrada al Valle del Viento y llevan "
        "el nombre del vidente Airan, bendecido por Azura.",
    ("gentilhombre Jim Stacey", "He's gone, %PCRank."):
        "Ya no está, %PCRank.",
    ("mi oficio", "I am a priest of the Tribunal Temple"):
        "Soy sacerdote del Templo del Tribunal, intercesor entre Almsivi y sus adoradores, "
        "guardián del templo y los santuarios, y consejero y educador de los fieles y los "
        "seglares. Puedo hablarte del Templo, los daedra, los santos y los antepasados. "
        "Puedo explicarte las peregrinaciones y por qué odiamos la necromancia. También "
        "puedo contarte algo de otros cultos.",
    ("mi oficio", "I'm an alchemist."):
        "Soy alquimista. La alquimia es el proceso de refinar y conservar las propiedades "
        "mágicas ocultas en los ingredientes naturales y sobrenaturales. Vendo pociones. "
        "También vendo las distintas clases de aparejo que un alquimista necesita para "
        "preparar pociones, y compro y vendo ingredientes.",
    ("necromancia", "In the Empire, mages may legally purchase"):
        "En el Imperio, los magos pueden comprar legalmente cadáveres y almas para la "
        "investigación filosófica y disponer de ellos como quieran en privado.",
    ("ojo de la aguja", "Perhaps you mean the Needle?"):
        "¿Quizás te refieres a la Aguja? Es una alta columna de roca en el Valle del Viento. "
        "He dormido debajo de ella una o dos veces. El Valle del Viento es un valle en las "
        "laderas del noreste de la Montaña Roja. La entrada del valle la marcan los Dientes "
        "de Airan, dos altas rocas en punta.",
    ("pequeño consejo", "You look like you might not faint"):
        "No parece que te vayas a desmayar con una armadura pesada encima. Podrías pasarte "
        "por la guarnición de la Legión en el Fuerte Moonmoth. Allá les gusta la gente "
        "grande, y a lo mejor andan buscando reclutas. Buenas prestaciones, posibilidades de "
        "ascenso, un terreno al retirarte y hasta puede que acabes de caballero.",
    ("pequeño consejo", "You should speak with the monk An-Deesei"):
        "Deberías hablar con el monje An-Deesei en la Misión argoniana. Si te interesa la "
        "vida de monje, claro está.",
    ("santos menores", "The lesser saints of the Temple are:"):
        "Los santos menores del Templo son: San Felms el Osado, de carniceros y pescaderos; "
        "San Llothis el Pío, de sastres y tintoreros; Santa Meris la Pacificadora, de "
        "granjeros y obreros; San Roris el Mártir, de proveedores y caravaneros; San Aralor "
        "el Penitente, de curtidores y mineros; San Delyn el Sabio, de alfareros y vidrieros; "
        "San Olms el Justo, de marinos, cereros y escribanos; Santa Rilms la Descalza, de "
        "peregrinos y mendigos; y Santa Seryn la Misericordiosa, de cerveceros, panaderos y "
        "destiladores.",
    ("tradiciones de Morrowind", "We are nomads"):
        "Somos nómadas: vivimos en campamentos de pequeñas cabañas portátiles. Viajamos de "
        "un lugar a otro, montamos nuestros campamentos y luego seguimos camino en busca de "
        "pastos nuevos para nuestros rebaños y nuevos terrenos de caza.",
    ("unirte a la Morag Tong", "I believe the current Grandmaster"):
        "Creo que el actual gran maestro es Eno Hlaalu. He oído rumores de que la Morag Tong "
        "tiene una base en algún lugar bajo el Coliseo, aquí en Vivec.",
    ("unirte al Culto Imperial", "You are now a %NextPCRank in the Imperial Cult."):
        "Ahora eres %NextPCRank del Culto Imperial. Te damos la bienvenida a nuestra "
        "comunidad, %PCName; que su bendición te llene de gozo. ¿Quieres que te hable de "
        "nuestros servicios? O, si puedes dedicarnos más tiempo y esfuerzo, ¿te gustaría ser "
        "sirviente seglar?",
    ("últimos rumores", "I hear there's a secret organization called the Twin Lamps."):
        "He oído que hay una organización secreta llamada las Lámparas Gemelas. Ayuda a "
        "escapar a todo esclavo fugitivo. Y ayudar a un esclavo a huir va contra la ley. Pero "
        "yo creo que la esclavitud está mal, y entiendo por qué estos abolicionistas estarían "
        "dispuestos a infringir la ley.",
    ("últimos rumores", "It's the law of Morrowind."):
        "Es la ley de Morrowind. La esclavitud es legal. Al Imperio no le gusta, pero el "
        "emperador firmó el Armisticio, y eso les permitió a los dunmer conservar sus antiguas "
        "leyes y costumbres. Ahora bien, hay abolicionistas que dicen: \"Al diablo la ley... "
        "la esclavitud está mal\". No digo que no tengan razón, en teoría. Pero es la ley.",
    ("últimos rumores", "You've got to hand it to the little daemon-charmers."):
        "Hay que reconocérselo a esos domadores de demonios: nos tomaron por sorpresa. Los "
        "Telvanni tienen grupitos agazapados por toda la isla y poco hemos hecho para "
        "detenerlos. Va a ser difícil sacarlos de raíz. Va a costar dinero y vidas. Pero más "
        "vale que hagamos la inversión ahora, antes de que sea demasiado tarde.",
}


def groups() -> list[tuple[str, str, list[str], list[str]]]:
    """(topic, English, variants, ids) of the spoken speakerless groups."""
    out: list[tuple[str, str, list[str], list[str]]] = []
    for line in open("tmp/twin-drift-speakerless.tsv", encoding="utf-8"):
        parts = line.rstrip("\n").split("\t")
        if parts[0] == "spoken":
            out.append((parts[1], parts[2], parts[3].split(" || "), parts[4].split()))
    return out


def target_for(topic: str, en: str) -> Target | None:
    hits = [t for (tp, start), t in TARGETS.items() if tp == topic and en.startswith(start)]
    if len(hits) > 1:
        raise SystemExit(f"two targets for {topic} | {en[:40]}")
    return hits[0] if hits else None


def main() -> int:
    write = "--write" in sys.argv
    wanted: dict[str, tuple[str, list[str], Target]] = {}
    unmatched: list[str] = []
    for topic, en, variants, ids in groups():
        target = target_for(topic, en)
        if target is None:
            unmatched.append(f"{topic} | {en[:60]}")
            continue
        for i in ids:
            wanted[i] = (topic, variants, target)
    changed = 0
    for d in SRC:
        for path in sorted(d.rglob("*.json")):
            if not path.parent.name.endswith("_Dialogue"):
                continue
            recs: list[dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))
            topic = ""
            dirty = False
            for rec in recs:
                if rec.get("type") == "Dialogue":
                    topic = str(rec.get("id"))
                    continue
                rid = str(rec.get("id"))
                if rec.get("type") != "DialogueInfo" or rid not in wanted:
                    continue
                want_topic, variants, target = wanted[rid]
                if topic != want_topic:
                    continue
                old = str(rec.get("text") or "")
                if old.strip() not in variants:
                    raise SystemExit(f"{path}: {rid} text is not a variant of its group")
                lead, tail = old[:len(old) - len(old.lstrip())], old[len(old.rstrip()):]
                new = target(old) if callable(target) else lead + target + tail
                if new != old:
                    print(f"{rid} [{topic}]\n  - {old}\n  + {new}")
                    rec["text"] = new
                    changed += 1
                    dirty = True
            if dirty and write:
                path.write_text(json.dumps(recs, ensure_ascii=False, indent=2) + "\n",
                                encoding="utf-8")
    for u in unmatched:
        print(f"no target: {u}")
    print(f"{changed} records {'written' if write else 'to change'}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
