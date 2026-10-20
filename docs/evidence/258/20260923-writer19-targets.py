"""Writer 19 (T8): the chosen Spanish for each twin-drift group.

Keys are the group numbers of scratch/20260923-writer19-twins0.tsv (the
twin_drift.py list at the start of the run, 121 groups).
"""

from __future__ import annotations

DREAM = "Siento como si acabara de despertar de un sueño... un sueño terrible de la Sexta Casa."

THREADS_ALL = ("Con esto has devuelto a la Morag Tong todos los Hilos de la Tejedora de "
               "Telarañas. Mephala te bendecirá con su destreza.")

ULENI_TAIL = (" Me llevó ante el magistrado cuando llegué aquí, por no tener los papeles de "
              "hospitalidad. Y esta es mi venganza. Pero, ya que eres {who}, si tú me lo pides, "
              "le pondré fin a la aparición del Portal. Ve y díselo a Angaredhel. ¿Y me harías el "
              "favor de darle estos \"Papeles antifantasmas\" como muestra de mi... \"afecto\" por él?")
ULENI_HEAD = ("Conque, ¿sospechas que estoy detrás de la aparición del Portal? ¡Ja, ja, ja! "
              "Angaredhel se lo está tomando muy a pecho, ¿eh?")

TARGETS: dict[int, str] = {
    1: "No. Addhiranirr no habla de esto contigo porque Addhiranirr está muy enojada contigo.",
    2: ("El contrabando es un gran negocio. El Imperio dice que no podemos comerciar con skooma, "
        "azúcar lunar, ébano, artefactos dwemer, armas y armaduras dunmer exóticas y esclavos. Así "
        "que los contrabandistas comercian con estas cosas. Los contrabandistas también hacen "
        "contrabando de greef, shein y sujamma para evitar los impuestos imperiales. Y ahora la "
        "Sexta Casa contrata contrabandistas, aunque Addhiranirr no puede decir qué contrabandean."),
    3: ("Entonces. ¿Eres tú a quien Addhiranirr debe darle las gracias por haberse deshecho del "
        "fastidioso agente del Censo e Impuestos? En efecto, Addhiranirr está muy contenta de "
        "verte, y muy feliz de contarle a un amigo de mi buen amigo Caius todo sobre el culto de la "
        "Sexta Casa. Y Addhiranirr no sabe nada del Nerevarine, pero Addhiranirr también está feliz "
        "de decírtelo, si eso hace feliz a Caius. Pregunta lo que quieras, amigo %PCName."),
    4: ("Sí. ¿Entonces quieres que Addhiranirr te hable sobre el Nerevarine? ¿O sobre el culto de "
        "la Sexta Casa? ¿O sobre el Gremio de Ladrones? ¿O de otra cosa?"),
    5: "Te echaron del Gremio, %PCName. Más te vale expiar tus culpas, o nadie va a hablar contigo.",
    6: ("Ajira oye que te expulsaron. A Ajira le encargaron decirte que debes expiar tus culpas con "
        "el archimago, pero Ajira te dice que los magos de aquí tienen mucho que hacer y muchas "
        "cosas en la cabeza. Pronto Ranis Athrys olvidará que te expulsaron y entonces Ajira podrá "
        "hablar contigo otra vez."),
    7: DREAM,
    8: "¡Aléjalos de mí, aléjalos de mí! ¡Qué cosas tan horribles!",
    9: DREAM,
    10: ("Sí, ya puedo traducir estos libros. El primero es la refutación que hizo Bthuand Mzahnch "
         "de una teoría muy extendida en tiempos de Nerevar. Unos cuantos dwemer creían que usar el "
         "poder del Corazón de Lorkhan era un riesgo injustificable. \"El huevo del tiempo\" recoge "
         "los argumentos de Bthuand contra esa idea, y muchos de ellos son bastante convincentes. El "
         "otro libro, \"Metafísica Divina\", explica cómo los dwemer intentaron crear un dios nuevo, "
         "Anumidium, con las herramientas de Kagrenac y los tonos sagrados sobre el corazón de "
         "Lorkhan."),
    11: ("[Te mira pensativa.] Creo que hablas en serio. No sé si creer que hayas matado a un dios "
         "viviente... aunque sí creo que TÚ lo crees. Dudo que puedas demostrarlo. Y dudo que los "
         "sacerdotes lo creyeran... o que lo admitieran, aunque fuera verdad. No le digas nada de "
         "esto a nadie. O... supongo que puedes contárselo a quien quieras. ¿Quién te creería? "
         "Fascinante. Sencillamente fascinante. Tantas posibilidades..."),
    12: "Yo... yo me encargo de los suministros. Tú solo mantén la distancia, ¿de acuerdo?",
    13: "De acuerdo. Pero si cambias de opinión, ven a hablar conmigo.",
    14: "Ya estoy ocupado con un trabajo para ti. Ten un poco de paciencia.",
    15: "Vaya, esto promete.",
    16: ("Bien. Si decidimos denunciar este asunto ante las autoridades, les pasaré esta "
         "información a los guardias."),
    17: ("Es una lástima. En ese caso, lo siento, pero no puedo hacer efectivo mi generoso "
         "donativo para el culto imperial."),
    18: "¿Qué pasa, %PCRank?",
    19: "Sin mí, todo se desmorona.",
    20: ("Sí, bueno. En ausencia de Carnius, supongo que podría encargarme yo del papeleo "
         "correspondiente. ¿Quieres canjear tu certificado ahora?"),
    21: ("¿Tienes asuntos de la compañía que tratar? Por favor, pasa y habla con Carnius. Si no, "
         "date media vuelta y sal por la misma puerta por la que entraste."),
    22: ("¿Encontraste alguna estatua de ceniza a bordo del barco, bomboncito? Sabía que Velfred "
         "era contrabandista, pero no tenía idea de que anduviera metido en... cosas más oscuras. "
         "Un consejo, dulzura: evita esas estatuas de ceniza. Pueden ser peligrosas y valen poco."),
    23: ("Has quebrantado las reglas de la Casa Hlaalu, dulzura. Se me saltan las lágrimas cuando "
         "pienso en tu deslealtad. Quizá puedas expiar tus culpas y arreglarlo todo."),
    24: DREAM,
    25: "Has matado a alguien muy querido para mí. No vivirás para lamentar este error.",
    26: DREAM,
    27: "Gracias otra vez. Les contaré a todos los que conozco cómo me salvaste la vida.",
    28: DREAM,
    29: DREAM,
    30: "Te han expulsado. No puedo tratar negocios contigo hasta que logres expiar tus culpas.",
    31: ("¿Sigues siendo miembro del gremio? En cuanto Trebonius dé la autorización, podremos "
         "volver a discutir los asuntos del gremio."),
    32: ("¿Te expulsaron? ¿O ya lo aclaraste? Deberías expiar tus culpas con el maestro del "
         "Gremio Trebonius, solo por si acaso."),
    33: ("Te han expulsado, %PCName. Si quieres expiar tus culpas, deberías hablar con el maestro "
         "del Gremio Trebonius."),
    34: DREAM,
    35: "Si no devuelves este Hilo, ¿cómo voy a saber de qué lado está tu verdadera lealtad?",
    36: ("Hace muchos años, Manos Negras Mephala hizo un trato con Sanguine a cambio de veintisiete "
         "símbolos que pudiera entregar a sus devotos seguidores. La Hermandad Oscura nos robó esos "
         "símbolos, pero Mephala ha dispuesto que regresen aquí, a Vvardenfell, uno por uno. Quiero "
         "que me traigas uno de ellos, el cinto de ligereza sanguínea."),
    37: "Conque no crees de verdad en nuestra causa. No lo olvidaré.",
    38: "Entonces, en el fondo, nuestra causa te tiene sin cuidado.",
    39: "Así, uno a uno, los Hilos de Mephala vuelven a nosotros.",
    # 40 kept: English "With this Belt" is said for the Belt of Sanguine Sure
    # Flight and for the Shoes of Sanguine Stalking; the Spanish names each item.
    41: THREADS_ALL,
    42: ("Te expulsaron de la Morag Tong... Pero veo que llevas uno de los Hilos de la Tejedora de "
         "Telarañas. ¿Vas a devolver este Hilo?"),
    43: DREAM,
    44: ("Helaviane Desele le debe 200 septims a uno de nuestros clientes. Entrégame la deuda "
         "monetaria de Desele."),
    45: "Te expulsaron, %PCName. Tendrás que expiar tus culpas.",
    46: ("Nada por ahora, %PCName. Vuelve en unos días, cuando terminen las obras en el puesto "
         "avanzado del mercader."),
    47: ("Está bien, %PCName. Ahora tú y yo vamos a viajar juntos. Cuando lleguemos a la yurta del "
         "ashkhan en el campamento Zainab, hablaremos más de mi nuevo prometido."),
    48: "Te pedí que investigaras por qué anda la moral por los suelos en el fuerte. ¿Has averiguado algo?",
    49: "¿Sí? ¿Qué puedo hacer por ti? Soy el capitán Falx Carius, comandante del Fuerte Frostmoth.",
    50: ("[Desconcertado.] Eres extranjero. Muchos extranjeros no logran entender a nuestros "
         "dioses vivientes. ¿Hablas en sentido figurado? ¿En metáforas? ¿De alguna... manera "
         "poética? ¿Eres seguidor de algún culto occidental extraño? Te pido disculpas... pero lo "
         "que dices no tiene ningún sentido."),
    51: "Me iré pronto. Te lo prometo.",
    52: ("Habasi no tiene trabajos para ti. Prueba con Aengoth el Joyero en Ald'ruhn o con Helende "
         "la Grande en Sadrith Mora."),
    53: "Habasi ha oído que rompiste nuestro acuerdo. Ahora Habasi no quiere hablar contigo.",
    54: "¿Qué?",
    55: "Mira, ya dije que me voy. Déjame en paz, ¿quieres?",
    56: "Gracias, %PCName. Te seguiré hasta los Libros raros de Jobasha, y allí seguiremos hablando.",
    57: ("Esto, junto con la palabra de un miembro de las Legiones, debería bastar para condenarlo. "
         "Te avisaré cuando lo atrapemos."),
    58: ("Muy bien, %PCName. Felicidades. Y quizá esto te sirva en tu trabajo. Cuando estés "
         "preparado para tu siguiente misión de asistente, vuelve a hablar conmigo."),
    59: ("Tienes que tomarte un día entero para decidir si tus talentos y tu temperamento sirven "
         "para recaudar fondos. Después, cuando tengas claro que quieres comprometerte del todo con "
         "nosotros, ven a pedirme otra misión de asistente."),
    60: ("J'Dhannar leerá este libro que le diste. Gracias otra vez. Y dale las gracias a Ahnassi, "
         "y dile... adiós."),
    61: ("Un acólito llamado Linus Iulus desapareció hace algunos años. La última vez que lo vieron "
         "salía de Suran a pie, rumbo al este, hacia la Bahía Zafirbel. Hace poco nuestro oráculo, "
         "Lalatia Varian, tuvo la visión de un bastón de plata de la deshonra, y Linus Iulus tenía "
         "uno de esos bastones. Aquí tienes un anillo de Detectar encantamiento y 100 de oro para "
         "gastos. Ve al Monte Kand. Busca allí un bastón de plata de la deshonra, recupéralo y "
         "tráemelo, junto con cualquier otro efecto personal de Linus Iulus que encuentres."),
    62: ("Hmm. El que abandona nunca prospera, %PCName. Así no vas a ganarte el favor del culto. "
         "No vuelvas a buscar misiones hasta dentro de un día, por lo menos. Pon en orden tus "
         "prioridades antes de volver a pedirme una misión de sargento de santuario."),
    63: ("Te dije que no volvieras hasta pasado un día entero. Y que quede claro: si te doy otra "
         "misión de sargento de santuario, más te vale tomarte tus compromisos más en serio."),
    64: ("[Te mira con recelo.] En boca de cualquier otro, semejante afirmación sería un "
         "disparate. ¿Y no tienes manera de demostrarlo? Apenas sé qué pensar. Si es cierto, ni me "
         "imagino las consecuencias sociales y políticas que traería. Pero dudo que los dunmer te "
         "tuvieran mucho aprecio si esto se supiera. Mi consejo es que guardes silencio sobre esto. "
         "Yo desde luego pienso hacerlo. No he oído absolutamente nada de tu boca sobre este asunto. "
         "Y no hemos hablado. ¿Entendido?"),
    65: "Saludos, Blodskaal. Tú y yo tenemos que hablar del Ristaag.",
    66: DREAM,
    67: "Te expulsaron y no tengo por qué hablar contigo de ningún contrato.",
    68: "¡Ahí estás, %PCName! ¡Tengo que darte las gracias por ayudarme a encontrar a Fons Beren!",
    69: "¡Ahí estás, %PCName! ¡Tengo que darte las gracias por ayudarme a encontrar a Goval Ralen!",
    70: "¡Ahí estás, %PCName! ¡Tengo que darte las gracias por ayudarme a encontrar a Sunel Hlas!",
    71: DREAM,
    72: DREAM,
    73: "Te han expulsado de la Casa Redoran. Ve a expiar tus culpas y quizá podamos volver a hablar.",
    74: ("Como has matado a uno de los líderes de las tribus ashlander, no hay ninguna posibilidad "
         "de que te consideren el Nerevarine de la profecía. Si hubiera sido parte de las disputas "
         "tradicionales por el liderazgo tribal, no habría sido deshonroso. Pero mataste a un líder "
         "tribal por tu propio interés, no por el bien de la tribu, y los ashlanders no aceptarán a "
         "un asesino tan vil como su Nerevarine."),
    75: ("Las cuatro tribus de Vvardenfell te han nombrado Nerevarine. Has cumplido esa parte de "
         "la profecía. Urshilaku, Ahemmusa, Zainab y Erabenimsun: todas te han nombrado Nerevarine. "
         "Has cumplido la Quinta Prueba de las Siete Visiones."),
    76: ("Creo que no. Te han expulsado. Hasta que logres expiar tus culpas, no tengo por qué "
         "tratar negocios contigo."),
    77: "Fui esclava, pero me escapé. Estoy escondida aquí. Por favor, no se lo digas a nadie.",
    78: ("¿Convenciste a Llarar Bereloth de unirse a nosotros? ¿Tienes las cuotas del gremio que "
         "debe Manwe?"),
    79: ("No me han dicho que hayas vuelto a estar en buena posición. Si sigues con ese "
         "comportamiento, me veré obligada a presentar una queja formal ante el archimago "
         "Trebonius."),
    80: ("Te han expulsado. No puedo decir que me sorprenda. Aquí en Vvardenfell son muy pocos los "
         "que se entregan de verdad a nuestra causa."),
    81: "Te expulsaron hace tiempo. No esperes que te ayude ahora.",
    82: DREAM,
    83: DREAM,
    84: "No tengo nada que decir. Mi tiempo se acabó.",
    85: "Ya conoces mi crimen. Sigue con tu trabajo.",
    86: ("Tú eres quien va a investigar un crimen del que acusan a mi marido. ¿En qué puedo "
         "ayudarte?"),
    87: "¡Rápido, rápido! ¡Último barco a Solstheim! Hasta el siguiente. Ja, ja, ja.",
    88: "Lo siento, pero no te alcanza el oro para comprar mis excelentes esclavos.",
    89: ("Todavía no he recibido noticias del archimago Trebonius en Vivec. Hasta entonces, debo "
         "considerarte expulsado."),
    90: ("Lo último que supe es que sigues expulsado del Gremio de Magos. Ten paciencia: aquí en "
         "Vvardenfell el Gremio no se apresura."),
    91: ("Estoy decepcionado contigo, %PCName. Te han atrapado demasiadas veces. Modérate un poco, "
         "salda tus deudas y luego vuelve a verme."),
    92: ("Estoy muy decepcionado contigo, %PCName. Rompiste nuestras reglas y no puedo tener en la "
         "Bal Molagmer a alguien con tu reputación. Ve a expiar tus culpas y quizá podamos volver "
         "a hablar."),
    93: "Ahora sabes tan bien como yo lo que debe hacer la Bal Molagmer. Confiaré en tu criterio.",
    94: ("Tráeme cinco unidades de jalea de scrib para pociones de curar veneno y curar plaga. La "
         "fuente de scribs más cercana y segura es la Mina de Huevos Shulk, al suroeste de Balmora, "
         "en la ribera oeste del Ouadi Oadi, cerca de un puente colgante. El obrero kwama no es "
         "agresivo, pero el guerrero kwama y el explorador kwama son otra historia. Ten cuidado con "
         "ellos. Te enseñaré el hechizo Detectar criatura para ayudarte a cazar scribs."),
    95: ("Es de sabios conocer los propios límites. Pero estamos decepcionados. Solo se nos "
         "conceden unas cuantas ocasiones para demostrar nuestra fe, y cada fracaso nos "
         "empequeñece. Tómate un tiempo para reflexionar sobre tus defectos e intenta enmendarlos "
         "antes de volver a pedirnos otra misión de sanador seglar."),
    96: ("Debes tomarte un tiempo para reflexionar sobre tus defectos e intentar enmendarlos antes "
         "de venir a pedirme otra misión de sanador seglar."),
    97: ("He oído que afirmas ser el Encarnado. No sé qué hay de verdad en ello, pero por ahora no "
         "te asignaré tareas."),
    98: ("¡Hola, buena señora! ¿Ves a Dilborn? ¡Dilborn mi amigo! Dilborn irse hace tres días, y "
         "Thrud triste."),
    99: ("¡Hola, buen señor! ¿Ves a Dilborn? ¡Dilborn mi amigo! Dilborn irse hace tres días, y "
         "Thrud triste."),
    100: ("¿Dices que YA te encargaste de Forven Berano, Hloggar el Sangriento y Bedal Alen? Hmm. "
          "Bueno, entonces... hay que felicitarte. Es costumbre pagar al verdugo por sus "
          "servicios. Aquí tienes 3000 de oro, con nuestro agradecimiento. Y ahora me gustaría que "
          "me ayudaras a encontrar al escritor anónimo de \"La lengua común\"."),
    101: ("Que hayas matado a un miembro de mi Guardia Real es un asunto que debe resolverse según "
          "la ley. Pero al margen de la ley, me niego a tener nada más que ver contigo."),
    102: ("Un escudo estupendo y, según tengo entendido, muy resistente a la magicka. ¿Podemos "
          "añadirlo a nuestra colección? Puedo ofrecerte 30 000 de oro a cambio."),
    103: ("Ahh... la Piel de Hircine. ¡Qué joya! ¿Te desprenderías de ella? Puedo ofrecerte "
          "30 000 de oro por ella."),
    104: ("No he impreso mentiras sobre el rey Helseth en \"La lengua común\". Solo he impreso la "
          "verdad. Y pienso seguir imprimiendo la verdad en \"La lengua común\", a menos que creas "
          "que puedes impedírmelo."),
    105: ("Oh, ser bondadoso y magno, de la Plantación Dren escapé hace poco. Muy crueles fueron "
          "conmigo allí. Por favor, gran amigo, ¿no quieres ayudarme? He oído que hay un lugar "
          "cerca de aquí que ayuda a los de mi condición, oh ser magno y bondadoso. Te lo ruego."),
    106: ("Oh, gracias, gracias. Eres demasiado amable con Tul. No como los guardias de la "
          "Plantación Dren, ni como el cruel, cruel Orvas Dren, el poderoso amo de allí. Y los "
          "malvados hermanos Ienith, tan crueles, tan crueles. Gracias por ayudarme a escapar de "
          "ellos."),
    107: ("Conque, %PCRank %PCName, ¿sospechas que estoy detrás de la aparición del Portal? ¡Ja, "
          "ja, ja! Angaredhel se lo está tomando muy a pecho, ¿eh?"
          + ULENI_TAIL.format(who="miembro del Gremio igual que yo")),
    108: ULENI_HEAD + ULENI_TAIL.format(who="miembro del Gremio de Luchadores"),
    109: ULENI_HEAD + ULENI_TAIL.format(who="miembro del Culto Imperial"),
    110: ULENI_HEAD + ULENI_TAIL.format(who="miembro de la Legión Imperial"),
    111: ("Conque, ¿sospechas que estoy detrás de la aparición del Portal? ¡Ja, ja, ja! Ese "
          "estirado de Angaredhel se lo está tomando muy a pecho, ¿eh? Ese payaso hizo que me "
          "llevaran ante el magistrado cuando llegué aquí, por no tener los papeles de "
          "hospitalidad. Pero supongo que tienes razón. La broma ya va perdiendo la gracia. Y no "
          "quiero que nadie salga lastimado. Ve y dile a Angaredhel que la aparición del Portal se "
          "acabará. Pero hazme un favor, ¿quieres? ¿Le das de mi parte estos \"Papeles "
          "antifantasmas\"?"),
    112: ("¿Nuevas teorías, dices? Déjame ver el libro del que hablas. Hmmm... ¿Podría ser? ¿Es "
          "posible que la entrada a Sovngarde haya estado frente a mí todo este tiempo? ¡Ahora todo "
          "encaja! ¡%PCName, lo lograste! ¡Encontraste el camino a Sovngarde! ¡Solo me falta morir "
          "con valor en combate! Pero ¿cómo?... ¡Ya sé! ¡Tú, %PCName! ¡Tienes que ayudarme! ¡Debes "
          "derrotarme en combate armado y enviar mi alma a Sovngarde! Dime, ¿me honrarás con un "
          "combate a muerte?"),
    113: ("Ah. Ya veo. Creí percibir honor en ti, %PCName. Por eso te ofrecí esta oportunidad de "
          "gloria. Tal vez me equivoqué contigo... Si cambias de parecer, vuelve conmigo y "
          "lucharemos con valor hasta la muerte. Y no te preocupes: no pienso tenderte una "
          "emboscada. Para entrar en Sovngarde debo morir combatiendo con valor. No me rebajaré a "
          "la cobardía y el engaño, como hizo Grimkell. Ahora déjame, %PCName. Tengo mucho que "
          "pensar."),
    114: ("Ah... hola. ¿Ya nos conocíamos? Soy Urvel Dulni, iniciado desde hace poco aquí en el "
          "Templo."),
    115: ("¿Eres tú el que afirma ser el Nerevarine? Deberías hablar con el archicanónigo Saryoni. "
          "Mientras no se acallen estos rumores, no puedo darte tareas."),
    # 116 kept apart: Morrowind copy "...consideraré tu ascenso." (links Advancement = Ascenso),
    # Tribunal copy "...consideraré subirte de rango." ("ascenso" is a stray there).
    116: "Cuando concluyan nuestros asuntos, consideraré tu ascenso.",
    117: ("Ya encontraste mujeres dispuestas a mudarse aquí, al Feudo Indarys. Se lo diré a los "
          "demás."),
    118: DREAM,
    119: ("Soy Vistha-Kai, alcaide del Corprusarium. Estoy aquí para advertirte: no hagas daño a "
          "los reclusos. Si vienes a saquear la mazmorra, debes resistir sus ataques y arriesgarte "
          "conmigo, su alcaide y protector."),
    120: DREAM,
    121: ("¿Conque Lord Irarak? ¡Ja! Bueno, hiciste bien en destruir a ese necio. Como prometí, te "
          "permitiré el acceso a los servicios aquí en Druscashti. No abuses de mi hospitalidad."),
}
