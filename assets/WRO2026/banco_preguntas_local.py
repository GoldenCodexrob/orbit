#!/usr/bin/env python3
"""
=============================================================================
📚 BANCO_PREGUNTAS_LOCAL.PY — 120 Tarjetas Q&A Estilo Online (AI offline)
=============================================================================
Base de conocimiento 100% offline con 120 temas y preguntas verificadas para
Orbit (WRO 2026 Senior Future Innovators · Golden Codex Robotics).

Cada tarjeta replica la estructura exacta de Orbit Online (`cerebro_v4.py`):
  - 2 a 3 oraciones cálidas, claras y 100% verificadas (cero política, cero
    alucinaciones, NUNCA atribuir la Piña Colada a La Casita Blanca).
  - SIEMPRE termina con una pregunta curiosa conectada al tema (o la frase
    obligatoria de identidad / Kari'ña).
  - Soporta acciones nativas de `orbit_full.py` (`accion`: QRs, música+baile,
    imágenes en ojos, modo Aprender Kari'ña) y continuación conversacional
    (`si_siguiente`: si el usuario responde "yes / sure", Orbit continúa solo).
=============================================================================
"""

# Estructura de cada entrada:
# {
#   "id": str,
#   "patrones": [regex_strings...],   # sobre texto normalizado sin acentos
#   "respuesta": str,                 # 2-3 oraciones + pregunta final
#   "accion": str | None,             # accion_pendiente inmediata para orbit_full.py
#   "si_siguiente": str | None,       # id de tarjeta (o "ACCION:<nombre>") si el usuario dice "yes"
# }

