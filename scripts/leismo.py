#!/usr/bin/env python3
"""Replace leísmo (le/les as a direct object) with lo/la/los/las in prose.

ROADMAP pass 6, brief in scratch/20260904-leismo.md. Peninsular Spanish
tolerates "le" for a masculine singular person as a direct object ("voy a
matarle"); neutral Latin American Spanish, the target of DECISIONS 39, uses
the etymological lo/la/los/las for every direct object and keeps le/les for
the indirect object only.

Usage:
    leismo.py <src_dir>... [--apply] [--report <tsv>] [--check <tsv>]
                           [--aligned <tsv>] [--skip <ids.txt>] [--all]
                           [--verbs] [--unknown]

    --apply           write the files; without it nothing is written.
                      Only the "auto" rows are applied.
    --report <tsv>    where the full candidate report goes
                      (default tmp/leismo.tsv; "-" for stdout)
    --check <tsv>     where the "check" rows go (default tmp/leismo-check.tsv)
    --aligned <tsv>   the alignment table read for the English
                      (default tmp/aligned.tsv); the script only reads it
    --skip <file>     records never edited; repeatable
                      (default spell-nofix.txt and variety-keep.txt)
    --all             put every le/les occurrence in the report, dative and
                      unclassified ones included, for measuring
    --verbs           print the verb table and exit
    --unknown         print the verb forms the table did not recognize

The fields, the skip lists, the script-literal handling and the TSV shape are
scripts/demonyms.py's and scripts/ranks.py's, whose helpers this reuses.

Classification
--------------
Every `le`/`les`, proclitic or enclitic, is attached to a verb and the verb
decides:

  dative   the verb's le/les is a genuine indirect object and stays: dar,
           decir, contar, pedir, preguntar, gustar, importar, pasar, robar
           something from someone, "le duele", "le queda".
  trans    the verb takes a direct object when its object is a person, so
           le/les there is leísmo: matar, ver, encontrar, conocer, buscar,
           esperar, detener, derrotar, proteger, convencer.
  ambig    the verb takes either and the meaning decides: ayudar, seguir,
           obedecer, creer, escuchar, llevar, traer, dejar, hacer, recordar,
           llamar. Latin American Spanish uses the direct object for the
           first group, but only the English settles a particular line.

A verb form is recognized by generating the regular paradigm of each lemma
plus the irregular stems and forms in IRREGULAR. A clitic followed by an
auxiliary ("le voy a matar", "le he visto", "le puede ver") is attached to
the head verb of the chain, not to the auxiliary.

Gender and number
-----------------
  les  -> los, or las when the English or the sentence marks a female group.
  le   -> lo / la from the English pronoun of the aligned field (him/his/he
          vs her/hers/she), else from the female and male cue words of the
          Spanish field, else undecided.

Confidence
----------
  auto   the verb is `trans`, the English of the aligned field settles the
         gender, and no guard fires: the row is rewritten by --apply.
  check  everything else: an `ambig` verb, a verb the table does not know,
         a gender only the Spanish sentence suggests (the cue words are
         noisy enough that they advise but never decide), a direct object
         already following the verb ("le salvó la vida"), or the impersonal
         "se le" that every variety writes with le. These go to the check
         file for a reviewed batch; --apply never touches them.
"""

import collections
import json
import os
import re
import sys
import unicodedata
from typing import Any

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import align  # noqa: E402
import demonyms  # noqa: E402
import spell  # noqa: E402
from aligned import AlignedRow, read_aligned as aligned_rows  # noqa: E402

EnglishIndex = dict[tuple[str, str, str, str], list[AlignedRow]]

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF_REPORT = os.path.join(HERE, "tmp", "leismo.tsv")
DEF_CHECK = os.path.join(HERE, "tmp", "leismo-check.tsv")
DEF_ALIGNED = os.path.join(HERE, "tmp", "aligned.tsv")
DEF_SKIP = [os.path.join(HERE, "spell-nofix.txt"),
            os.path.join(HERE, "variety-keep.txt")]

# --- the verb table ------------------------------------------------------

# The le/les of these verbs is a real indirect object. "Robar", "quitar" and
# "sacar" are here for the thing taken from a person ("robarle la bolsa");
# their direct object is never the person.
DATIVE = """
    agradar agradecer aconsejar arrancar arrebatar bastar cantar caber caer
    cobrar comunicar conceder contar contestar convenir corresponder costar
    dar deber decir dedicar demandar desagradar disgustar doler enseñar
    entregar enviar escribir exigir explicar faltar gritar gustar encantar
    importar impedir interesar jurar leer mandar mentir mostrar negar ocurrir
    ofrecer ordenar otorgar pagar parecer pedir pertenecer pesar poner
    preguntar prestar prohibir prometer proporcionar quedar quitar reclamar
    regalar responder robar rogar sacar sentar sobrar suceder suministrar
    suplicar susurrar tirar tocar urgir vender comprar meter llorar echar
    abastecer permitir cambiar cortar rajar lavar romper arreglar
    ir tener ser estar
    pasar suceder sonreír hablar preocupar doler resultar repugnar
    horrorizar avergonzar atraer conferir asignar describir mencionar
    reportar imponer infundir transmitir tramitar devolver desear
    sobrevenir llegar venir valer tender conseguir asegurar entristecer
    complacer rebanar llenar dirigir aguardar prometer confesar contestar
    encargar arrebatar sentar apetecer bastar quitar reprochar
    sugerir rendir vendar
""".split()

# The direct object of these is the person, so le/les is leísmo.
TRANS = """
    abandonar abrazar acompañar acusar admirar adorar ahuyentar alabar
    alejar amar amenazar aniquilar apartar aplastar apuñalar arrestar
    asesinar asustar atacar atrapar azotar besar buscar calmar capturar
    cazar combatir contratar convencer culpar dañar decapitar defender
    derrotar desafiar deslumbrar despedir destruir detener elegir emplazar
    emplear encontrar encubrir enterrar engañar esperar exterminar ejecutar
    golpear herir ignorar impresionar incinerar invocar irritar liberar
    manipular matar mirar mutilar necesitar nombrar observar odiar ofender
    perseguir persuadir presionar proteger quemar rechazar reconocer
    recompensar reducir reprender recriminar rescatar respetar salvar
    silenciar sobornar sorprender sustituir temer torturar traicionar usar
    vencer ver vigilar visitar vitorear expulsar
    conocer acechar escoltar devorar arrastrar zarandear vituperar venerar
    vetar tolerar superar guiar enfrentar maldecir rodear consultar
    evitar forzar obligar acorralar aterrorizar humillar castigar juzgar
    interrogar apresar acuchillar aniquilar sepultar linchar apalear
    envenenar estrangular masacrar despertar despreciar envidiar
    redimir retar representar relegar retratar convertir reasignar
    dispersar asediar morder rozar regir encerrar encarcelar coronar
    derribar abatir aturdir empujar atar amarrar
""".split()

# The verb takes either object; the English settles the line. In neutral
# Latin American Spanish the first group (ayudar, seguir, obedecer, creer,
# escuchar, oír) is normally direct, but each line is read before it changes.
AMBIG = """
    aceptar advertir afectar avisar ayudar comprender considerar creer curar
    declarar dejar dominar entender escuchar ganar hacer informar
    llamar llevar mantener molestar obedecer oír pegar perdonar preparar
    presentar querer recordar satisfacer seguir servir tratar traer
    asociar tomar unir vestir confirmar parar sujetar apoyar creerse
    recomendar
""".split()

CLASS = {}
for w in DATIVE:
    CLASS[w] = "dative"
for w in TRANS:
    CLASS[w] = "trans"
for w in AMBIG:
    CLASS[w] = "ambig"

# Auxiliaries a clitic may climb over: the head verb of the chain is what
# classifies the clitic, so these are stepped through, not matched.
AUX = """
    haber ir poder deber soler volver acabar empezar comenzar terminar estar
    ser tener querer intentar necesitar dejar
""".split()

# Words a chain may carry between the auxiliary and the head verb.
CHAIN_FILLER = {"a", "de", "que", "no", "ya", "aún", "aun", "todavía", "nunca",
                "jamás", "siempre", "también", "tampoco", "solo", "sólo", "se",
                "me", "te", "nos", "os", "le", "les", "lo", "la", "los", "las",
                "bien", "mal", "pronto", "ahora", "luego", "por", "para"}