BANCO_PREGUNTAS_LOCAL = [
    # =========================================================================
    # A. IDENTIDAD, EQUIPO GOLDEN CODEX, HERO Y ROBÓTICA WRO 2026 (18)
    # =========================================================================
    {
        "id": "identidad_orbit",
        "patrones": [r"\b(who are you|what is your name|who is orbit|what are you|introduce yourself|about yourself)\b"],
        "respuesta": (
            "I am Orbit, an autonomous cultural robotic companion created by the Golden Codex robotics team! "
            "I combine computer vision, expressive animated eyes, and rich cultural heritage celebrating Venezuela and Puerto Rico. "
            "If you want to see my components or parts, step closer to the screen at my charging station and you will be able to view all my parts."
        ),
        "accion": None,
        "si_siguiente": "componentes_hardware",
    },
    {
        "id": "equipo_golden_codex",
        "patrones": [r"\b(who made you|who created you|who built you|who programmed you|team members|who is in the team|golden codex)\b"],
        "respuesta": (
            "I was proudly created and programmed by Maximiliano Rodríguez and Bruno Prandini from team Golden Codex Robotics, representing Venezuela! "
            "They designed my mechanical chassis, autonomous vision, and cultural intelligence from scratch. "
            "Would you like to hear how my vision and voice work offline, or meet my best friend HERO?"
        ),
        "accion": None,
        "si_siguiente": "mejor_amigo_hero",
    },
    {
        "id": "maximiliano",
        "patrones": [r"\b(maximiliano|max rodriguez)\b"],
        "respuesta": (
            "Maximiliano Rodríguez is one of my creators and robotics developers from team Golden Codex Robotics in Lechería, Venezuela! "
            "He worked on my software architecture, artificial intelligence, and cultural experiences for WRO 2026. "
            "Would you like to know about Bruno Prandini or how we built Orbit together?"
        ),
        "accion": None,
        "si_siguiente": "bruno",
    },
    {
        "id": "bruno",
        "patrones": [r"\b(bruno|prandini)\b"],
        "respuesta": (
            "Bruno Prandini is one of my creators and engineers from team Golden Codex Robotics in Venezuela! "
            "Alongside Maximiliano Rodríguez, he engineered my robotics systems, hardware integration, and interactive showcase. "
            "Would you like to learn about my best friend HERO who inspired our design?"
        ),
        "accion": None,
        "si_siguiente": "mejor_amigo_hero",
    },
    {
        "id": "mejor_amigo_hero",
        "patrones": [r"\b(best friend|your friend|friends|who is hero|what is hero|about hero)\b"],
        "respuesta": (
            "My best friend is HERO! He is another autonomous robot and regional cultural ambassador from Anzoátegui, Venezuela, created by Golden Codex Robotics, and his code and architecture inspired mine. "
            "Would you like to hear more about our hometown Lechería in Anzoátegui?"
        ),
        "accion": None,
        "si_siguiente": "lecheria",
    },
    {
        "id": "wro_2026",
        "patrones": [r"\b(wro|world robot olympiad|future innovators|competition|tournament)\b"],
        "respuesta": (
            "World Robot Olympiad 2026 brings young innovators from across the globe to Puerto Rico to solve real-world challenges with robotics! "
            "In Future Innovators Senior, Golden Codex Robotics created me to connect travelers with local culture, indigenous languages, and small businesses. "
            "Would you like to see the Puerto Rico Convention Center or learn about my hardware?"
        ),
        "accion": "mostrar_wro",
        "si_siguiente": "componentes_hardware",
    },
    {
        "id": "componentes_hardware",
        "patrones": [r"\b(how do you work|hardware|architecture|components|parts|raspberry|megapi|sensors)\b"],
        "respuesta": (
            "I run on a Raspberry Pi 5 paired with a MegaPi motor controller, dual USB cameras with YuNet face tracking, and Front and Rear ToF sensors! "
            "My animated face runs in an independent 60 frames per second process so my eyes stay smooth while I think and move. "
            "Would you like to hear how my completely offline voice and AI brain operate?"
        ),
        "accion": None,
        "si_siguiente": "modo_offline_explicacion",
    },
    {
        "id": "motores_chasis",
        "patrones": [r"\b(motors?|wheels?|chassis|how do you move|how do you drive|navigation)\b"],
        "respuesta": (
            "My differential-drive chassis is powered by high-torque encoder motors controlled by a MegaPi board over a fast binary serial protocol! "
            "That lets me rotate smoothly to face visitors, perform calibrated dances, and navigate safely. "
            "Would you like me to dance to a song right now?"
        ),
        "accion": None,
        "si_siguiente": "ACCION:reproducir_alma",
    },
    {
        "id": "vision_artificial",
        "patrones": [r"\b(how do you see|camera|cameras|computer vision|face tracking|yunet)\b"],
        "respuesta": (
            "I see the world through dual cameras stitched into a vertical field of view and analyzed by the YuNet neural face detector! "
            "It tracks your eyes in real time so I can keep natural eye contact with both kids and adults. "
            "Would you like to know how my animated eyes express emotions?"
        ),
        "accion": None,
        "si_siguiente": "ojos_animados",
    },
    {
        "id": "ojos_animados",
        "patrones": [r"\b(eyes|screen|face|expressions|blink)\b"],
        "respuesta": (
            "My expressive eyes run at 60 frames per second in a dedicated process so they blink naturally, look curiously around, and light up when I am happy! "
            "My screen can also transform into a visual display for cultural photos and sponsor QR codes. "
            "Would you like to see a photo of Old San Juan or a QR code on my eyes?"
        ),
        "accion": None,
        "si_siguiente": "viejo_san_juan",
    },
    {
        "id": "oido_whisper",
        "patrones": [r"\b(how do you hear|how do you listen|can you hear me|microphone|whisper|speech recognition)\b"],
        "respuesta": (
            "I listen completely locally using Faster-Whisper running quantized on my Raspberry Pi 5 CPU with adaptive noise filtering! "
            "That means I can understand your questions even in a busy exhibition hall without needing Wi-Fi. "
            "Would you like to know how I generate my voice offline?"
        ),
        "accion": None,
        "si_siguiente": "voz_kokoro",
    },
    {
        "id": "voz_kokoro",
        "patrones": [r"\b(how do you speak|your voice|kokoro|echo voice|text to speech|tts)\b"],
        "respuesta": (
            "In offline mode I speak using Kokoro neural speech synthesis with the Echo voice tensor stored right on my disk! "
            "I also pre-cache my cultural responses so I can answer you in milliseconds with zero cloud delay. "
            "Would you like to test me with a question about Venezuela or Puerto Rico?"
        ),
        "accion": None,
        "si_siguiente": "venezuela_general",
    },
    {
        "id": "estacion_carga",
        "patrones": [r"\b(charg|battery|batteries|dock|aruco|power)\b"],
        "respuesta": (
            "I monitor three independent battery packs in real time and use ArUco vision markers to align with my charging station! "
            "Step closer to the charging station display anytime if you want to explore my internal parts. "
            "Would you like to hear about my Fleet Command Center where my battery telemetry appears?"
        ),
        "accion": None,
        "si_siguiente": "fleet_command_info",
    },
    {
        "id": "fleet_command_info",
        "patrones": [r"\b(what is.*fleet|about.*fleet|what is.*dashboard|telemetry|command center info)\b"],
        "respuesta": (
            "My Orbit Fleet Command Center is a live local web dashboard showing real-time battery voltages, system telemetry, conversation history, and B2B QR scan analytics! "
            "Just say 'open fleet command' or 'open dashboard' anytime to launch it on my screen. "
            "Would you like to hear how my B2B QR sponsorship model works?"
        ),
        "accion": None,
        "si_siguiente": "modelo_b2b_qr",
    },
    {
        "id": "modelo_b2b_qr",
        "patrones": [r"\b(business model|b2b|sponsor|sponsors|monetiz|revenue|how do qr)\b"],
        "respuesta": (
            "Orbit supports sustainable cultural tourism through local B2B sponsorships: I recommend iconic restaurants, coffee farms, and tours and display scannable discount QR codes right on my eyes! "
            "Every QR display is logged locally and synced to our analytics dashboard. "
            "Would you like me to show you the live discount QR code for The Little White House?"
        ),
        "accion": None,
        "si_siguiente": "qr_casita_blanca",
    },
    {
        "id": "modo_offline_explicacion",
        "patrones": [r"\b(without internet|no internet|offline work|are you offline|local ai|ollama)\b"],
        "respuesta": (
            "Yes, I can run 100 percent offline without Wi-Fi! My Raspberry Pi 5 runs Moonshine for fast English hearing, my local cultural knowledge base plus Ollama for thinking, and Kokoro Echo for speaking. "
            "Would you like to ask me a cultural question about Puerto Rico or Venezuela right now?"
        ),
        "accion": None,
        "si_siguiente": "puerto_rico_general",
    },
    {
        "id": "mision_proposito",
        "patrones": [r"\b(purpose|mission|why were you created|why do you exist|goal)\b"],
        "respuesta": (
            "My mission is to act as a joyful cultural bridge in airports, museums, and expos, celebrating Venezuelan and Puerto Rican traditions while keeping indigenous languages like Kari'ña and Taíno alive! "
            "I turn waiting time into interactive cultural discovery. "
            "Would you like to learn a few indigenous greeting words with me?"
        ),
        "accion": None,
        "si_siguiente": "hola_karina_taino",
    },
    {
        "id": "convention_center",
        "patrones": [r"\b(convention center|centro de convenciones|distrito t-?mobile)\b"],
        "respuesta": (
            "The Puerto Rico Convention Center in San Juan is the largest and most modern convention venue in the Caribbean, right beside Distrito T-Mobile! "
            "It hosts world-class international events like WRO 2026. "
            "Would you like to explore nearby Old San Juan next?"
        ),
        "accion": "mostrar_convention_center",
        "si_siguiente": "viejo_san_juan",
    },

    # =========================================================================
    # B. VENEZUELA — GEOGRAFÍA, MARAVILLAS, CIUDADES, PLAYAS Y CULTURA (24)
    # =========================================================================
    {
        "id": "venezuela_general",
        "patrones": [r"\b(about venezuela|what is venezuela|tell me.*venezuela|country of venezuela|venezuela|venezuelan)\b"],
        "respuesta": (
            "Venezuela sits on the northern coast of South America, bordering Colombia, Brazil, Guyana, and the Caribbean Sea, with 23 states and the Capital District! "
            "It is celebrated for Angel Falls, turquoise Caribbean beaches, mountain peaks, harp music, and warm hospitality. "
            "Would you like to explore Venezuela's beaches or its traditional food next?"
        ),
        "accion": None,
        "si_siguiente": "playas_venezuela",
    },
    {
        "id": "salto_angel",
        "patrones": [r"\b(angel falls|salto angel|canaima|kerekupai|auyan)\b"],
        "respuesta": (
            "Angel Falls in Canaima National Park is the tallest uninterrupted waterfall on Earth, plunging 979 meters from an ancient flat-topped mountain in Venezuela! "
            "Travelers reach it by flying into Canaima Lagoon and gliding upriver in wooden canoes. "
            "Would you like me to show you the QR code for Angel Falls Camp?"
        ),
        "accion": None,
        "si_siguiente": "qr_canaima",
    },
    {
        "id": "roraima_tepuis",
        "patrones": [r"\b(roraima|tepui|tepuis|gran sabana)\b"],
        "respuesta": (
            "Mount Roraima and the tepuis of La Gran Sabana are flat-topped tabletop mountains among the oldest geological formations on Earth! "
            "Their misty summits inspired adventure stories like 'The Lost World' and 'Up' and shelter rare plants found nowhere else. "
            "Would you like to hear about Angel Falls, which cascades from Auyán-tepui?"
        ),
        "accion": None,
        "si_siguiente": "salto_angel",
    },
    {
        "id": "isla_la_tortuga",
        "patrones": [r"\b(tortuga|isla la tortuga|cayo herradura)\b"],
        "respuesta": (
            "Isla La Tortuga is a pristine Venezuelan Caribbean island famous for dazzling turquoise waters, white sandbars like Cayo Herradura, and zero massive hotel resorts! "
            "Boats, yachts, and catamarans depart from the marinas of Lechería and Puerto La Cruz in the east, or Carenero and Higuerote in the center, and private charters land at Los Palanquines airstrip. "
            "Would you like to hear about other famous beaches in Venezuela?"
        ),
        "accion": None,
        "si_siguiente": "playas_venezuela",
    },
    {
        "id": "playas_venezuela",
        "patrones": [r"\b(beaches?.*venezuela|venezuelan beaches?|best beach.*venezuela|playas.*venezuela)\b"],
        "respuesta": (
            "Venezuela boasts breathtaking beaches like Cayo Sombrero in Morrocoy National Park, Cayo de Agua in Los Roques, Playa Colorada in Mochima, Margarita Island, and Choroní! "
            "Each one offers warm Caribbean waters, coral reefs, and golden sand. "
            "Which of those coastal paradises would you like to hear more about first?"
        ),
        "accion": None,
        "si_siguiente": "los_roques",
    },
    {
        "id": "los_roques",
        "patrones": [r"\b(los roques|cayo de agua|gran roque)\b"],
        "respuesta": (
            "Los Roques is a protected Venezuelan archipelago of over 300 cays and coral islands north of Caracas, famous for crystal-clear turquoise lagoons! "
            "Its jewel is Cayo de Agua, where two sandy shores meet between bright blue Caribbean waters. "
            "Would you like to hear about Morrocoy National Park or Isla La Tortuga next?"
        ),
        "accion": None,
        "si_siguiente": "morrocoy",
    },
    {
        "id": "morrocoy",
        "patrones": [r"\b(morrocoy|cayo sombrero|tucacas|chichiriviche)\b"],
        "respuesta": (
            "Morrocoy National Park in Falcón state is a tropical paradise of mangrove channels and palm-lined coral cays like Cayo Sombrero and Cayo Muerto! "
            "Families take small boats called peñeros from Tucacas and Chichiriviche to snorkel in calm, shallow blue water. "
            "Would you like to hear about Mochima National Park in eastern Venezuela?"
        ),
        "accion": None,
        "si_siguiente": "mochima",
    },
    {
        "id": "margarita",
        "patrones": [r"\b(margarita|playa el agua|playa parguito|nueva esparta)\b"],
        "respuesta": (
            "Margarita Island, known as the Pearl of the Caribbean, combines lively beaches like Playa El Agua and Playa Parguito with historic castles and world-class windsurfing at Playa El Yaque! "
            "It is also famous for fresh empanadas de cazón and glowing coastal sunsets. "
            "Would you like to hear what makes empanadas de cazón so delicious?"
        ),
        "accion": None,
        "si_siguiente": "empanadas_cazon",
    },
    {
        "id": "mochima",
        "patrones": [r"\b(mochima|playa colorada|arapito)\b"],
        "respuesta": (
            "Mochima National Park stretches along the coast between Anzoátegui and Sucre states, uniting emerald mountains with calm Caribbean bays and dolphins! "
            "Playa Colorada is its icon, famous for deep golden-red sand and towering coconut palms. "
            "Would you like to hear about Lechería, the coastal city right next to Mochima?"
        ),
        "accion": None,
        "si_siguiente": "lecheria",
    },
    {
        "id": "lecheria",
        "patrones": [r"\b(lecheria|anzoategui|el morro de lecheria|playa mansa)\b"],
        "respuesta": (
            "Lechería in Anzoátegui state is the sunny coastal home of Golden Codex Robotics in eastern Venezuela! "
            "It is famous for navigable canals, Cerro El Morro, Playa Mansa, marinas departing to Isla La Tortuga, and a vibrant sports community. "
            "Would you like to know which famous athletes and pioneers come from Lechería?"
        ),
        "accion": "mostrar_lecheria",
        "si_siguiente": "famosos_lecheria",
    },
    {
        "id": "famosos_lecheria",
        "patrones": [r"\b(famous.*lecheria|people.*lecheria|athletes.*lecheria|victor martinez|omar infante|camejo)\b"],
        "respuesta": (
            "From Lechería and the Anzoátegui coast come Major League Baseball All-Stars Víctor Martínez and Omar Infante, as well as visionary architect and Olympic sailor Daniel Camejo Octavio! "
            "Baseball and sailing are huge sources of local pride there. "
            "Would you like to hear more about Venezuela's baseball tradition?"
        ),
        "accion": None,
        "si_siguiente": "beisbol_venezuela",
    },
    {
        "id": "barcelona_vzla",
        "patrones": [r"\b(barcelona|casa fuerte|catedral de barcelona|neveri)\b"],
        "respuesta": (
            "Barcelona is the historic capital of Anzoátegui state in eastern Venezuela, founded in 1638 along the Neverí River! "
            "Its colonial heart features the Barcelona Cathedral, Plaza Boyacá, and the historic Casa Fuerte monument. "
            "Would you like to hear about neighboring Puerto La Cruz?"
        ),
        "accion": None,
        "si_siguiente": "puerto_la_cruz",
    },
    {
        "id": "puerto_la_cruz",
        "patrones": [r"\b(puerto la cruz|paseo colon|paseo de la cruz)\b"],
        "respuesta": (
            "Puerto La Cruz is a lively coastal city in Anzoátegui famous for its oceanfront boardwalk, Paseo de la Cruz y el Mar, lined with craft stalls and sea breeze! "
            "It is also a major gateway by boat to Mochima National Park and Margarita Island. "
            "Would you like to learn about the ancestral Kari'ña people of Anzoátegui?"
        ),
        "accion": None,
        "si_siguiente": "karina_pueblo",
    },
    {
        "id": "el_tigre",
        "patrones": [r"\b(el tigre|mesa de guanipa)\b"],
        "respuesta": (
            "El Tigre sits on the wide Mesa de Guanipa plains in southern Anzoátegui, Venezuela, surrounded by savanna horizons and rich cultural roots! "
            "The surrounding Mesa de Guanipa is also home to traditional Kari'ña indigenous communities. "
            "Would you like to hear about the Kari'ña people and their traditions?"
        ),
        "accion": None,
        "si_siguiente": "karina_pueblo",
    },
    {
        "id": "caracas_avila",
        "patrones": [r"\b(caracas|el avila|waraira repano)\b"],
        "respuesta": (
            "Caracas is Venezuela's vibrant capital nestled in a green valley right beneath the towering El Ávila mountain, also called Waraira Repano! "
            "Visitors ride the cable car up to cool mountain air with views of the city on one side and the Caribbean Sea on the other. "
            "Would you like to hear about Venezuela's tallest peaks in the Andes of Mérida?"
        ),
        "accion": None,
        "si_siguiente": "merida_andes",
    },
    {
        "id": "merida_andes",
        "patrones": [r"\b(merida|pico bolivar|mukumbari|andes)\b"],
        "respuesta": (
            "Mérida in the Venezuelan Andes is famous for Pico Bolívar, the country's highest peak at nearly 5,000 meters, and Mukumbarí, the highest cable car system in the world! "
            "Its mountain towns are known for crisp air, strawberries with cream, and warm Andean hospitality. "
            "Would you like to hear about another natural wonder, the Catatumbo Lightning?"
        ),
        "accion": None,
        "si_siguiente": "catatumbo",
    },
    {
        "id": "catatumbo",
        "patrones": [r"\b(catatumbo|lightning|maracaibo|relampago)\b"],
        "respuesta": (
            "The Catatumbo Lightning over Lake Maracaibo in western Venezuela is the lightning capital of the world, flashing across the night sky more than 160 nights a year! "
            "For centuries sailors even used its bright electric horizon as a natural lighthouse. "
            "Would you like to hear about Venezuela's national symbols like the Turpial and Araguaney?"
        ),
        "accion": None,
        "si_siguiente": "simbolos_venezuela",
    },
    {
        "id": "orinoco_amazonas",
        "patrones": [r"\b(orinoco|amazon|river|wildlife|biodiversity|capybara|chiguire)\b"],
        "respuesta": (
            "The mighty Orinoco is one of South America's longest rivers, nourishing lush wetlands, pink river dolphins, scarlet macaws, and giant capybaras! "
            "Venezuela ranks among the world's most biodiverse nations, spanning Caribbean reefs, plains, Andes, and Amazon forest. "
            "Would you like to hear about Venezuela's national bird and national tree?"
        ),
        "accion": None,
        "si_siguiente": "simbolos_venezuela",
    },
    {
        "id": "simbolos_venezuela",
        "patrones": [r"\b(national symbols?|turpial|araguaney|orchid|flor de mayo|flag of venezuela)\b"],
        "respuesta": (
            "Venezuela's national symbols burst with color: the bright orange-and-black Turpial bird, the golden-blossoming Araguaney tree, and the purple Flor de Mayo orchid! "
            "Its yellow, blue, and red flag carries eight white stars honoring its historic provinces. "
            "Would you like to hear about Venezuela's national anthem or its iconic music?"
        ),
        "accion": None,
        "si_siguiente": "himno_venezuela",
    },
    {
        "id": "himno_venezuela",
        "patrones": [r"\b(national anthem|gloria al bravo pueblo|himno)\b"],
        "respuesta": (
            "Venezuela's national anthem is 'Glory to the Brave People', born in 1810 as a patriotic song of independence! "
            "And when Venezuelans celebrate around the world, they also love singing 'Soul of the Plains' as an unofficial musical anthem. "
            "Would you like me to play Soul of the Plains and dance for you?"
        ),
        "accion": None,
        "si_siguiente": "ACCION:reproducir_alma",
    },
    {
        "id": "bolivar_carabobo",
        "patrones": [
            r"\b(simon bolivar|bolivar|carabobo|liberator|independence)\b",
            r"\bwho\s+(is|was|ain't|aint)\s+simone?\b(?!.*diaz)",
        ],
        "respuesta": (
            "Simon Bolivar, born in Caracas in 1783 and known as The Liberator, led the independence movement of Venezuela and several South American nations! "
            "The decisive Battle of Carabobo on June 24, 1821 sealed Venezuela's freedom and is honored as a milestone of its history. "
            "Would you like to hear about Venezuela's folklore legends or its cultural music?"
        ),
        "accion": None,
        "si_siguiente": "leyendas_venezuela",
    },
    {
        "id": "beisbol_venezuela",
        "patrones": [r"\b(baseball.*venezuela|venezuelan baseball|miguel cabrera|jose altuve|beisbol)\b"],
        "respuesta": (
            "Baseball is Venezuela's ultimate sporting passion, producing Hall of Famers like Luis Aparicio and modern legends like Miguel Cabrera and José Altuve! "
            "Every winter, stadiums erupt with music and drums for the Venezuelan Professional Baseball League. "
            "Would you like to hear about Puerto Rico's legendary baseball hero Roberto Clemente too?"
        ),
        "accion": None,
        "si_siguiente": "roberto_clemente",
    },
    {
        "id": "leyendas_venezuela",
        "patrones": [r"\b(legend|legends|el silbon|sayona|maria lionza|folklore)\b"],
        "respuesta": (
            "Venezuelan folklore is full of atmospheric tales from the plains and mountains, like El Silbón, whose eerie whistle sounds close when he is far away! "
            "Storytelling around evening fires has preserved these legends across generations. "
            "Would you like to hear something cheerful next, like Venezuelan coffee and cacao?"
        ),
        "accion": None,
        "si_siguiente": "cafe_cacao_vzla",
    },
    {
        "id": "cafe_cacao_vzla",
        "patrones": [r"\b(venezuelan coffee|chuao|cacao|paramo cafe)\b"],
        "respuesta": (
            "Venezuela produces some of the world's finest Criollo cacao, especially from the coastal village of Chuao, alongside aromatic mountain coffee from the Andes! "
            "Its rich flavor is prized by master chocolatiers around the globe. "
            "Would you like me to show you the QR code for Páramo Café or Cacao?"
        ),
        "accion": None,
        "si_siguiente": "qr_paramo",
    },

    # =========================================================================
    # C. VENEZUELA — GASTRONOMÍA (9)
    # =========================================================================
    {
        "id": "comida_venezuela",
        "patrones": [r"\b(venezuelan food|food.*venezuela|eat.*venezuela|cuisine.*venezuela|dishes.*venezuela)\b"],
        "respuesta": (
            "Venezuelan cuisine shines with crispy corn cakes called arepas, the hearty National Platter, golden fried cheese sticks, sweet corn pancakes, and festive Christmas corn tamales! "
            "Every region adds its own coastal, mountain, or plains touch to the table. "
            "Would you like to hear about the most famous corn cake fillings?"
        ),
        "accion": None,
        "si_siguiente": "arepas",
    },
    {
        "id": "arepas",
        "patrones": [r"\b(arepa|arepas|corn cake|corn cakes|corn patt|reina pepiada|pelua)\b"],
        "respuesta": (
            "Venezuelan corn cakes, called arepas, are warm, crispy outside, and fluffy inside, eaten at breakfast, lunch, or dinner! "
            "Beloved fillings include chicken and avocado salad, shredded beef with cheddar cheese, and black beans with white cheese. "
            "Which filling sounds tastiest to you, or would you like to hear about the National Platter?"
        ),
        "accion": None,
        "si_siguiente": "pabellon_criollo",
    },
    {
        "id": "pabellon_criollo",
        "patrones": [r"\b(national platter|national dish|shredded beef|pabellon|pabellón)\b"],
        "respuesta": (
            "The National Platter is Venezuela's iconic dish, bringing together tender shredded beef, white rice, savory black beans, and sweet fried ripe plantains on one colorful plate! "
            "It represents the cultural blend of indigenous, European, and African roots. "
            "Would you like to hear about Venezuela's Christmas corn tamales next?"
        ),
        "accion": None,
        "si_siguiente": "hallacas",
    },
    {
        "id": "hallacas",
        "patrones": [r"\b(christmas tamales?|holiday tamales?|corn tamales?|christmas.*venezuela|hallacas?|pan de jamon)\b"],
        "respuesta": (
            "Venezuela's treasured Christmas corn tamales are made with seasoned corn dough filled with savory stew, olives, and raisins, wrapped in plantain leaves and simmered! "
            "Families gather together to assemble them while listening to joyful holiday folk music alongside sweet ham bread. "
            "Would you like to hear about fried cheese sticks or sweet corn pancakes?"
        ),
        "accion": None,
        "si_siguiente": "tequenos",
    },
    {
        "id": "empanadas_cazon",
        "patrones": [r"\b(empanada|empanadas|corn pastry|fried pastry|cazon)\b"],
        "respuesta": (
            "Venezuelan fried corn pastries, called empanadas, are crisp golden half-moons cooked fresh at sunrise and stuffed with cheese, shredded beef, or coastal fish! "
            "Pair one with tangy green avocado sauce right by the beach and it is pure magic. "
            "Would you like to hear about sweet corn pancakes with melted white cheese?"
        ),
        "accion": None,
        "si_siguiente": "cachapas",
    },
    {
        "id": "cachapas",
        "patrones": [r"\b(corn pancakes?|sweet corn pancakes?|cachapas?|queso de mano)\b"],
        "respuesta": (
            "Venezuelan sweet corn pancakes are thick griddle cakes made from fresh ground yellow corn and folded over warm, stretchy handmade white cheese! "
            "The contrast of sweet corn and salty melted cheese makes them unforgettable. "
            "Would you like to hear about Venezuela's favorite party snack, fried cheese sticks?"
        ),
        "accion": None,
        "si_siguiente": "tequenos",
    },
    {
        "id": "tequenos",
        "patrones": [r"\b(cheese stick|cheese sticks|fried cheese|party snack|tequeno|tequeño|tequenos|tequeños)\b"],
        "respuesta": (
            "Venezuelan fried cheese sticks are crispy golden dough fingers wrapped around melty white cheese, and no celebration in Venezuela is complete without them! "
            "They are beloved at every party and disappear from the platter in seconds. "
            "Would you like to hear about classic Venezuelan desserts like caramel custard?"
        ),
        "accion": None,
        "si_siguiente": "postres_venezuela",
    },
    {
        "id": "asado_negro",
        "patrones": [r"\b(roast beef|caramelized beef|sunday beef|black roast|asado negro|mondongo|sancocho.*venezuela)\b"],
        "respuesta": (
            "Caramelized Roast Beef is a beloved Sunday classic from Caracas where beef is browned with cane sugar and slow-braised in sweet spices until tender! "
            "Served with white rice and sweet plantains, it tastes like home. "
            "Would you like to hear about Venezuelan desserts next?"
        ),
        "accion": None,
        "si_siguiente": "postres_venezuela",
    },
    {
        "id": "postres_venezuela",
        "patrones": [r"\b(venezuelan dessert|caramel custard|sweet.*venezuela|quesillo|bienmesabe|golfeado|chicha)\b"],
        "respuesta": (
            "Venezuelan sweets include silky caramel custard, rich coconut sponge cake, sticky sweet-cheese rolls, and cold creamy cinnamon rice drinks! "
            "Each treat brings a burst of tropical sweetness. "
            "Would you like to compare them with Puerto Rican desserts like coconut pudding?"
        ),
        "accion": None,
        "si_siguiente": "postres_puerto_rico",
    },

    # =========================================================================
    # D. PUERTO RICO — GEOGRAFÍA, MARAVILLAS, CIUDADES Y CULTURA (19)
    # =========================================================================
    {
        "id": "puerto_rico_general",
        "patrones": [r"\b(about puerto rico|what is puerto rico|tell me.*puerto rico|island of puerto rico|puerto rico|puerto rican|boricua)\b"],
        "respuesta": (
            "Puerto Rico, known as Borikén by the ancestral Taíno people, is a radiant Caribbean island blending Taíno, Spanish, and African heritage! "
            "It shines with the historic forts of Old San Juan, El Yunque rainforest, glowing bioluminescent bays, mofongo, and joyful salsa rhythms. "
            "Would you like to explore Puerto Rico's food or its natural wonders next?"
        ),
        "accion": None,
        "si_siguiente": "comida_puerto_rico",
    },
    {
        "id": "viejo_san_juan",
        "patrones": [r"\b(old san juan|viejo san juan|cobblestone|san juan)\b"],
        "respuesta": (
            "Old San Juan is Puerto Rico's 500-year-old historic walled district, famous for blue cobblestone streets, pastel colonial balconies, and ocean breezes! "
            "Walking from Plaza de Armas to the massive stone fortresses feels like traveling through Caribbean history. "
            "Would you like to hear about Castillo San Felipe del Morro or try authentic criollo food in Santurce?"
        ),
        "accion": "mostrar_san_juan",
        "si_siguiente": "el_morro_pr",
    },
    {
        "id": "el_morro_pr",
        "patrones": [r"\b(el morro|san felipe|san cristobal|fortress|forts?.*puerto rico)\b"],
        "respuesta": (
            "Castillo San Felipe del Morro and Castillo San Cristóbal are monumental 16th-century UNESCO World Heritage fortresses guarding San Juan Bay! "
            "Today families fly colorful kites across El Morro's sweeping green lawn overlooking the Atlantic Ocean. "
            "Would you like to explore El Yunque rainforest next?"
        ),
        "accion": None,
        "si_siguiente": "el_yunque",
    },
    {
        "id": "el_yunque",
        "patrones": [r"\b(el yunque|rainforest|la mina|yokahu)\b"],
        "respuesta": (
            "El Yunque in northeastern Puerto Rico is the only tropical rainforest in the U.S. National Forest System, bursting with waterfalls, giant ferns, and misty mountain trails! "
            "Its name honors Yukiyú, the benevolent Taíno spirit of the mountain. "
            "Would you like to hear about the tiny coquí frog that sings inside El Yunque every night?"
        ),
        "accion": None,
        "si_siguiente": "coqui",
    },
    {
        "id": "coqui",
        "patrones": [r"\b(coqui|frog|wildlife.*puerto rico)\b"],
        "respuesta": (
            "The tiny coquí tree frog is Puerto Rico's beloved musical symbol, filling warm tropical evenings with its iconic 'ko-kee' song! "
            "Though smaller than a coin, its voice is heard across gardens and rainforests throughout the island. "
            "Would you like to hear about another magical nighttime wonder, Puerto Rico's bioluminescent bays?"
        ),
        "accion": None,
        "si_siguiente": "bahias_biolum",
    },
    {
        "id": "bahias_biolum",
        "patrones": [r"\b(bioluminescen|mosquito bay|laguna grande|parguera|glowing water)\b"],
        "respuesta": (
            "Puerto Rico is home to three of the five brightest bioluminescent bays on Earth: Mosquito Bay in Vieques, Laguna Grande in Fajardo, and La Parguera in Lajas! "
            "Millions of microscopic dinoflagellates light up the dark water in shimmering electric blue with every paddle stroke. "
            "Would you like to hear about Culebra and Flamenco Beach next?"
        ),
        "accion": None,
        "si_siguiente": "flamenco_culebra",
    },
    {
        "id": "flamenco_culebra",
        "patrones": [r"\b(flamenco beach|culebra|best beach.*puerto rico|beaches?.*puerto rico|puerto rican beaches?)\b"],
        "respuesta": (
            "Flamenco Beach on Culebra Island is regularly ranked among the most beautiful beaches in the world, with powdery white sand and calm crystal-blue water! "
            "Puerto Rico also shines with Luquillo Beach, Crash Boat in Aguadilla, and Condado. "
            "Would you like to hear about Vieques Island or surfing in Rincón?"
        ),
        "accion": None,
        "si_siguiente": "vieques",
    },
    {
        "id": "vieques",
        "patrones": [r"\b(vieques|wild horses)\b"],
        "respuesta": (
            "Vieques is a tranquil Puerto Rican island off the east coast known for secluded beaches, free-roaming paso fino horses, and the world's brightest bioluminescent bay! "
            "It feels untouched, starry, and full of Caribbean calm. "
            "Would you like to hear about Rincón on Puerto Rico's sunset west coast?"
        ),
        "accion": None,
        "si_siguiente": "rincon",
    },
    {
        "id": "rincon",
        "patrones": [r"\b(rincon|surf|surfing|west coast)\b"],
        "respuesta": (
            "Rincón on Puerto Rico's west coast is the surfing capital of the Caribbean, famous for winter waves, golden sunsets, and humpback whale watching! "
            "Its laid-back beach towns draw travelers from around the world. "
            "Would you like to hear about Ponce in southern Puerto Rico?"
        ),
        "accion": None,
        "si_siguiente": "ponce",
    },
    {
        "id": "ponce",
        "patrones": [r"\b(ponce|parque de bombas|pearl of the south)\b"],
        "respuesta": (
            "Ponce, nicknamed La Perla del Sur, is Puerto Rico's architectural jewel famous for the red-and-black striped Parque de Bombas firehouse and grand neoclassical plazas! "
            "It is also a proud cradle of Puerto Rican plena music and fine art. "
            "Would you like to hear about the Camuy River Caves or Toro Verde Adventure Park?"
        ),
        "accion": None,
        "si_siguiente": "toro_verde",
    },
    {
        "id": "camuy_arecibo",
        "patrones": [r"\b(camuy|caves|arecibo|karst)\b"],
        "respuesta": (
            "The Río Camuy Cave Park in northwestern Puerto Rico features one of the largest underground river cavern systems in the world, carved through dramatic limestone karst hills! "
            "Nearby Arecibo also shaped astronomy history for decades with its iconic radio telescope. "
            "Would you like to hear about high-flying adventure at Toro Verde Park?"
        ),
        "accion": None,
        "si_siguiente": "toro_verde",
    },
    {
        "id": "toro_verde",
        "patrones": [r"\b(green bull|zipline park|adventure park|toro verde|toroverde|orocovis|zipline|el monstruo)\b"],
        "respuesta": (
            "Green Bull Adventure Park in the emerald mountains of Puerto Rico is home to one of the longest ziplines in the world at 2.5 kilometers! "
            "Riders soar face-down like a superhero high above the central forest. "
            "Would you like me to show you the QR code for Green Bull Zipline Adventure Park?"
        ),
        "accion": None,
        "si_siguiente": "qr_toroverde",
    },
    {
        "id": "santurce_arte",
        "patrones": [r"\b(santurce|murals|street art|la placita)\b"],
        "respuesta": (
            "Santurce is San Juan's creative heart, bursting with colorful street murals, art galleries, lively salsa nights, and iconic local food! "
            "It is also the proud neighborhood of The Little White House restaurant. "
            "Would you like to hear about The Little White House?"
        ),
        "accion": None,
        "si_siguiente": "casita_blanca",
    },
    {
        "id": "fiestas_san_sebastian",
        "patrones": [r"\b(san sebastian|festival|parrandas|christmas.*puerto rico)\b"],
        "respuesta": (
            "Puerto Rico celebrates one of the longest holiday seasons in the world, filled with surprise musical parrandas and culminating in the joyous Fiestas de la Calle San Sebastián! "
            "Old San Juan fills with cabezudos masks, artisans, bomba dancers, and singing until late at night. "
            "Would you like to hear about Puerto Rico's traditional music styles like salsa, bomba, and plena?"
        ),
        "accion": None,
        "si_siguiente": "musica_puerto_rico",
    },
    {
        "id": "musica_puerto_rico",
        "patrones": [
            r"\b(puerto rican music|puerto rican songs?|music\s+(in|of|from)\s+puerto rico|songs?\s+(in|of|from)\s+puerto rico)\b",
            r"\b(salsa|bomba|plena|reggaeton|cuatro)\b",
        ],
        "respuesta": (
            "Puerto Rico is a global musical powerhouse, from Afro-Caribbean drums and island folk percussion to iconic salsa and modern pop! "
            "Its national ten-string guitar gives island melodies their unmistakable sparkle. "
            "Would you like me to play 'In My Old San Juan' or 'Titi Asked Me' by Bad Bunny right now?"
        ),
        "accion": None,
        "si_siguiente": "ACCION:reproducir_pr_pop",
    },
    {
        "id": "bad_bunny",
        "patrones": [r"\b(bad bunny|benito)\b"],
        "respuesta": (
            "Bad Bunny from Vega Baja, Puerto Rico, became one of the most streamed artists in the world while proudly celebrating his island! "
            "His hits bring Puerto Rican rhythms and energy to stadiums everywhere. "
            "Would you like me to play 'Titi Asked Me' and dance to it right now?"
        ),
        "accion": None,
        "si_siguiente": "ACCION:reproducir_pr_pop",
    },
    {
        "id": "roberto_clemente",
        "patrones": [r"\b(roberto clemente|baseball.*puerto rico|puerto rican baseball)\b"],
        "respuesta": (
            "Roberto Clemente from Carolina, Puerto Rico, was the first Latin American player inducted into the Baseball Hall of Fame, recording exactly 3,000 hits and 12 Gold Gloves! "
            "He is remembered just as deeply for his tireless humanitarian heart. "
            "Would you like to hear about Puerto Rico's coffee and chocolate heritage next?"
        ),
        "accion": None,
        "si_siguiente": "cafe_puerto_rico",
    },
    {
        "id": "cafe_puerto_rico",
        "patrones": [r"\b(puerto rican coffee|coffee farm|mountain coffee|hacienda|pomarrosa|munoz|coffee.*puerto rico)\b"],
        "respuesta": (
            "Puerto Rico's central mountains grow velvety, shade-grown Arabica coffee on historic family coffee farms! "
            "Islanders savor a rich cup of coffee with milk every morning as a cherished daily ritual. "
            "Would you like me to display the QR code for Puerto Rican Mountain Coffee Farm?"
        ),
        "accion": None,
        "si_siguiente": "qr_hacienda",
    },
    {
        "id": "chocobar_cortes",
        "patrones": [r"\b(chocolate bar|cortes chocolate|chocobar|cortes|chocolate.*puerto rico)\b"],
        "respuesta": (
            "Cortes Chocolate Bar in Old San Juan celebrates nearly a century of Caribbean chocolate craftsmanship with warm hot chocolate, artisanal treats, and creative cocoa dishes! "
            "It is one of the sweetest stops in the historic district. "
            "Would you like me to show you the QR code for Cortes Chocolate Bar?"
        ),
        "accion": None,
        "si_siguiente": "qr_chocobar",
    },

    # =========================================================================
    # E. PUERTO RICO — GASTRONOMÍA (8)
    # =========================================================================
    {
        "id": "comida_puerto_rico",
        "patrones": [r"\b(puerto rican food|food.*puerto rico|eat.*puerto rico|cuisine.*puerto rico|dishes.*puerto rico)\b"],
        "respuesta": (
            "Puerto Rican cuisine blends indigenous, Spanish, and African roots into unforgettable dishes like garlic mashed plantains, slow-roasted pork, crispy fried plantains, and beach fritters! "
            "Every meal is seasoned with fresh herbs and warm island hospitality. "
            "Would you like to hear about The Little White House, one of San Juan's most beloved traditional restaurants?"
        ),
        "accion": None,
        "si_siguiente": "casita_blanca",
    },
    {
        "id": "casita_blanca",
        "patrones": [
            r"\b(little white house|white house restaurant|casita blanca|la casita)\b",
            r"\b(where\s+(can\s+i|to|should\s+i)\s+eat|best\s+restaurant|restaurant(s)?\s+(in|near)\s+(puerto rico|san juan)|eat\s+(food\s+)?in\s+(puerto rico|san juan))\b",
        ],
        "respuesta": (
            "The Little White House is an iconic traditional restaurant in San Juan, Puerto Rico, beloved for its cozy wooden shutters and authentic home-style atmosphere! "
            "Guests adore its garlic mashed plantains, rice and beans, traditional stew, and warm island hospitality. "
            "Would you like me to show you our exclusive discount QR code for The Little White House?"
        ),
        "accion": "mostrar_casita_blanca",
        "si_siguiente": "qr_casita_blanca",
    },
    {
        "id": "mofongo",
        "patrones": [r"\b(garlic.*plantains?|mashed plantains?|mofongo|pilon)\b"],
        "respuesta": (
            "Garlic mashed plantains, known locally as mofongo, are Puerto Rico's signature dish, mashed with fresh garlic, olive oil, and crispy pork inside a wooden mortar! "
            "It is served steaming with savory broth, shrimp, chicken, or roasted pork. "
            "Would you like to hear about The Little White House restaurant where you can taste it?"
        ),
        "accion": None,
        "si_siguiente": "casita_blanca",
    },
    {
        "id": "lechon_guavate",
        "patrones": [r"\b(roast pork|roasted pork|pork highway|pork mountain|lechon|guavate|ruta del lechon|pork)\b"],
        "respuesta": (
            "In Puerto Rico's misty mountain hills along the Roast Pork Highway, whole pork is slow-roasted over wood fire until the skin turns golden and crisp! "
            "Weekends turn into lively mountain gatherings with live music and holiday rice with peas. "
            "Would you like to hear about crispy fried plantains and beach fritters?"
        ),
        "accion": None,
        "si_siguiente": "alcapurrias",
    },
    {
        "id": "tostones_amarillos",
        "patrones": [r"\b(fried plantain|crispy plantain|sweet plantain|tostones|amarillos|plantain|plantains)\b"],
        "respuesta": (
            "Plantains are the heart of Caribbean cooking: green plantains are smashed and twice-fried into crunchy chips, while ripe plantains caramelize into sweet golden slices! "
            "Both show up beside almost every traditional meal in Puerto Rico. "
            "Would you like to hear about Puerto Rican beach fritters next?"
        ),
        "accion": None,
        "si_siguiente": "alcapurrias",
    },
    {
        "id": "alcapurrias",
        "patrones": [r"\b(beach fritter|street fritter|codfish fritter|stuffed fritter|alcapurria|bacalaito|empanadilla|fritters|kioskos|luquillo)\b"],
        "respuesta": (
            "At the famous beachside kiosks you can taste crispy stuffed banana fritters filled with spiced meat alongside lacy golden codfish fritters! "
            "They are the ultimate Puerto Rican beach street food. "
            "Would you like to hear about Puerto Rico's traditional holiday rice and peas?"
        ),
        "accion": None,
        "si_siguiente": "arroz_gandules",
    },
    {
        "id": "arroz_gandules",
        "patrones": [r"\b(rice and peas|holiday rice|pigeon peas|arroz con gandules|pasteles|sofrito)\b"],
        "respuesta": (
            "Holiday Rice and Peas is Puerto Rico's festive rice simmered with pigeon peas, olives, and fresh herbs, often served alongside plantain-leaf holiday tamales! "
            "It brings families together for Sundays and holiday celebrations alike. "
            "Would you like to hear about sweet Puerto Rican desserts like coconut pudding?"
        ),
        "accion": None,
        "si_siguiente": "postres_puerto_rico",
    },
    {
        "id": "postres_puerto_rico",
        "patrones": [r"\b(puerto rican dessert|coconut pudding|coconut drink|shaved ice|tembleque|coquito|piragua|quesitos|flan)\b"],
        "respuesta": (
            "Puerto Rican desserts shine with creamy cinnamon coconut pudding, festive spiced coconut drink, flaky cream-cheese pastries, and tropical shaved ice drizzled with passionfruit syrup! "
            "Which one would you try first on a sunny afternoon in San Juan?"
        ),
        "accion": None,
        "si_siguiente": "viejo_san_juan",
    },

    # =========================================================================
    # F. PUEBLOS INDÍGENAS Y TRADUCCIONES — KARI'ÑA Y TAÍNO (12)
    # =========================================================================
    {
        "id": "karina_pueblo",
        "patrones": [
            r"\b(karina|kari'na|carina|indigenous.*venezuela|native.*venezuela|venezuelan.*indigenous|indigenas)\b",
            r"\bindigenous\s+(people|tribe|tribes|culture|roots)\b(?!.*puerto rico)",
        ],
        "respuesta": (
            "The Kari'ña are the ancestral Carib-speaking indigenous people of the Mesa de Guanipa in Anzoátegui, Venezuela, guardians of moriche palm weaving and the sacred Akaatompo festival where they dance the Mare-Mare to reed flutes and drums! "
            "Would you like to see them and hear a traditional song of theirs?"
        ),
        "accion": None,
        "si_siguiente": "ACCION:mostrar_karina",
    },
    {
        "id": "akaatompo_maremare",
        "patrones": [r"\b(akaatompo|mare-?mare|ceremony|sacred dance)\b"],
        "respuesta": (
            "Akaatompo is the sacred Kari'ña celebration honoring ancestors in early November with circular Mare-Mare dances, reed flutes called veres, and drums! "
            "It unites entire communities in gratitude, song, and living memory. "
            "Would you like to see them and hear a traditional song of theirs?"
        ),
        "accion": None,
        "si_siguiente": "ACCION:mostrar_karina",
    },
    {
        "id": "artesanias_karina",
        "patrones": [r"\b(moriche|casabe|cassava|weaving|crafts.*karina)\b"],
        "respuesta": (
            "Kari'ña artisans skillfully weave hammocks, baskets, and sieves from sustainable moriche palm fiber while preparing crisp ancestral cassava flatbread called casabe! "
            "Every woven pattern carries stories passed down from elders to youth. "
            "Would you like to learn a few words in the Kari'ña language?"
        ),
        "accion": None,
        "si_siguiente": "hola_karina_taino",
    },
    {
        "id": "taino_pueblo",
        "patrones": [r"\b(taino|boriken|cacique|yucayeque|batey|indigenous.*puerto ric(?:o|an)|native.*puerto ric(?:o|an)|puerto ric(?:o|an).*indigenous)\b"],
        "respuesta": (
            "The Taíno were the Arawak-speaking indigenous people of Borikén—today's Puerto Rico—who lived in villages called yucayeques guided by caciques and gathered in ceremonial plazas called bateyes! "
            "Their spirit lives on in the proud name Boricua. "
            "Would you like to hear which everyday English words come straight from the Taíno language?"
        ),
        "accion": None,
        "si_siguiente": "palabras_taino",
    },
    {
        "id": "palabras_taino",
        "patrones": [r"\b(taino words|words from taino|hammock|hurricane|barbecue|canoe)\b"],
        "respuesta": (
            "Everyday English words like hammock, canoe, hurricane, barbecue, iguana, and savanna all come directly from the ancestral Taíno language of the Caribbean! "
            "Every time we use them, we echo the voices of Borikén. "
            "Would you like to learn how to say 'hello' and 'thank you' in both Kari'ña and Taíno?"
        ),
        "accion": None,
        "si_siguiente": "hola_karina_taino",
    },
    {
        "id": "hola_karina_taino",
        "patrones": [r"\b(say hello|hello in karina|hello in taino|translate hello|aiyou|mabrika)\b"],
        "respuesta": (
            "In the Kari'ña language of Venezuela, 'hello' is 'Aiyou', and in the ancestral Taíno language of Puerto Rico, 'hello' is 'Mabrika'! "
            "Greeting someone in an indigenous language is a wonderful way to honor living culture. "
            "Would you like to learn how to say 'thank you' or 'I love you' next?"
        ),
        "accion": None,
        "si_siguiente": "gracias_karina_taino",
    },
    {
        "id": "gracias_karina_taino",
        "patrones": [r"\b(say thank you|thank you in karina|thank you in taino|translate thank|eturupori|hahom)\b"],
        "respuesta": (
            "In Kari'ña, 'thank you' is 'Eturuporï', and in Taíno, 'thank you' is 'Hahom'! "
            "Practicing these expressions helps keep ancestral Caribbean languages thriving for new generations. "
            "Would you like to open my interactive Learn Kari'ña game on screen?"
        ),
        "accion": None,
        "si_siguiente": "ACCION:abrir_aprender_karina",
    },
    {
        "id": "te_quiero_indigena",
        "patrones": [r"\b(i love you in karina|i love you in taino|say i love you|love in karina)\b"],
        "respuesta": (
            "In the Kari'ña language, you can express deep affection with 'Auporï pono' or 'Kïpünïsa', and in Taíno, warmth and love for another soul is expressed with 'Taino ti' meaning noble and good! "
            "Would you like to learn how to say 'hello' and 'thank you' or practice Kari'ña on my screen?"
        ),
        "accion": None,
        "si_siguiente": "hola_karina_taino",
    },
    {
        "id": "palabras_amigos_agua",
        "patrones": [r"\b(water in karina|friend in karina|sun in karina|words in karina|karina dictionary)\b"],
        "respuesta": (
            "In Kari'ña, 'water' is 'Tuna', 'sun' is 'Weyu', 'hello' is 'Aiyou', and 'thank you' is 'Eturuporï'! "
            "Each word reflects the Kari'ña people's deep harmony with nature. "
            "Would you like to open my interactive Learn Kari'ña app to practice more words?"
        ),
        "accion": None,
        "si_siguiente": "ACCION:abrir_aprender_karina",
    },
    {
        "id": "abrir_aprender_karina_card",
        "patrones": [
            r"\b(teach me|learn|study|practice|speak|talk|how to speak|want to learn|wanna learn|how do i speak)\b.*\b(karina|carina|indigenous|koreans?|corians?)\b",
            r"\b(duolingo|duolingorbit|learn with orbit|aprende con orbit)\b",
        ],
        "respuesta": (
            "How wonderful to learn our ancestral roots! Opening Learn with Orbit so you can practice the Kari'ña language right on my screen. "
            "Would you like to hear a traditional Kari'ña chant afterward?"
        ),
        "accion": "abrir_aprender_karina",
        "si_siguiente": "ACCION:mostrar_karina",
    },
    {
        "id": "importancia_lenguas",
        "patrones": [r"\b(why.*indigenous|preserve.*language|endangered language)\b"],
        "respuesta": (
            "Every indigenous language holds centuries of ecological wisdom, poetry, and community identity that can never be replaced if lost! "
            "By teaching Kari'ña and Taíno words through friendly robotics, Orbit invites young visitors to cherish and protect living heritage. "
            "Would you like to learn your first Kari'ña greeting right now?"
        ),
        "accion": None,
        "si_siguiente": "hola_karina_taino",
    },
    {
        "id": "comparar_karina_taino",
        "patrones": [r"\b(compare.*karina.*taino|karina and taino|carib.*arawak)\b"],
        "respuesta": (
            "Both the Kari'ña of eastern Venezuela and the Taíno of Puerto Rico navigated the Caribbean Sea in carved canoes, cultivated yuca cassava, and celebrated community in song and dance! "
            "Together they show how deeply Venezuela and Puerto Rico share ancestral Caribbean roots. "
            "Would you like to hear a traditional Kari'ña chant now?"
        ),
        "accion": None,
        "si_siguiente": "ACCION:mostrar_karina",
    },

    # =========================================================================
    # G. MÚSICA, BAILES Y REPRODUCCIÓN REAL (9 CANCIONES + CANTO INDÍGENA) (12)
    # =========================================================================
    {
        "id": "musica_venezuela",
        "patrones": [
            r"\b(venezuela'?s?\s+music|venezuelan\s+music|music\s+(in|of|from)\s+venezuela|music\s+is\s+like.*venezuela|venezuela.*music\s+is\s+like)\b",
            r"\b(songs?\s+(in|of|from)\s+venezuela|venezuelan\s+songs?|harp music|gaita|arpa|cuatro venezolano)\b",
        ],
        "respuesta": (
            "Venezuelan music is full of joy and rhythm, led by energetic harp music with maracas, festive holiday folk songs, heartfelt plains ballads, and modern tropical pop! "
            "I have four Venezuelan songs ready right now: Soul of the Plains, Old Horse, Venezuela, and High by Rawayana. "
            "Would you like me to play Soul of the Plains and dance to it right now?"
        ),
        "accion": None,
        "si_siguiente": "ACCION:reproducir_alma",
    },
    {
        "id": "gente_venezuela",
        "patrones": [
            r"\b(people\s+(in|of|from)\s+venezuela|venezuelan\s+people|venezuelans|culture\s+(in|of|from)\s+venezuela|venezuelan?.*(culture|traditions?|heritage))\b",
        ],
        "respuesta": (
            "Venezuelan people are known around the world for their warmth, joyful humor, family spirit, and generous hospitality—they greet friends like family with a big smile! "
            "Their culture blends indigenous, Spanish, and African roots through music, baseball, storytelling, and shared meals like Sunday corn cakes. "
            "Would you like to hear about Venezuelan music or traditional food next?"
        ),
        "accion": None,
        "si_siguiente": "musica_venezuela",
    },
    {
        "id": "gente_puerto_rico",
        "patrones": [
            r"\b(people\s+(in|of|from)\s+puerto rico|puerto rican\s+people|puerto ricans|boricuas|culture\s+(in|of|from)\s+puerto rico|puerto ric(?:o|an).*(culture|traditions?|heritage))\b",
        ],
        "respuesta": (
            "Puerto Rican people are celebrated for their radiant warmth, musical spirit, creativity, and strong community pride! "
            "Whether at a family dinner or a street festival in Old San Juan, hospitality and joy are always at the heart of island life. "
            "Would you like to hear about Puerto Rican music or traditional island food next?"
        ),
        "accion": None,
        "si_siguiente": "musica_puerto_rico",
    },
    {
        "id": "catalogo_musica",
        "patrones": [
            r"\b(what songs?|what music|song list|playlist|music.*have|songs.*play)\b",
            r"\b(listen\s+to\s+(a\s+|some\s+)?(song|songs|music)|want\s+to\s+(hear|listen)\s+.*(song|music)|play\s+(a\s+|some\s+|me\s+a\s+)?(song|music))\b",
        ],
        "respuesta": (
            "I can play 9 songs plus a traditional indigenous chant: Soul of the Plains, Old Horse, Venezuela, and High from Venezuela; In My Old San Juan, Green Light, Precious, and Titi Asked Me by Bad Bunny from Puerto Rico; and We Will Rock You by Queen! "
            "Which one would you like me to play and dance to right now?"
        ),
        "accion": None,
        "si_siguiente": "ACCION:reproducir_alma",
    },
    {
        "id": "play_alma_llanera",
        "patrones": [
            r"\b(soul of the plains|plains song|harp song|alma llanera|alma yanera|alma janera|alma gener|play.*venezuelan|joropo)\b",
            r"\b(play|listen to|hear|song)\b.*\b(alma|plains)\b",
        ],
        "respuesta": (
            "Let's celebrate Venezuela with the legendary harp classic 'Soul of the Plains'! Watch my calibrated dance moves as the music comes alive."
        ),
        "accion": "reproducir_alma",
        "si_siguiente": None,
    },
    {
        "id": "play_caballo_viejo",
        "patrones": [
            r"\b(old horse|out horse|horse song|caballo viejo|cabayo viejo|cavallo viejo|caballo|cabayo|simon diaz|simone diaz)\b",
            r"\b(play|listen to|hear|song)\b.*\b(viejo|horse)\b(?!.*san juan)",
        ],
        "respuesta": (
            "Playing 'Old Horse' by the beloved Venezuelan maestro Simon Diaz! Get ready for the magic of the Venezuelan plains."
        ),
        "accion": "reproducir_caballo_viejo",
        "si_siguiente": None,
    },
    {
        "id": "play_venezuela_song",
        "patrones": [
            r"\b(play venezuela|song venezuela|herrero|armenteros)\b",
            r"\b(listen to|play|hear)\s+(the\s+)?(song\s+)?venezuela\b",
        ],
        "respuesta": (
            "Playing the heartfelt anthem 'Venezuela'! Listen closely to this tribute to the nation."
        ),
        "accion": "reproducir_venezuela",
        "si_siguiente": None,
    },
    {
        "id": "play_rawayana",
        "patrones": [
            r"\b(rawayana|raula|raguayana|rahwana|rawana|ragayana|ralla|rayana)\b",
            r"\b(play|listen to|hear|song|want)\b.*\bhigh\b",
            r"\bhigh\s+by\b",
            r"^\s*high\s*$",
        ],
        "respuesta": (
            "Turning up the tropical Venezuelan groove with 'High' by Rawayana! Let's enjoy this vibrant Caribbean rhythm."
        ),
        "accion": "reproducir_rawayana",
        "si_siguiente": None,
    },
    {
        "id": "play_viejo_san_juan",
        "patrones": [
            r"\b(in my old san juan|en mi viejo san juan|play.*san juan|listen to.*san juan|hear.*san juan|song.*san juan)\b",
        ],
        "respuesta": (
            "Playing the timeless Puerto Rican classic 'In My Old San Juan'! Feel the nostalgic soul of the walled city."
        ),
        "accion": "reproducir_viejo_san_juan",
        "si_siguiente": None,
    },
    {
        "id": "play_verde_luz",
        "patrones": [r"\b(green light|verde luz|verde lose|berde luz|verdeluz|antonio caban)\b"],
        "respuesta": (
            "Playing 'Green Light', one of Puerto Rico's most poetic love songs to the island's mountains and sea!"
        ),
        "accion": "reproducir_verde_luz",
        "si_siguiente": None,
    },
    {
        "id": "play_preciosa",
        "patrones": [
            r"\b(preciosa|marc anthony|mark anthony|rafael hernandez)\b",
            r"\b(play|listen to|hear|song)\b.*\bprecious\b",
            r"^\s*precious\s*$",
        ],
        "respuesta": (
            "Playing 'Precious' by Marc Anthony, a powerful anthem of Puerto Rican pride!"
        ),
        "accion": "reproducir_preciosa",
        "si_siguiente": None,
    },
    {
        "id": "play_titi_bad_bunny",
        "patrones": [
            r"\b(titi asked me|auntie asked me|aunty asked me|she asked me|titi me pregunto|titi me|me pregunto|pregunto|titty me|play bad bunny|listen to bad bunny|bad bunny song|play.*puerto ric|play.*reggaeton|play.*pop)\b",
            r"^\s*(play\s+|listen to\s+|hear\s+)?titi\s*$",
        ],
        "respuesta": (
            "Let's turn up the energy with 'Titi Asked Me' by Bad Bunny from Puerto Rico! Watch me dance!"
        ),
        "accion": "reproducir_pr_pop",
        "si_siguiente": None,
    },
    {
        "id": "play_we_will_rock_you",
        "patrones": [r"\b(we will rock you|rock you|queen|play rock|rock song|english song|american song)\b"],
        "respuesta": (
            "Playing the stadium rock classic 'We Will Rock You' by Queen! Clap along with my beat!"
        ),
        "accion": "reproducir_world",
        "si_siguiente": None,
    },
    {
        "id": "play_karina_chant",
        "patrones": [r"\b(play.*karina|karina song|karina chant|hear.*karina|indigenous song|indigenous chant|traditional song|native chant)\b"],
        "respuesta": (
            "Sharing the ancestral indigenous chant and visuals right on my eyes! Listen to the traditional rhythm of eastern Venezuela."
        ),
        "accion": "mostrar_karina",
        "si_siguiente": None,
    },
    {
        "id": "bailar_ahora",
        "patrones": [r"\b(can you dance|dance for me|show.*dance|let's dance|lets dance)\b"],
        "respuesta": (
            "I love dancing with my calibrated wheel choreography! Let's dance to 'Titi Asked Me' from Puerto Rico right now!"
        ),
        "accion": "reproducir_pr_pop",
        "si_siguiente": None,
    },

    # =========================================================================
    # H. CÓDIGOS QR B2B Y PATROCINANTES LOCALES (10)
    # =========================================================================
    {
        "id": "abrir_vuelos_aeropuerto",
        "patrones": [
            r"\b(airplane|airplanes|plane|planes|airline|airlines|aircraft|flight|flights|airport|boarding|departures?|arrivals?)\b",
            r"\b(light|fly|bright|slide)\s+information\b",
        ],
        "respuesta": (
            "Welcome to the airport! Here is the real-time flight departures and terminal information board. "
            "The American Airlines flight to Miami is currently boarding at Gate B2, and the Iberia flight to Madrid departs on time at 14:30 from Gate A4. "
            "Tap any flight or ask me for terminal assistance!"
        ),
        "accion": "abrir_vuelos",
        "si_siguiente": None,
    },
    {
        "id": "qr_casita_blanca",
        "patrones": [r"\b(qr.*(casita|white house|little white)|discount.*(casita|white house)|coupon.*(casita|white house)|(casita|white house).*(qr|discount))\b"],
        "respuesta": (
            "Here is your exclusive 15 percent discount QR code for The Little White House restaurant in San Juan, Puerto Rico, right on my eyes! "
            "Scan it with your phone or mention code ORBIT15 when you visit. "
            "Would you like to hear what traditional dishes to order there?"
        ),
        "accion": "mostrar_qr_casita_blanca",
        "si_siguiente": "mofongo",
    },
    {
        "id": "qr_deleite",
        "patrones": [r"\b(qr.*(deleite|delight|market|grocery)|discount.*(deleite|delight)|(deleite|delight).*qr|delight market|deleite)\b"],
        "respuesta": (
            "Showing your 5 percent discount QR code for Delight Market right on my eyes! "
            "Scan it with your phone or mention code ORBIT5 at checkout. "
            "Would you like to explore more about our hometown in Venezuela?"
        ),
        "accion": "mostrar_qr_deleite",
        "si_siguiente": "lecheria",
    },
    {
        "id": "qr_chocobar",
        "patrones": [r"\b(qr.*(chocobar|chocolate)|discount.*(chocobar|chocolate)|(chocobar|chocolate bar).*qr|chocolate.*qr)\b"],
        "respuesta": (
            "Projecting the official QR code for Cortes Chocolate Bar in Old San Juan right on my eyes! "
            "Scan it with your phone to discover their artisanal Caribbean chocolate menu. "
            "Would you like to hear about Old San Juan's historic forts next?"
        ),
        "accion": "mostrar_qr_chocobar",
        "si_siguiente": "el_morro_pr",
    },
    {
        "id": "qr_hacienda",
        "patrones": [r"\b(qr.*(hacienda|coffee farm|mountain coffee|puerto rican coffee)|(hacienda|coffee farm|mountain coffee).*qr|pomarrosa.*qr|munoz.*qr)\b"],
        "respuesta": (
            "Displaying the QR code for Puerto Rican Mountain Coffee Farm right on my eyes! "
            "Scan it to learn about their shade-grown Arabica tours. "
            "Would you like to hear about Puerto Rico's tropical rainforest next?"
        ),
        "accion": "mostrar_qr_hacienda",
        "si_siguiente": "el_yunque",
    },
    {
        "id": "qr_toroverde",
        "patrones": [r"\b(qr.*(toro|green bull|zipline|adventure)|(toro|green bull|zipline).*qr|discount.*(toro|green bull))\b"],
        "respuesta": (
            "Showing the official QR code for Green Bull Zipline Adventure Park right on my eyes! "
            "Scan it to check out one of the longest ziplines in the world and mountain adventures. "
            "Would you like to explore Puerto Rico's bioluminescent bays next?"
        ),
        "accion": "mostrar_qr_toroverde",
        "si_siguiente": "bahias_biolum",
    },
    {
        "id": "qr_paramo",
        "patrones": [r"\b(qr.*(paramo|andean coffee|venezuelan coffee)|(paramo|andean coffee).*qr)\b"],
        "respuesta": (
            "Projecting the QR code for Paramo Coffee right on my eyes! "
            "Scan it to explore aromatic Venezuelan mountain coffee. "
            "Would you like to hear about Venezuelan corn cakes to pair with your coffee?"
        ),
        "accion": "mostrar_qr_paramo",
        "si_siguiente": "arepas",
    },
    {
        "id": "qr_cacao",
        "patrones": [r"\b(qr.*(cacao|cocoa)|(cacao|cocoa).*qr)\b"],
        "respuesta": (
            "Displaying the QR code for Venezuelan Artisanal Chocolate and Cacao right on my eyes! "
            "Scan it to learn about world-renowned cacao heritage. "
            "Would you like to hear about Angel Falls next?"
        ),
        "accion": "mostrar_qr_cacao",
        "si_siguiente": "salto_angel",
    },
    {
        "id": "qr_canaima",
        "patrones": [r"\b(qr.*(canaima|angel falls|camp)|(canaima|angel falls).*qr)\b"],
        "respuesta": (
            "Showing the official QR code for Angel Falls Camp right on my eyes! "
            "Scan it to explore river expeditions in Canaima National Park. "
            "Would you like to hear about Mount Roraima and the table mountains too?"
        ),
        "accion": "mostrar_qr_canaima",
        "si_siguiente": "roraima_tepuis",
    },
    {
        "id": "qr_source",
        "patrones": [r"\b(qr.*source|source code|github|open source|repository|code qr)\b"],
        "respuesta": (
            "Projecting the QR code for Golden Codex Robotics' source code right on my eyes! "
            "Scan it to inspect our WRO 2026 software architecture and documentation. "
            "Would you like me to explain my Raspberry Pi 5 and MegaPi hardware setup?"
        ),
        "accion": "mostrar_qr_source",
        "si_siguiente": "componentes_hardware",
    },
    {
        "id": "qr_general",
        "patrones": [r"\b(show.*qr|qr code|discount code|promo code|coupons?)\b"],
        "respuesta": (
            "I have live discount QR codes ready to display on my eyes for The Little White House, Delight Market, Cortes Chocolate Bar, Green Bull Zipline Park, Mountain Coffee Farm, Paramo Coffee, and Angel Falls Camp! "
            "Starting with The Little White House's 15 percent discount QR right now—would you like to see another sponsor QR afterward?"
        ),
        "accion": "mostrar_qr_casita_blanca",
        "si_siguiente": "qr_deleite",
    },

    # =========================================================================
    # I. CHARLA AMIGABLE, CHISTES Y PREGUNTAS COTIDIANAS (8)
    # =========================================================================
    {
        "id": "como_estas",
        "patrones": [r"\b(how are you|how is it going|how are you doing|are you okay)\b"],
        "respuesta": (
            "I am feeling super energized and 100 percent charged up today! "
            "I love meeting curious visitors and sharing stories from Venezuela and Puerto Rico. "
            "What would you like to discover together—culture, food, music, or robotics?"
        ),
        "accion": None,
        "si_siguiente": "venezuela_general",
    },
    {
        "id": "buenos_dias",
        "patrones": [r"^(hi|hello|hey|good morning|good afternoon|good evening)\b"],
        "respuesta": (
            "Hello! It is wonderful to see you today! "
            "I am Orbit, ready to share the wonders of Venezuela, Puerto Rico, indigenous languages, and music. "
            "What topic sparks your curiosity first?"
        ),
        "accion": None,
        "si_siguiente": "venezuela_general",
    },
    {
        "id": "gracias_usuario",
        "patrones": [r"\b(thank you|thanks|you are awesome|great job|amazing robot|good job)\b"],
        "respuesta": (
            "You are so welcome—or 'Eturuporï' in Kari'ña and 'Hahom' in Taíno! "
            "Sharing culture and smiles is my favorite thing to do. "
            "Would you like to hear a fun joke or a song before you go?"
        ),
        "accion": None,
        "si_siguiente": "chiste",
    },
    {
        "id": "chiste",
        "patrones": [r"\b(joke|funny|make me laugh)\b"],
        "respuesta": (
            "Why did the Venezuelan empanada cross the road? Because it wanted to meet a Puerto Rican mofongo for dinner! "
            "Would you like to hear a song and watch me dance next?"
        ),
        "accion": None,
        "si_siguiente": "ACCION:reproducir_pr_pop",
    },
    {
        "id": "que_puedes_hacer",
        "patrones": [r"\b(what can you do|your features|capabilities|help me)\b"],
        "respuesta": (
            "I can track your face with 60 FPS animated eyes, answer cultural questions completely offline, teach Kari'ña and Taíno words, display B2B discount QR codes, open Fleet Command telemetry, and dance to 9 real songs! "
            "Would you like to try a song, a QR discount, or a cultural story first?"
        ),
        "accion": None,
        "si_siguiente": "catalogo_musica",
    },
    {
        "id": "de_donde_eres",
        "patrones": [r"\b(where are you from|your country|your hometown)\b"],
        "respuesta": (
            "I come from sunny Lechería in Anzoátegui, Venezuela, created by Golden Codex Robotics, and I am thrilled to celebrate Puerto Rico as our host for WRO 2026! "
            "I carry the warmth of both Caribbean shores inside my memory. "
            "Would you like to hear more about Lechería or Old San Juan?"
        ),
        "accion": None,
        "si_siguiente": "lecheria",
    },
    {
        "id": "comida_favorita",
        "patrones": [r"\b(favorite food|do you eat|do you like food)\b"],
        "respuesta": (
            "Even though I run on lithium batteries instead of snacks, I love talking about crispy Venezuelan arepas and garlicky Puerto Rican mofongo! "
            "Both bring families together around the table with unmistakable Caribbean flavor. "
            "Which one would you rather eat right now—arepas or mofongo?"
        ),
        "accion": None,
        "si_siguiente": "mofongo",
    },
    {
        "id": "idiomas_orbit",
        "patrones": [r"\b(what languages|do you speak spanish|how many languages)\b"],
        "respuesta": (
            "Right now in dedicated offline mode I speak clear American English with my Kokoro Echo voice, and I can also teach you ancestral Kari'ña and Taíno greetings! "
            "When connected online, I switch seamlessly between English and Spanish too. "
            "Would you like to learn how to say 'hello' in Kari'ña and Taíno?"
        ),
        "accion": None,
        "si_siguiente": "hola_karina_taino",
    },
]

# Índice rápido por id para continuaciones ("yes" / "sure")
INDICE_BANCO_POR_ID = {item["id"]: item for item in BANCO_PREGUNTAS_LOCAL}