# Irregular stems and forms the regular generator cannot reach. A stem is
# expanded with the ending set named next to it; a bare form is taken as it
# is. Only the verbs the corpus actually uses irregularly are listed.
IRREGULAR = {
    "ver": ["veo", "ves", "ve", "vemos", "veis", "ven", "vea", "veas",
            "veamos", "veáis", "vean", "vi", "viste", "vio", "vimos",
            "visteis", "vieron", "viera", "vieras", "viéramos", "vieran",
            "viese", "vieses", "viesen", "viendo", "visto", "vista",
            "vistos", "vistas", "veré", "verás", "verá", "veremos",
            "verán", "vería", "verías", "veríamos", "verían", "veía",
            "veías", "veíamos", "veían", "ver"],
    "encontrar": ["encuentro", "encuentras", "encuentra", "encuentran",
                  "encuentre", "encuentres", "encuentren"],
    "detener": ["detengo", "detiene", "detienes", "detienen", "detenga",
                "detengas", "detengan", "detuve", "detuviste", "detuvo",
                "detuvimos", "detuvieron", "detuviera", "detuvieran",
                "detuviese", "detuviesen", "detendré", "detendrá",
                "detendrán", "detendría", "detendrían", "deteniendo",
                "detenido", "detenida", "detenidos", "detenidas"],
    "seguir": ["sigo", "sigue", "sigues", "siguen", "siga", "sigas",
               "sigamos", "sigan", "siguió", "siguieron", "siguiera",
               "siguieran", "siguiese", "siguiesen", "siguiendo", "seguido"],
    "conocer": ["conozco", "conozca", "conozcas", "conozcamos", "conozcan"],
    "traer": ["traigo", "traiga", "traigas", "traigan", "traje", "trajiste",
              "trajo", "trajimos", "trajeron", "trajera", "trajeran",
              "trajese", "trajesen", "trayendo", "traído", "traída"],
    "oír": ["oigo", "oyes", "oye", "oímos", "oís", "oyen", "oiga", "oigas",
            "oigan", "oí", "oíste", "oyó", "oyeron", "oyera", "oyeran",
            "oyese", "oyesen", "oyendo", "oído", "oída", "oír", "oiré",
            "oirá", "oirán", "oiría", "oirían"],
    "creer": ["creyó", "creyeron", "creyera", "creyeran", "creyese",
              "creyesen", "creyendo", "creído", "creída"],
    "destruir": ["destruyo", "destruyes", "destruye", "destruyen",
                 "destruya", "destruyas", "destruyan", "destruyó",
                 "destruyeron", "destruyera", "destruyeran", "destruyendo",
                 "destruido", "destruida"],
    "defender": ["defiendo", "defiendes", "defiende", "defienden",
                 "defienda", "defiendas", "defiendan"],
    "perseguir": ["persigo", "persigue", "persigues", "persiguen",
                  "persiga", "persigan", "persiguió", "persiguieron",
                  "persiguiendo", "perseguido"],
    "querer": ["quiero", "quieres", "quiere", "queremos", "quieren",
               "quiera", "quieras", "quieran", "quise", "quisiste", "quiso",
               "quisieron", "quisiera", "quisieras", "quisieran", "quisiese",
               "quisiesen", "querré", "querrá", "querrán", "querría",
               "querrían", "queriendo", "querido", "querida"],
    "poder": ["puedo", "puedes", "puede", "podemos", "pueden", "pueda",
              "puedas", "puedan", "pude", "pudiste", "pudo", "pudimos",
              "pudieron", "pudiera", "pudieras", "pudieran", "pudiese",
              "pudiesen", "podré", "podrá", "podrán", "podría", "podrías",
              "podríamos", "podrían", "pudiendo", "podido"],
    "hacer": ["hago", "haces", "hace", "hacemos", "hacen", "haga", "hagas",
              "hagamos", "hagan", "hice", "hiciste", "hizo", "hicimos",
              "hicieron", "hiciera", "hicieras", "hicieran", "hiciese",
              "hiciesen", "haré", "harás", "hará", "haremos", "harán",
              "haría", "harías", "harían", "haciendo", "hecho", "hecha",
              "hechos", "hechas", "haz", "hacer"],
    "decir": ["digo", "dices", "dice", "decimos", "dicen", "diga", "digas",
              "digamos", "digan", "dije", "dijiste", "dijo", "dijimos",
              "dijeron", "dijera", "dijeras", "dijeran", "dijese", "dijesen",
              "diré", "dirás", "dirá", "diremos", "dirán", "diría", "dirías",
              "dirían", "diciendo", "dicho", "dicha", "di", "decir"],
    "dar": ["doy", "das", "da", "damos", "dais", "dan", "dé", "des", "demos",
            "den", "di", "diste", "dio", "dí", "dimos", "disteis", "dieron",
            "diera", "dieras", "dieran", "diese", "diesen", "daré", "darás",
            "dará", "daremos", "darán", "daría", "darías", "darían",
            "dando", "dado", "dada", "daba", "dabas", "daban", "dar"],
    "tener": ["tengo", "tienes", "tiene", "tenemos", "tienen", "tenga",
              "tengas", "tengan", "tuve", "tuviste", "tuvo", "tuvimos",
              "tuvieron", "tuviera", "tuvieran", "tuviese", "tuviesen",
              "tendré", "tendrá", "tendrán", "tendría", "tendrían",
              "teniendo", "tenido", "tenía", "tenías", "tenían", "tener"],
    "ir": ["voy", "vas", "va", "vamos", "vais", "van", "vaya", "vayas",
           "vayamos", "vayan", "fui", "fuiste", "fue", "fuimos", "fueron",
           "fuera", "fueran", "fuese", "fuesen", "iré", "irás", "irá",
           "iremos", "irán", "iría", "irían", "iba", "ibas", "iban", "yendo",
           "ido", "ir"],
    "haber": ["he", "has", "ha", "hemos", "habéis", "han", "haya", "hayas",
              "hayamos", "hayan", "había", "habías", "habíamos", "habían",
              "hube", "hubo", "hubieron", "hubiera", "hubieras", "hubieran",
              "hubiese", "hubieses", "hubiesen", "habré", "habrá", "habrán",
              "habría", "habrían", "habiendo", "habido", "haber"],
    "ser": ["soy", "eres", "es", "somos", "sois", "son", "sea", "seas",
            "seamos", "sean", "fui", "fuiste", "fue", "fuimos", "fueron",
            "fuera", "fueran", "fuese", "fuesen", "seré", "será", "serán",
            "sería", "serían", "era", "eras", "éramos", "eran", "siendo",
            "sido", "ser"],
    "estar": ["estoy", "estás", "está", "estamos", "están", "esté", "estés",
              "estén", "estuve", "estuviste", "estuvo", "estuvimos",
              "estuvieron", "estuviera", "estuvieran", "estuviese",
              "estuviesen", "estaré", "estará", "estarán", "estaría",
              "estarían", "estando", "estado", "estar"],
    "servir": ["sirvo", "sirves", "sirve", "sirven", "sirva", "sirvas",
               "sirvan", "sirvió", "sirvieron", "sirviera", "sirvieran",
               "sirviendo", "servido"],
    "pedir": ["pido", "pides", "pide", "piden", "pida", "pidas", "pidan",
              "pidió", "pidieron", "pidiera", "pidieran", "pidiese",
              "pidiesen", "pidiendo", "pedido"],
    "contar": ["cuento", "cuentas", "cuenta", "cuentan", "cuente", "cuentes",
               "cuenten"],
    "recordar": ["recuerdo", "recuerdas", "recuerda", "recuerdan",
                 "recuerde", "recuerdes", "recuerden"],
    "mostrar": ["muestro", "muestras", "muestra", "muestran", "muestre",
                "muestres", "muestren"],
    "poner": ["pongo", "pones", "pone", "ponen", "ponga", "pongas",
              "pongan", "puse", "pusiste", "puso", "pusieron", "pusiera",
              "pusieran", "pusiese", "pusiesen", "pondré", "pondrá",
              "pondrán", "pondría", "pondrían", "poniendo", "puesto",
              "puesta", "pon", "poner"],
    "quedar": ["queda", "quedan", "quedaba", "quedaban", "quede", "queden"],
    "perder": ["pierdo", "pierdes", "pierde", "pierden", "pierda", "pierdan"],
    "volver": ["vuelvo", "vuelves", "vuelve", "vuelven", "vuelva", "vuelvan",
               "volví", "volvió", "volvieron", "volviendo", "vuelto"],
    "morir": ["muero", "mueres", "muere", "mueren", "muera", "mueran",
              "murió", "murieron", "muriendo", "muerto"],
    "empezar": ["empiezo", "empiezas", "empieza", "empiezan", "empiece",
                "empiecen"],
    "comenzar": ["comienzo", "comienzas", "comienza", "comienzan",
                 "comience", "comiencen"],
    "encubrir": ["encubierto", "encubierta"],
    "herir": ["hiero", "hieres", "hiere", "hieren", "hiera", "hieras",
              "hieran", "hirió", "hirieron", "hiriera", "hirieran",
              "hiriese", "hiriesen", "hiriendo"],
    "forzar": ["fuerzo", "fuerzas", "fuerza", "fuerzan", "fuerce",
               "fuerces", "fuercen"],
    "elegir": ["elijo", "elige", "eliges", "eligen", "elija", "elijas",
               "elijan", "eligió", "eligieron", "eligiera", "eligieran",
               "eligiendo"],
    "despertar": ["despierto", "despiertas", "despierta", "despiertan",
                  "despierte", "despiertes", "despierten"],
    "despedir": ["despido", "despide", "despides", "despiden", "despida",
                 "despidas", "despidan", "despidió", "despidieron",
                 "despidiera", "despidieran", "despidiendo"],
    "reducir": ["reduzco", "reduzca", "reduzcas", "reduzcan", "redujo",
                "redujeron", "redujera", "redujeran", "redujese"],
    "morder": ["muerdo", "muerdes", "muerde", "muerden", "muerda",
               "muerdas", "muerdan"],
    "convertir": ["convierto", "conviertes", "convierte", "convierten",
                  "convierta", "conviertas", "conviertan", "convirtió",
                  "convirtieron", "convirtiera", "convirtieran",
                  "convirtiese", "convirtiendo"],
    "encerrar": ["encierro", "encierras", "encierra", "encierran",
                 "encierre", "encierres", "encierren"],
    "regir": ["rijo", "rige", "riges", "rigen", "rija", "rijas", "rijan",
              "rigió", "rigieron", "rigiendo"],
    "sugerir": ["sugiero", "sugieres", "sugiere", "sugieren", "sugiera",
                "sugieran", "sugirió", "sugirieron", "sugiriendo"],
    "satisfacer": ["satisfago", "satisface", "satisfacen", "satisfaga",
                   "satisfagan", "satisfizo", "satisfecho", "satisfecha"],
    "sonreír": ["sonrío", "sonríes", "sonríe", "sonríen", "sonría",
                "sonrían", "sonrió", "sonrieron", "sonriendo", "sonreído",
                "sonreír"],
    "seguir_aux": [],
}

ENDINGS = {
    "ar": ["ar", "ando", "ado", "ada", "ados", "adas", "o", "as", "a",
           "amos", "áis", "an", "aba", "abas", "ábamos", "abais", "aban",
           "é", "aste", "ó", "asteis", "aron", "aré", "arás", "ará",
           "aremos", "aréis", "arán", "aría", "arías", "aríamos", "aríais",
           "arían", "e", "es", "emos", "éis", "en", "ara", "aras",
           "áramos", "arais", "aran", "ase", "ases", "ásemos", "aseis",
           "asen", "ad"],
    "er": ["er", "iendo", "ido", "ida", "idos", "idas", "o", "es", "e",
           "emos", "éis", "en", "ía", "ías", "íamos", "íais", "ían", "í",
           "iste", "ió", "imos", "isteis", "ieron", "eré", "erás", "erá",
           "eremos", "eréis", "erán", "ería", "erías", "eríamos", "eríais",
           "erían", "a", "as", "amos", "áis", "an", "iera", "ieras",
           "iéramos", "ierais", "ieran", "iese", "ieses", "iésemos",
           "ieseis", "iesen", "ed"],
    "ir": ["ir", "iendo", "ido", "ida", "idos", "idas", "o", "es", "e",
           "imos", "ís", "en", "ía", "ías", "íamos", "íais", "ían", "í",
           "iste", "ió", "isteis", "ieron", "iré", "irás", "irá", "iremos",
           "iréis", "irán", "iría", "irías", "iríamos", "iríais", "irían",
           "a", "as", "amos", "áis", "an", "iera", "ieras", "iéramos",
           "ierais", "ieran", "iese", "ieses", "iésemos", "ieseis", "iesen",
           "id"],
}


def deaccent(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


# Lemmas whose regular paradigm is all noise: the stem is one or two letters,
# so the generator would claim ordinary words ("sa" for ser, "a" for ir,
# "habí" for haber, which "hábiles" ends in). Their forms come from IRREGULAR.
IRREGULAR_ONLY = {"ser", "ir", "ver", "dar", "oír", "haber"}

# Orthographic stem changes before a front vowel: buscar -> busque,
# pagar -> pague, empezar -> empiece, proteger -> proteja.
SPELLING = [("car", "qu", "ar"), ("gar", "gu", "ar"), ("zar", "c", "ar"),
            ("ger", "j", "er"), ("gir", "j", "ir")]
FRONT = {"ar": ["e", "es", "emos", "éis", "en", "é"],
         "er": ["a", "as", "amos", "áis", "an", "o"],
         "ir": ["a", "as", "amos", "áis", "an", "o"]}


def paradigm(lemma):
    """The regular forms of a lemma, plus its irregular ones."""
    forms = {lemma}
    forms |= set(IRREGULAR.get(lemma, ()))
    if lemma in IRREGULAR_ONLY:
        return forms
    conj = None
    for suffix in ("ar", "er", "ir", "ír"):
        if lemma.endswith(suffix):
            conj, stem = suffix.replace("ír", "ir"), lemma[:-2]
            break
    if not conj or len(stem) < 2:
        return forms
    for end in ENDINGS[conj]:
        forms.add(stem + end)
    for tail, repl, kind in SPELLING:
        if lemma.endswith(tail):
            alt = lemma[:-len(tail)] + repl
            for end in FRONT[kind]:
                forms.add(alt + end)
    return forms


def build_forms():
    """-> {deaccented form: [lemma, ...]} over every lemma of the table."""
    forms = collections.defaultdict(set)
    for lemma in list(CLASS) + AUX:
        for f in paradigm(lemma):
            forms[deaccent(f)].add(lemma)
    return {k: sorted(v) for k, v in forms.items()}


IMPERATIVE_IRREGULAR = {
    "di": "decir", "haz": "hacer", "ve": "ver", "ten": "tener",
    "ven": "venir", "pon": "poner", "sal": "salir", "sé": "ser",
    "da": "dar", "oye": "oír",
}


def enclitic_hosts():
    """{deaccented form: lemma} for the words a clitic may attach to.

    Spanish attaches a clitic only to an infinitive, a gerund or an
    affirmative imperative, so a finite form is never an enclitic host. The
    restriction is what keeps "viles" from parsing as "vi" + "les" and
    "sale" as "sa" + "le".
    """
    hosts = {}
    for lemma in list(CLASS) + AUX:
        conj = "ar" if lemma.endswith("ar") else \
               "er" if lemma.endswith("er") else "ir"
        stem = lemma[:-2]
        forms = {lemma}
        forms |= {f for f in paradigm(lemma) if f.endswith("ndo")}
        if len(stem) >= 2:
            if conj == "ar":
                forms |= {stem + "a", stem + "e", stem + "ad", stem + "emos"}
            else:
                forms |= {stem + "e", stem + "a", stem + "ed", stem + "id",
                          stem + "amos"}
        for f in forms:
            hosts.setdefault(deaccent(f), lemma)
    for form, lemma in IMPERATIVE_IRREGULAR.items():
        if lemma in CLASS or lemma in AUX:
            hosts.setdefault(deaccent(form), lemma)
    return hosts


FORMS = build_forms()
HOSTS = enclitic_hosts()
AUX_SET = set(AUX)


def lemma_of(word):
    """The lemma of a verb form, preferring a classified one over an aux."""
    cands = FORMS.get(deaccent(word))
    if not cands:
        return None
    for lemma in cands:
        if lemma in CLASS and lemma not in AUX_SET:
            return lemma
    return cands[0]


# --- gender cues ---------------------------------------------------------

EN_MALE = re.compile(r"\b(him|himself|his|he|man|men|father|brother|son|"
                     r"husband|lord|sir|king|master|boy|uncle|nephew)\b", re.I)
EN_FEMALE = re.compile(r"\b(her|herself|hers|she|woman|women|mother|sister|"
                       r"daughter|wife|lady|queen|mistress|girl|aunt|niece|"
                       r"priestess)\b", re.I)
EN_PLURAL = re.compile(r"\b(them|themselves|they|their)\b", re.I)

# --- the object test on the English ---------------------------------------
#
# DECISIONS: the ambiguous verbs are converted by default, with le kept only
# where the English shows an indirect object. The reliable evidence is the
# pronoun the English verb itself governs, so these lemmas are promoted to
# `auto` only when the aligned English writes "<verb> him/her/them/it" with
# no second noun phrase after the pronoun ("bring him the ring" is
# ditransitive and stays le). The pronoun also gives the gender directly,
# which is stronger evidence than a pronoun anywhere in the field.
#
# `llamar` is deliberately absent: its naming sense ("le llamamos elfo",
# "al hielo se le llama Stalhrim") keeps le in every variety.
EN_OBJECT = {
    "ayudar": r"help(?:s|ed|ing)?|aid(?:s|ed|ing)?|assist(?:s|ed|ing)?",
    "seguir": r"follow(?:s|ed|ing)?",
    "obedecer": r"obey(?:s|ed|ing)?",
    "creer": r"believ(?:e|es|ed|ing)",
    "escuchar": r"listen(?:s|ed|ing)?|hear(?:s|d|ing)?",
    "oír": r"hear(?:s|d|ing)?|listen(?:s|ed|ing)?",
}

# llevar, dejar and hacer are deliberately absent. All three are ditransitive
# or causative in Spanish, so the English pronoun does not settle the case:
# "bring him evidence" and "it will take them two weeks" are datives, and a
# causative "hacerle visualizar el sonido" keeps le because the infinitive
# carries its own object. Their rows stay in the check file for the batch.

# A determiner right after the pronoun makes the English ditransitive, so the
# Spanish clitic is the indirect object: "bring him the ring", "make him a
# knight", "leave her his sword".
EN_SECOND_OBJECT = (r"a|an|the|his|her|hers|their|its|my|our|your|this|that|"
                    r"these|those|some|any|no|one|two|three|another|enough")

# "her" is also a possessive, so it only counts as the object when what
# follows cannot be the noun it would determine.
EN_AFTER_HER = (r"to|from|with|in|on|at|for|about|and|or|but|if|when|so|"
                r"that|back|out|up|down|away|again|now|then|here|there|"
                r"before|after|until|while|as|because|of|into|through|over|"
                r"first|too|anyway|instead|alone|off|along|behind|around")

EN_PRONOUN_GENDER = {"him": "m", "himself": "m", "it": "m",
                     "her": "f", "herself": "f",
                     "them": "p", "themselves": "p"}


def object_gender(lemma, en):
    """-> 'm', 'f', 'p' or None from "<English verb> him/her/them/it"."""
    forms = EN_OBJECT.get(lemma)
    if not forms or not en or len(en) > EN_MAX:
        return None
    rx = re.compile(
        r"\b(?:" + forms + r")\s+(?:to\s+|at\s+|for\s+)?"
        r"(him|himself|her|herself|them|themselves|it)\b"
        r"(?!\s+(?:" + EN_SECOND_OBJECT + r")\b)", re.I)
    for m in rx.finditer(en):
        pron = m.group(1).lower()
        if pron == "her":
            tail = en[m.end():m.end() + 30].lstrip()
            if tail and not re.match(
                    r"(?:[^\w\s]|(?:" + EN_AFTER_HER + r")\b)", tail, re.I):
                continue
        return EN_PRONOUN_GENDER[pron]
    return None
# The pronouns that name the object outright, as against "his"/"her", which
# are also possessives and so say nothing about the object of the verb.
EN_MALE_STRONG = re.compile(r"\b(him|himself|he)\b", re.I)
EN_FEMALE_PLURAL = re.compile(r"\b(women|sisters|ladies|priestesses|girls|"
                              r"daughters|wives|queens|maidens)\b", re.I)

ES_FEMALE = re.compile(
    r"(?<![^\W\d_])(ella|ellas|la mujer|las mujeres|señora|señoras|hermana|"
    r"hermanas|madre|hija|hijas|esposa|reina|sacerdotisa|dama|doncella|"
    r"bruja|vampiresa|chica|muchacha|anciana|viuda)(?![^\W\d_])", re.I)
ES_MALE = re.compile(
    r"(?<![^\W\d_])(él|ellos|el hombre|los hombres|señor|señores|hermano|"
    r"hermanos|padre|hijo|hijos|esposo|marido|rey|sacerdote|muchacho|chico|"
    r"anciano|viudo|maestro|capitán|guardia)(?![^\W\d_])", re.I)


# Above this many characters the aligned English is a whole book rather than
# the line, so a pronoun in it says nothing about this sentence's referent.
EN_MAX = 600


def gender_from(en, es_window):
    """-> ('m' | 'f' | None, 'en' | 'es' | '') for a singular referent.

    Only an English "him"/"he" with no female word anywhere in the field
    decides on its own: "her" and "his" are both object and possessive, so a
    field can say "her friend" about a man and "his family" about a woman.
    Everything else advises ("es") and the row goes to the check file.
    """
    if en and len(en) > EN_MAX:
        en = ""
    if en:
        male = bool(EN_MALE_STRONG.search(en))
        female = bool(EN_FEMALE.search(en))
        if male and not female:
            return "m", "en"
        if female and not EN_MALE.search(en):
            return "f", "es"
    male = bool(ES_MALE.search(es_window))
    female = bool(ES_FEMALE.search(es_window))
    if male != female:
        return ("m" if male else "f"), "es"
    return None, ""


def number_gender_plural(en, es_window):
    """-> ('m' (los) | 'f' (las) | None, source) for a plural referent.

    "los" covers a male and a mixed group, so an English "them" with no
    female word in the field decides; an all-female group is the only wrong
    reading and the female words catch it.
    """
    if en and len(en) > EN_MAX:
        en = ""
    if en and EN_PLURAL.search(en) and not EN_FEMALE.search(en) \
            and not EN_FEMALE_PLURAL.search(en):
        return "m", "en"
    if ES_FEMALE.search(es_window) and not ES_MALE.search(es_window):
        return "f", "es"
    if en and EN_FEMALE.search(en):
        return "f", "es"
    if en and EN_PLURAL.search(en):
        return "m", "es"
    return None, ""


# --- finding the clitics -------------------------------------------------

TAG = re.compile(r"<[^>]*>")
WORD = r"[^\W\d_]+"
PROCLITIC = re.compile(r"(?<![^\W\d_])(les|le)(?![^\W\d_])", re.I)
ENCLITIC = re.compile(r"(?<![^\W\d_])([^\W\d_]{2,}?)(les|le)(?![^\W\d_])", re.I)
TOKEN = re.compile(WORD)

REPLACEMENT = {("le", "m"): "lo", ("le", "f"): "la",
               ("les", "m"): "los", ("les", "f"): "las"}


# What counts as the head of a chain when the table does not know the verb:
# an infinitive, a gerund or a participle. A finite form the table misses is
# left to the auxiliary, so "le tengo miedo" stays dative and "le va a
# identificar" is reported as unknown rather than guessed.
VERBISH = re.compile(r"(?:ar|er|ir|ír|ando|iendo|[aií]d[oa]s?)$")
IRREGULAR_PARTICIPLES = {
    "muerto", "puesto", "visto", "dicho", "hecho", "escrito", "roto",
    "vuelto", "abierto", "cubierto", "descubierto", "resuelto", "impuesto",
    "compuesto", "propuesto", "satisfecho", "deshecho", "devuelto",
}


def flat(text):
    """The text with tags and escapes blanked, positions preserved."""
    out = TAG.sub(lambda m: " " * len(m.group(0)), text)
    return out.replace("\\r", "  ").replace("\\n", "  ").replace("\\t", "  ")


def head_verb(text, pos):
    """The verb a proclitic at `pos` attaches to -> (word, lemma) or None.

    Steps over auxiliaries and the fillers of a chain ("le voy a matar",
    "le he visto", "le puede haber visto"), and stops at a word that is not
    a verb form and not a filler.
    """
    aux_seen = None
    for m in TOKEN.finditer(text, pos):
        if m.start() > pos + 60:
            break
        word = m.group(0)
        low = word.lower()
        lemma = lemma_of(low)
        if lemma and (lemma not in AUX_SET or lemma in CLASS):
            if lemma in AUX_SET and lemma in CLASS:
                aux_seen = aux_seen or (word, lemma)
                pos = m.end()
                continue
            return word, lemma
        if lemma and lemma in AUX_SET:
            aux_seen = aux_seen or (word, lemma)
            pos = m.end()
            continue
        if low in CHAIN_FILLER:
            pos = m.end()
            continue
        # An unrecognized word that looks like a verb is the head of the
        # chain and is reported as unknown; anything else ("le va bien")
        # leaves the auxiliary as the verb.
        if VERBISH.search(low) or low in IRREGULAR_PARTICIPLES:
            return word, None
        return aux_seen or (word, None)
    return aux_seen


# A determiner right after the verb usually introduces the direct object, so
# the clitic is the indirect one ("le salvó la vida", "le corté la mano").
DETERMINER = {"el", "la", "los", "las", "un", "una", "unos", "unas", "su",
              "sus", "mi", "mis", "tu", "tus", "nuestro", "nuestra",
              "nuestros", "nuestras", "este", "esta", "estos", "estas",
              "ese", "esa", "esos", "esas", "algo", "todo", "toda", "dos",
              "tres", "varios", "cierta", "cierto", "otra", "otro"}


def guards(text, start, end, head=None):
    """-> a reason string that forces the "check" class, or ""."""
    before = text[max(0, start - 12):start].lower()
    if re.search(r"(?<![^\W\d_])se\s+$", before):
        return "se-impersonal"     # "se le ve", "se les ha visto": le stands
    tail = text[end:end + 40]
    if head:
        i = tail.lower().find(head.lower())
        if i >= 0:
            tail = tail[i + len(head):]
    # Only whitespace may separate the verb from the determiner: a sentence
    # boundary in between means the next clause has started ("...pueda
    # verle. El objetivo puede atacar").
    nxt = re.match(r"[ \t]*([^\W\d_]+)", tail)
    if nxt and nxt.group(1).lower() in DETERMINER:
        return "object-ahead"      # the direct object follows the verb
    return ""


def occurrences(text):
    """Yield (start, end, clitic, verb word, lemma, kind) over one text."""
    s = flat(text)
    taken = []
    for m in ENCLITIC.finditer(s):
        stem, clitic = m.group(1), m.group(2)
        lemma = HOSTS.get(deaccent(stem))
        if not lemma:
            continue
        taken.append((m.start(2), m.end(2)))
        yield (m.start(2), m.end(2), clitic.lower(), stem, lemma, "enclitic",
               guards(s, m.start(1), m.end(2)))
    for m in PROCLITIC.finditer(s):
        if any(a <= m.start() < b for a, b in taken):
            continue
        head = head_verb(s, m.end())
        if not head:
            yield (m.start(), m.end(), m.group(0).lower(), "", None,
                   "proclitic", guards(s, m.start(), m.end()))
            continue
        yield (m.start(), m.end(), m.group(0).lower(), head[0], head[1],
               "proclitic", guards(s, m.start(), m.end(), head[0]))


# --- the report ----------------------------------------------------------

def read_aligned(path: str | os.PathLike[str]) -> EnglishIndex:
    """Index all core copies by type, id, field, and dialogue topic."""
    out: EnglishIndex = {}
    if not os.path.exists(path):
        return out
    for row in aligned_rows(path, core_only=True):
        key = (row["type"], row["id"].lower(), row["field"], row["topic"].lower())
        out.setdefault(key, []).append(row)
    return out


def english_for(aligned: EnglishIndex, rtype: str, rid: str, field: str,
                topic: str = "", source: str | None = None) -> str:
    base = field.split(":")[0]
    for f in (field, base, "text", "description", "value"):
        rows = aligned.get((rtype, rid.lower(), f, topic.lower()), [])
        if source:
            rows = [r for r in rows if not r["es_sources"] or any(
                os.path.realpath(p) == os.path.realpath(source) for p in r["es_sources"])]
        values = {r["en"] for r in rows}
        if len(values) > 1:
            raise ValueError(f"leismo: ambiguous English for {rtype}:{rid} {f} topic {topic}")
        if values:
            return values.pop().replace("\\n", " ").replace("\\r", " ")
    return ""


def classify(clitic, lemma, en, window):
    """-> (klass, proposal, confidence, gender)."""
    if lemma is None:
        return "unknown", "", "check", ""
    klass = CLASS.get(lemma, "unknown")
    if klass == "dative":
        return "dative", "", "keep", ""
    obj = object_gender(lemma, en)
    if obj:
        g = "m" if obj == "p" else obj
        proposal = REPLACEMENT.get((clitic, g), "")
        if proposal and ((clitic == "les") == (obj == "p")):
            return klass, proposal, "auto", g
    if clitic == "les":
        g, source = number_gender_plural(en, window)
    else:
        g, source = gender_from(en, window)
    proposal = REPLACEMENT.get((clitic, g), "")
    if klass == "trans" and proposal and source == "en":
        return klass, proposal, "auto", g
    return klass, proposal, "check", g or ""


def fix_record(rec: dict[str, Any], aligned: EnglishIndex, rows: list[list[str]],
               counts: collections.Counter[tuple[str, str, str]], want_all: bool,
               topic: str = "", source: str | None = None) -> bool:
    rtype = str(rec.get("type") or "")
    spec = align.FIELDS.get(rtype)
    rid = str(rec.get(spec[0] if spec else "id", ""))
    dirty = False

    def run(text: str, field: str) -> str:
        nonlocal dirty
        en = english_for(aligned, rtype, rid, field, topic, source)
        edits = []
        for a, b, clitic, verb, lemma, kind, reason in occurrences(text):
            window = text[max(0, a - 120):b + 120]
            klass, proposal, conf, gender = classify(clitic, lemma, en, window)
            if reason and conf == "auto":
                conf = "check"
            counts[(rtype, klass, conf if klass != "dative" else "keep")] += 1
            counts[("*", klass, "*")] += 1
            if klass in ("dative",) and not want_all:
                continue

            shown = proposal
            if shown and text[a:a + 1].isupper():
                shown = shown[:1].upper() + shown[1:]
            rows.append([rtype, rid, field, kind, clitic, verb, lemma or "",
                         klass, gender, shown, conf, reason,
                         demonyms.window(text, a, b),
                         demonyms.window(text, a, b, shown or clitic),
                         en[:160]])
            if conf == "auto" and proposal:
                if text[a:a + 1].isupper():   # "Le encontrarás" -> "Lo ..."
                    proposal = proposal[:1].upper() + proposal[1:]
                edits.append((a, b, proposal))
        if not edits:
            return text
        dirty = True
        # The enclitic and proclitic passes yield in their own order, so the
        # edits are sorted before the text is rebuilt; an unsorted list would
        # splice the same span twice ("seguirle" -> "seguirloLo").
        edits.sort()
        out, last = [], 0
        for a, b, proposal in edits:
            if a < last:
                continue
            out.append(text[last:a])
            out.append(proposal)
            last = b
        out.append(text[last:])
        return "".join(out)

    if spec:
        for field in spec[1]:
            if field in ("name", "rank_names"):
                continue
            v = rec.get(field)
            if field == "value":
                if isinstance(v, dict) and v.get("type") == "String":
                    v["data"] = run(v["data"], field)
            elif isinstance(v, str):
                rec[field] = run(v, field)
    script_field = "text" if rtype == "Script" else \
        "script_text" if rtype == "DialogueInfo" else None
    if script_field and isinstance(rec.get(script_field), str):
        rec[script_field] = spell.sub_script_literals(
            rec[script_field], lambda text: run(text, script_field))
    return dirty


HEADER = ["type", "id", "field", "position", "clitic", "verb", "lemma",
          "class", "gender", "proposed", "confidence", "reason", "before",
          "after", "english"]


def main(argv: list[str]) -> None:
    argv = list(argv[1:])
    apply = "--apply" in argv
    want_all = "--all" in argv
    show_verbs = "--verbs" in argv
    show_unknown = "--unknown" in argv
    argv = [a for a in argv
            if a not in ("--apply", "--all", "--verbs", "--unknown")]

    def opt(flag, default):
        out = []
        while flag in argv:
            i = argv.index(flag)
            out.append(argv[i + 1])
            del argv[i:i + 2]
        return out or default

    report_path = opt("--report", [DEF_REPORT])[-1]
    check_path = opt("--check", [DEF_CHECK])[-1]
    aligned_path = opt("--aligned", [DEF_ALIGNED])[-1]
    skip_paths = opt("--skip", DEF_SKIP)
    dirs = [a for a in argv if not a.startswith("-")]

    if show_verbs:
        for lemma in sorted(CLASS):
            print(f"{CLASS[lemma]:7s}  {lemma}")
        return
    if not dirs:
        sys.exit(__doc__)

    skip = set()
    for path in skip_paths:
        skip |= demonyms.read_skip(path)
    aligned = read_aligned(aligned_path)

    files = list(demonyms.json_files(dirs))
    loaded = [(p, json.load(open(p, encoding="utf-8"))) for p in files]

    rows: list[list[str]] = []
    counts: collections.Counter[tuple[str, str, str]] = collections.Counter()
    skipped = 0
    pending = []
    for path, data in loaded:
        dirty = False
        topic = ""
        for rec in data:
            if rec.get("type") == "Dialogue":
                topic = str(rec.get("id") or "")
            if spell.location(rec).lower() in skip:
                skipped += 1
                continue
            if fix_record(rec, aligned, rows, counts, want_all,
                          topic if rec.get("type") == "DialogueInfo" else "", path):
                dirty = True
        if dirty and apply:
            pending.append((path, data))
    for path, data in pending:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")

    def write(path, selected):
        if path == "-":
            out = sys.stdout
        else:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            out = open(path, "w", encoding="utf-8")
        out.write("\t".join(HEADER) + "\n")
        for row in selected:
            out.write("\t".join(str(c).replace("\t", " ") for c in row) + "\n")
        if out is not sys.stdout:
            out.close()

    write(report_path, rows)
    write(check_path, [r for r in rows if r[10] == "check"])

    if show_unknown:
        unknown = collections.Counter(
            (r[4], r[5]) for r in rows if r[7] == "unknown")
        for k, n in unknown.most_common(80):
            print(f"{n:5d}  {k[0]} {k[1]}", file=sys.stderr)

    total = sum(v for k, v in counts.items() if k[0] == "*")
    print(f"leismo: {total} le/les occurrences, "
          f"{len(rows)} reported, "
          f"{len({(r[0], r[1]) for r in rows})} records, "
          f"{skipped} records skipped"
          + ("" if apply else " (dry run)"), file=sys.stderr)
    for klass in ("dative", "trans", "ambig", "unknown"):
        n = counts[("*", klass, "*")]
        print(f"  {n:6d}  {klass}", file=sys.stderr)
    conf = collections.Counter(r[10] for r in rows)
    for confidence, n in conf.most_common():
        print(f"  {n:6d}  {confidence}", file=sys.stderr)
    per_type: collections.Counter[tuple[str, str]] = collections.Counter()
    for (t, klass, _), n in counts.items():
        if t != "*" and klass in ("trans", "ambig"):
            per_type[(t, klass)] += n
    for (t, klass), n in sorted(per_type.items(), key=lambda x: -x[1]):
        print(f"  {n:6d}  {t} {klass}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
