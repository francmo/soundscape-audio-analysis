"""Costanti centralizzate. Cambiare qui una volta per avere l'effetto su tutti i moduli."""
import os
from pathlib import Path

# Path di base
SKILL_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = SKILL_ROOT / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
REFERENCES_DIR = SKILL_ROOT / "references"
PROFILES_DIR = REFERENCES_DIR / "grm_profiles"
TEMPLATES_DIR = SKILL_ROOT / "templates"
# v0.22.1: firma dei report PDF, una riga di testo. Senza il file i report
# escono senza autore. Sta fuori dal repository (.gitignore).
AUTHOR_FILE = SKILL_ROOT / "author.txt"
TESTS_DIR = SKILL_ROOT / "tests"

# Audio defaults
SR_ANALYSIS = 22050
SR_SEMANTIC = 16000
SR_HUM = 8000
N_FFT_ANALYSIS = 4096
N_FFT_HUM = 16384
HOP_LENGTH = 1024

# Governo dei thread CPU (v0.19.1, addendum performance 12/07/2026).
# 0 = auto: max(4, core fisici - 4), lascia respiro al sistema durante i run
# lunghi. Il cap viene applicato da runtime.apply_thread_caps() all'avvio
# della pipeline (env BLAS/OpenMP + torch.set_num_threads). Un valore
# esplicito > 0 forza quel numero di thread.
CPU_THREADS = 0
# Modalita' a basso impatto (--low-impact): thread ridotti e priorita' di
# processo abbassata (nice +10), per far convivere un run di corpus lungo
# col lavoro interattivo senza saturare la macchina.
LOW_IMPACT_THREADS = 4
LOW_IMPACT_NICE = 10

# Decimazione dei grafici (v0.19.1). Oltre queste colonne l'immagine non
# guadagna nulla (un PNG a dpi 130 largo 12 pollici ha ~1560 px) e matplotlib
# alloca GB su file lunghi (85 M punti per 64 min a 22050 Hz).
PLOT_WAVEFORM_MAX_COLS = 4000
PLOT_SPECTROGRAM_MAX_FRAMES = 4000

# Hum check
HUM_TARGET_HZ = [50, 60, 100, 120, 150, 180]
HUM_PEAK_BW = 2.0
HUM_BASELINE_BANDS = [(30, 45), (70, 95)]
HUM_VERDICT_THRESHOLDS = {"trascurabile": 10.0, "presente": 20.0}

# Hum context (v0.5.1): evita falsi positivi su materiale musicale tonale.
# Quando flatness e' sotto soglia E top-1 PANNs e' uno strumento musicale con
# score alto, marchiamo i picchi hum come "probabile componente armonica
# strumentale" senza cambiare il verdict numerico (che resta il dato grezzo).
HUM_CONTEXT_FLATNESS_MAX = 0.05
HUM_CONTEXT_CLASSIFIER_SCORE_MIN = 0.5
MUSICAL_INSTRUMENT_LABELS = {
    # Strumenti con spettro armonico puro o prevalentemente tonale (AudioSet)
    "Music", "Musical instrument", "Orchestra", "Classical music",
    "Flute", "Clarinet", "Saxophone", "Oboe", "Bassoon",
    "Wind instrument, woodwind instrument", "Brass instrument",
    "Trumpet", "Trombone", "French horn", "Tuba",
    "Violin, fiddle", "Cello", "Double bass", "Viola",
    "String (musical instrument)", "Bowed string instrument",
    "Plucked string instrument", "Harp",
    "Guitar", "Acoustic guitar", "Electric guitar", "Bass guitar",
    "Mandolin", "Banjo", "Ukulele",
    "Piano", "Electric piano", "Keyboard (musical)",
    "Organ", "Electronic organ", "Hammond organ", "Pipe organ",
    "Synthesizer", "Sampler", "Theremin",
    "Harpsichord", "Accordion", "Harmonica",
    "Bell", "Church bell", "Chime", "Tubular bells",
    "Singing", "Choir", "Chant", "Mantra",
    "Vocal music", "A capella",
    "Drum kit", "Snare drum", "Bass drum", "Timpani",
    "Xylophone", "Marimba, xylophone", "Vibraphone", "Glockenspiel",
}

# Livelli
CLIPPING_THRESHOLD = 0.999
DC_OFFSET_THRESHOLD = 0.005
LUFS_SEMANTIC_PRECHECK = -45.0
LUFS_SEMANTIC_TARGET = -23.0
LUFS_PODCAST_TARGET = -16.0

# Bande Schafer
SCHAFER_BANDS = [
    ("Sub-bass", 20, 60),
    ("Bass", 60, 250),
    ("Low-mid", 250, 500),
    ("Mid", 500, 2000),
    ("High-mid", 2000, 4000),
    ("Presence", 4000, 6000),
    ("Brilliance", 6000, 20000),
]

# Semantica (classificatore)
SEMANTIC_BACKEND = "panns"  # "panns" (default v0.2) | "yamnet" (legacy)
SEMANTIC_DEVICE = "auto"    # "auto" | "mps" | "cpu" | "cuda"

# v0.19.2 (A3 addendum performance): dimensione batch per l'inferenza
# PANNs/CLAP sui chunk da 10 s. batch=1 era il collo di bottiglia su MPS
# (il costo di dispatch per chiamata domina sui file lunghi: 385 forward
# sequenziali per 64 minuti). I modelli sono in eval mode (BatchNorm su
# running stats): gli score per chunk non dipendono dal batch.
INFERENCE_BATCH_SIZE = 8

# YAMNet (legacy)
YAMNET_URL = "https://tfhub.dev/google/yamnet/1"
YAMNET_CHUNK_SECONDS = 60
YAMNET_FRAME_HOP_S = 0.48

# PANNs
PANNS_CHECKPOINT_URL = "https://zenodo.org/records/3987831/files/Cnn14_mAP%3D0.431.pth?download=1"
PANNS_CHECKPOINT_BYTE = 327_428_481  # Zenodo 3987831, letto il 24/12/2026
PANNS_SR = 32000

# CLAP auto-tagging (v0.2.1)
CLAP_MODEL_NAME = "music_audioset_epoch_15_esc_90.14"
CLAP_CHECKPOINT_URL = "https://huggingface.co/lukewys/laion_clap/resolve/main/music_audioset_epoch_15_esc_90.14.pt"
CLAP_CHECKPOINT_BYTE = 2_352_471_003  # Hugging Face, letto il 24/12/2026
CLAP_SEGMENT_S = 10.0
CLAP_TOP_K = 3

# Speech transcription (v0.5.0)
WHISPER_MODEL = "large-v3"
WHISPER_COMPUTE_TYPE = "int8"
WHISPER_DEVICE = "cpu"  # CTranslate2 non supporta MPS; NEON SIMD su Apple Silicon da' ~15x realtime
WHISPER_BEAM_SIZE = 5
WHISPER_LANG_DETECT_SEGMENTS = 3  # 90 s per mitigare audio multilingua
WHISPER_LANG_CONF_WARN = 0.85  # warning se language_probability sotto soglia
WHISPER_SR = 16000  # sample rate richiesto da Whisper e Silero VAD

# Silero VAD (v0.5.0)
SILERO_VAD_THRESHOLD = 0.5
SILERO_VAD_MIN_SPEECH_MS = 250
SILERO_VAD_MIN_SILENCE_MS = 250
SILERO_VAD_MIN_TOTAL_SPEECH_S = 2.0  # soglia per saltare Whisper (risparmia ~1.2 GB RAM)

# Speech suggerimento automatico stderr (v0.5.0)
SPEECH_SUGGEST_DOMINANT_PCT = 25.0  # soglia PANNs top_dominant_frames per suggerire --speech

# v0.13.0 (Intervento C dossier P&T): auto-attivazione di --speech quando
# PANNs rileva Speech dominante in >= 80% dei top_dominant_frames. Caso scuola:
# B v2 bar Mamo' 83.33% Speech dominante, file dove la trascrizione e'
# concretamente utile per la lettura compositiva. Sopra questa soglia la
# trascrizione viene attivata automaticamente; resta possibile inibirla con
# --no-speech per controllo esplicito. La soglia "soft" (25%) continua a
# generare il suggerimento stderr nella fascia intermedia 25-80%.
SPEECH_AUTO_DOMINANT_PCT = 80.0

# Traduzione via claude -p (v0.5.0). Dal 29/11/2026 è spenta di default, perché manda il testo
# trascritto a un servizio cloud. Si accende per una singola esecuzione con la variabile
# d'ambiente SOUNDSCAPE_TRADUZIONE_CLOUD=1.
TRANSLATION_CLOUD_ENABLED = os.environ.get("SOUNDSCAPE_TRADUZIONE_CLOUD", "") == "1"
TRANSLATION_MODEL = "claude-haiku-4-5"
TRANSLATION_TIMEOUT_S = 120
TRANSLATION_CHUNK_THRESHOLD_CHARS = 8000
TRANSLATION_CHUNK_SIZE_CHARS = 6000
TRANSLATION_CHUNK_OVERLAP_CHARS = 500

# PDF Dialoghi trascritti (v0.5.0)
TRANSCRIPT_PDF_MAX_CHARS = 2000  # soglia inline nel PDF, oltre esporta .txt companion

# CLAP allucinazioni speech-related (v0.5.1): marca i tag con keyword di voce
# come likely_hallucination quando PANNs non rileva voce. Evita "Discussione di
# vicini" su drone ambient privo di parlato.
HALLUCINATION_SPEECH_SCORE_MAX = 0.10
HALLUCINATION_SPEECH_DOMINANT_PCT_MAX = 5.0
SPEECH_KEYWORDS_IT = {
    "voce", "voci", "vociare", "discussione", "dialogo", "dialogare",
    "parla", "parlato", "parlante", "interlocutore", "interlocutori",
    "canto", "cantata", "cantato", "canta", "coro", "corale",
    "preghiera", "preghiere", "sussurrata", "spiega", "spiegare",
    "venditore", "venditori", "grida", "gridano", "voci di",
    "discussione di vicini", "vociare di",
}

# v0.20.0 (P2 addendum heritage, lezione 4): gate di dominio interpretativo
# per indici ecoacustici e mappature Krause. Scatta quando il top-1 PANNs e'
# una classe antropofonica di palinsesto (Music/Speech) con score almeno
# DOMAIN_GATE_TOP_SCORE_MIN e nessuna label naturale (bio o geofonia) supera
# DOMAIN_GATE_NATURE_SCORE_MIN nei top globali. Non altera i valori: annota.
DOMAIN_GATE_ANTHROPO_TOP = {"Music", "Speech"}
DOMAIN_GATE_TOP_SCORE_MIN = 0.15
DOMAIN_GATE_NATURE_SCORE_MIN = 0.05
# Label AudioSet di supporto naturale: biofonia (animali) e geofonia
# (acqua, vento, pioggia). Se una di queste e' presente il materiale non e'
# palinsesto puro e gli indici restano nel loro dominio interpretativo.
NATURE_SUPPORT_LABELS = {
    # biofonia
    "Animal", "Wild animals", "Bird", "Bird vocalization, bird call, tweet",
    "Chirp, tweet", "Bird flight, flapping wings", "Pigeon, dove", "Crow",
    "Owl", "Fowl", "Insect", "Cricket", "Mosquito", "Fly, housefly",
    "Bee, wasp, etc.", "Frog", "Croak", "Livestock, farm animals, working animals",
    "Canidae, dogs, wolves", "Rodents, rats, mice", "Dog", "Bark", "Cat",
    "Meow", "Sheep", "Goat", "Cattle, bovinae", "Roaring cats (lions, tigers)",
    # geofonia
    "Wind", "Rustling leaves", "Wind noise (microphone)", "Rain", "Raindrop",
    "Rain on surface", "Thunderstorm", "Thunder", "Water", "Stream",
    "Waterfall", "Ocean", "Waves, surf", "Gurgling",
}

# v0.20.0 (lezione 9 addendum heritage): soglie di avviso del valutatore di
# vocabolari `vocab-eval` sulla concentrazione delle predizioni top-1.
# L'effetto calamita misurato sul campo: un vocabolario che spinge il 58%
# dei campioni cantabili su una sola classe con precisione 9%. Quota della
# classe modale sopra la soglia, o entropia normalizzata sotto, produce un
# WARNING esplicito (mai silenzioso, mai bloccante).
VOCAB_EVAL_MODAL_SHARE_WARN = 0.50
VOCAB_EVAL_ENTROPY_NORM_WARN = 0.60

# v0.20.0 (lezione 2 addendum heritage): la guardia anti-allucinazione
# riconosceva i prompt vocali solo in italiano, quindi un vocabolario utente
# in inglese ("a male voice reciting...") la attraversava in silenzio.
# Keyword inglesi con match per sottostringa come la lista italiana; scelte
# per evitare collisioni note ("song" matcherebbe "birdsong", "vocal"
# matcherebbe "bird vocalizations", quindi restano fuori).
SPEECH_KEYWORDS_EN = {
    "voice", "voices", "vocals", "vocal music", "spoken", "speech",
    "speaking", "talking", "conversation", "dialogue", "narrat", "recit",
    "chant", "singing", "sings", "sung", "choir", "chorus", "choral",
    "a cappella", "prayer", "praying", "sermon", "preach", "whisper",
    "people talking", "crowd chatter",
}

# Filtro geo-specificita' (v0.5.2): tag CLAP che contengono keyword di luoghi
# italo-specifici vengono marcati con flag `geo_specific=True` su materiale
# non identificato come italiano. Il flag e' separato da `likely_hallucination`:
# segnala "tag potenzialmente fuori contesto geografico", non hallucination
# certa. Emerso dal feedback su Presque Rien N°1 (Croazia) classificato come
# "borgo medievale italiano" e "cicale del sud Italia".
LOCATION_SPECIFIC_KEYWORDS_IT = {
    "italian", "italia", "italiana", "italiano", "italiani",
    "marchigian", "toscan", "siciliana", "siciliano", "napolet",
    "veneto", "veneta", "lombard", "romana", "romano", "fiorentin",
    "AFAM", "conservatorio italiano", "borgo medievale", "italianita",
    "campanile di paese", "barocca", "gregoriano", "afam",
    "dialetto locale", "in dialetto", "parlato italiano",
    "centro storico italiano", "ecomuseo rurale",
    "fiera paesana", "osteria pomeridiana",
    "bar italiano", "moka", "trituratore per pasta", "caffettiera",
    "campane di chiesa", "piazza italiana", "via",
}

# CLAP categorie "marcate" (v0.14, INT-1 dossier P&T): categorie geograficamente
# remote o storico-sociali che il modello CLAP italiano tende ad allucinare su
# materiale ordinario. Casi documentati: B "Registrazione d'archivio di
# manifestazione del Sessantotto" (0.355) su voci di bar; C "Villaggio
# nordico costiero" (0.308) e "Porto peschereccio croato" (0.302) su una finestra
# di Macerata. Un prompt di queste categorie con score sotto
# MARKED_HALLUCINATION_SCORE_MAX viene marcato likely_hallucination. Se almeno
# MARKED_CONCENTRATION_MIN_COUNT dei primi MARKED_CONCENTRATION_TOP_N prompt sono
# marcati, scatta thematic_overconcentration (auto-rinforzo per accumulo,
# relazione critica C).
MARKED_HALLUCINATION_CATEGORIES = frozenset({
    "paesaggi nordici",
    "paesaggi artici",
    "paesaggi anglosassoni",
    "paesaggi dalmati e adriatici",
    "paesaggi europei orientali",
    "paesaggi urbani internazionali",
    "soundscape politico urbano",
    "performance multimediale",
})
MARKED_HALLUCINATION_SCORE_MAX = 0.40
MARKED_CONCENTRATION_TOP_N = 5
MARKED_CONCENTRATION_MIN_COUNT = 2

# NDSI caveat ambienti idrici (v0.14, INT-5 dossier P&T): l'NDSI band-based
# legge l'energia 2-8 kHz come "biofonia"; quando quella banda e' occupata
# dall'acqua (doccia, rubinetto, ruscello) e la biofonia animale e' debole,
# l'NDSI alto e' un artefatto. Caso A: NDSI 0.711 su scroscio doccia.
NDSI_CAVEAT_MIN = 0.3  # solo su NDSI nettamente biofonico
NDSI_WATER_MIN = 0.10  # supporto PANNs minimo per "acqua dominante"
NDSI_WATER_LABELS = (
    "Water", "Water tap, faucet", "Stream", "Waterfall", "Liquid",
    "Gurgling", "Sink (filling or washing)", "Bathtub (filling or washing)",
    "Pour", "Drip",
)
NDSI_BIOPHONY_LABELS = (
    "Bird", "Animal", "Insect", "Cricket",
    "Bird vocalization, bird call, bird song", "Chirp, tweet",
    "Wild animals", "Frog", "Owl",
)

# Narrativa (v0.14, INT-4 dossier P&T): etichette PANNs ad alto tasso di falso
# positivo su transienti percussivi (zoccoli/tacchi/motore ritmico letti come
# cavallo). Citate nella narrativa solo se nettamente dominanti, per non
# alimentare l'inferenza "trazione animale". Casi: C (taglia erba, Horse
# picco 0.287), B (tacchi della signora, Clip-clop 0.40).
NARRATIVE_FP_PRONE_PANNS_LABELS = frozenset({"Horse", "Clip-clop"})
NARRATIVE_FP_PRONE_MIN_CITE = 0.50

# CLAP plausibility check deterministico (v0.6.6): pre-filtro sui tag CLAP
# sistematicamente allucinati emersi dal confronto blind corpus Nottoli.
# Per ciascun pattern, se i PANNs "supporto" sono sotto le soglie, il tag
# viene marcato `plausibility: "low"`; se sono moderati, `medium`; altrimenti
# `high` (o nessun flag, che equivale a high). Differisce da
# `likely_hallucination` (binario, specifico su voce) perche' usa una scala
# a tre livelli. Embrione della v0.7.0 plausibility check completa, limitato
# a 5 pattern ad alto tasso di falso positivo documentati.
#
# Ogni pattern e' una tupla: (keyword_any, panns_any, threshold_low,
# threshold_medium, reason_template).
# - keyword_any: sottostringhe case-insensitive da cercare nel prompt CLAP.
#   Se almeno una matcha, il pattern si applica.
# - panns_any: label AudioSet che fungono da "supporto empirico" per il
#   pattern. Si prende il max score fra queste label in PANNs top_global
#   e si confronta con le soglie.
# - threshold_low: sotto questo score il tag e' plausibility=low.
# - threshold_medium: fra low e medium. Sopra medium, plausibility=high.
# - reason_template: stringa con placeholder {score} e {labels}.
PLAUSIBILITY_PATTERNS = (
    {
        "name": "acqua",
        "keywords": ("acqua del rubinetto", "rubinetto", "fontana pubblica",
                     "sgorga da fontana", "goccia d'acqua che cade"),
        "panns_any": ("Water", "Stream", "Liquid", "Gurgling",
                      "Drip", "Pour", "Waterfall", "Ocean"),
        "threshold_low": 0.03,
        "threshold_medium": 0.08,
        "reason": "prompt idrico specifico",
    },
    {
        "name": "preghiera",
        "keywords": ("preghiera collettiva", "processione religiosa",
                     "liturgia", "preghiera sussurrata"),
        "panns_any": ("Choir", "Chant", "Religious music",
                      "Mantra", "Hymn", "Speech"),
        "threshold_low": 0.02,
        "threshold_medium": 0.08,
        "reason": "prompt liturgico sacro",
    },
    {
        "name": "spiaggia_mediterranea",
        "keywords": ("spiaggia mediterranea", "onde leggere",
                     "mare calmo con onde", "sciabordio"),
        "panns_any": ("Ocean", "Water", "Wind", "Waves, surf"),
        "threshold_low": 0.03,
        "threshold_medium": 0.07,
        "reason": "prompt costiero marino",
    },
    {
        # v0.14 (INT-3 dossier P&T): specie animale specifica. Il supporto
        # generico Animal/Bird non basta per plausibility "high": serve un match
        # PANNs specifico del gallo. Caso C: "Gallo che canta all'alba in
        # villaggio costiero" prendeva "high" solo da Bird/Animal 0.276.
        # Deve precedere "biofonia_insetti" (il loop si ferma al primo match).
        "name": "gallo_specie_specifica",
        "keywords": ("gallo che canta", "gallo all'alba", "gallo"),
        "panns_specific": ("Crowing, cock-a-doodle-doo", "Chicken, rooster",
                           "Fowl", "Cluck"),
        "panns_any": ("Bird", "Animal",
                      "Bird vocalization, bird call, bird song",
                      "Chirp, tweet", "Wild animals", "Domestic animals, pets"),
        "threshold_low": 0.03,
        "threshold_medium": 0.08,
        "reason": "prompt di specie animale specifica (gallo)",
    },
    {
        "name": "biofonia_insetti",
        "keywords": ("insetti in texture densa", "grilli nella sera",
                     "cicale in campagna", "canto di uccelli",
                     "cinguettio", "cinghiale", "gallo che canta",
                     "gufo notturno", "dawn chorus"),
        "panns_any": ("Cricket", "Insect", "Animal", "Bird",
                      "Bird vocalization, bird call, bird song",
                      "Chirp, tweet", "Wild animals", "Owl", "Crow"),
        "threshold_low": 0.03,
        "threshold_medium": 0.08,
        "reason": "prompt biofonico animale",
    },
    {
        "name": "treno",
        "keywords": ("treno regionale", "treno ad alta velocita",
                     "stazione ferroviaria", "treno in arrivo"),
        "panns_any": ("Train", "Rail transport", "Railroad car, train wagon",
                      "Train horn", "Train whistle", "Train wheels squealing"),
        "threshold_low": 0.04,
        "threshold_medium": 0.10,
        "reason": "prompt ferroviario",
    },
    {
        "name": "aspirapolvere_domestico",
        "keywords": ("aspirapolvere", "phon per capelli",
                     "rasoio elettrico", "trituratore", "frullatore"),
        "panns_any": ("Vacuum cleaner", "Mechanisms", "Engine",
                      "Machinery", "Domestic sounds, home sounds"),
        "threshold_low": 0.02,
        "threshold_medium": 0.06,
        "reason": "prompt elettrodomestico",
    },
    {
        "name": "scrittura_tastiera",
        "keywords": ("scrittura su tastiera", "tastiera di computer",
                     "digitazione su computer", "tastiera digitale"),
        "panns_any": ("Typing", "Computer keyboard",
                      "Keyboard (musical)", "Click"),
        "threshold_low": 0.02,
        "threshold_medium": 0.06,
        "reason": "prompt digitazione",
    },
    {
        "name": "pianto_infantile",
        "keywords": ("pianto infantile", "lallazione infantile",
                     "bambino che piange", "neonato"),
        "panns_any": ("Baby cry, infant cry", "Crying, sobbing",
                      "Child speech, kid speaking", "Whimper", "Wail, moan"),
        "threshold_low": 0.02,
        "threshold_medium": 0.06,
        "reason": "prompt infantile",
    },
    {
        "name": "grandine_impulsi",
        "keywords": ("grandine che cade", "grandinata",
                     "grandine su superficie"),
        "panns_any": ("Hail", "Ice", "Rain on surface", "Patter", "Pour"),
        "threshold_low": 0.02,
        "threshold_medium": 0.06,
        "reason": "prompt grandine impulsivo",
    },
    {
        "name": "porta_legno",
        "keywords": ("porta di legno che si apre", "porta che si chiude",
                     "porta cigolante", "uscio di legno"),
        "panns_any": ("Door", "Creak", "Squeak", "Slam", "Wood"),
        "threshold_low": 0.02,
        "threshold_medium": 0.06,
        "reason": "prompt porta legno",
    },
    {
        "name": "veicoli_specifici",
        "keywords": ("motocicletta sportiva", "automobile che frena",
                     "auto da corsa", "clacson di auto",
                     "motorino che passa"),
        "panns_any": ("Motorcycle", "Car", "Race car, auto racing",
                      "Motor vehicle (road)", "Vehicle horn",
                      "Skidding", "Tire squeal"),
        "threshold_low": 0.03,
        "threshold_medium": 0.08,
        "reason": "prompt veicolo specifico",
    },
)

# Mapping delle label AudioSet (PANNs) verso categorie Krause (v0.6.6).
# Usato da `aggregate_academic_hints` per produrre `krause_cross_check`, stima
# indipendente della distribuzione Krause derivata dai frame dominanti PANNs,
# separata dal calcolo CLAP-based. Serve a rilevare inconsistenze fra le due
# stime (es. Sud di Risset: NDSI +0.516 biofonico, ma Krause hint CLAP-based
# 4% biofonia per dominanza di prompt antropofonici nella top-10). Le
# categorie coprono solo label ad alto segnale: molte label AudioSet
# ("Music", "Speech") sono genericamente antropofoniche ma vengono classificate
# con cautela. Label sconosciute cadono in "mista" di default.
PANNS_LABEL_TO_KRAUSE = {
    # Biofonia (animali, insetti, uccelli, fauna)
    "Animal": "biofonia",
    "Bird": "biofonia",
    "Bird vocalization, bird call, bird song": "biofonia",
    "Chirp, tweet": "biofonia",
    "Cricket": "biofonia",
    "Insect": "biofonia",
    "Owl": "biofonia",
    "Crow": "biofonia",
    "Wild animals": "biofonia",
    "Dog": "biofonia",
    "Cat": "biofonia",
    "Horse": "biofonia",
    "Cow": "biofonia",
    "Chicken, rooster": "biofonia",
    "Wolf": "biofonia",
    "Pigeon, dove": "biofonia",
    "Duck": "biofonia",
    "Cattle, bovinae": "biofonia",
    "Pig": "biofonia",
    "Sheep": "biofonia",
    "Frog": "biofonia",
    "Bee, wasp, etc.": "biofonia",
    "Mosquito": "biofonia",
    "Fly, housefly": "biofonia",
    "Whale vocalization": "biofonia",
    "Goat": "biofonia",
    # Geofonia (elementi naturali non biologici)
    "Water": "geofonia",
    "Stream": "geofonia",
    "Ocean": "geofonia",
    "Wind": "geofonia",
    "Thunder": "geofonia",
    "Thunderstorm": "geofonia",
    "Rain": "geofonia",
    "Rain on surface": "geofonia",
    "Fire": "geofonia",
    "Crackle": "geofonia",  # spesso fuoco
    "Waves, surf": "geofonia",
    "Waterfall": "geofonia",
    "Gurgling": "geofonia",
    "Drip": "geofonia",
    # Antropofonia (voce umana + musica + macchine + urbano)
    "Speech": "antropofonia",
    "Male speech, man speaking": "antropofonia",
    "Female speech, woman speaking": "antropofonia",
    "Child speech, kid speaking": "antropofonia",
    "Singing": "antropofonia",
    "Choir": "antropofonia",
    "Chant": "antropofonia",
    "Humming": "antropofonia",
    "Narration, monologue": "antropofonia",
    "Shout": "antropofonia",
    "Crowd": "antropofonia",
    "Laughter": "antropofonia",
    "Cheering": "antropofonia",
    "Applause": "antropofonia",
    "Music": "antropofonia",
    "Musical instrument": "antropofonia",
    "Vehicle": "antropofonia",
    "Car": "antropofonia",
    "Train": "antropofonia",
    "Rail transport": "antropofonia",
    "Boat, Water vehicle": "antropofonia",
    "Aircraft": "antropofonia",
    "Motor vehicle (road)": "antropofonia",
    "Engine": "antropofonia",
    "Traffic noise, roadway noise": "antropofonia",
    "Machinery": "antropofonia",
    "Inside, small room": "antropofonia",
    "Inside, large room or hall": "antropofonia",
    "Environmental noise": "antropofonia",
    "Outside, urban or manmade": "antropofonia",
    "Race car, auto racing": "antropofonia",
    "Run": "antropofonia",
}

# Narrativa (v0.2.2)
NARRATIVE_WINDOW_S = 30.0
NARRATIVE_MODE_DEFAULT = "full"  # "full" | "summary" | "none"

# v0.12.6 (P4 caso A): soglie PANNs differenziate per profilo narrativo.
# `acousmatic` (default storico): filtro 0.15 - solo presenze plausibili o
# marcate (adatto a brani acusmatici dove la classificazione PANNs e' spesso
# rumorosa).
# `didactic`: filtro 0.03 - cita anche le tenui presenze, importanti su
# registrazioni domestiche didattiche dove eventi puntuali (cane, motore,
# forchetta) hanno score 0.03-0.15 ma sono drammaturgicamente rilevanti.
NARRATIVE_PROFILE_THRESHOLDS = {
    "acousmatic": {
        "panns_min_cite": 0.15,
        "panns_tenue": 0.15,
        "panns_plausibile": 0.40,
        "include_onset_timestamps": False,
    },
    "didactic": {
        "panns_min_cite": 0.03,
        "panns_tenue": 0.15,
        "panns_plausibile": 0.40,
        "include_onset_timestamps": True,
    },
}

# Auto-detection profilo narrativo (P4 caso A):
# - durata < 5 minuti
# - flatness > 0.1 (non puramente tonale-acusmatico)
# - PANNs top-1 contiene una label "domestica" o "ambiente quotidiano"
# Default: profile auto -> didactic se le tre coincidono, acousmatic altrimenti.
NARRATIVE_AUTO_MAX_DURATION_S = 300.0
NARRATIVE_AUTO_MIN_FLATNESS = 0.10
NARRATIVE_AUTO_DOMESTIC_LABELS = {
    "Inside, small room", "Domestic sounds, home sounds", "Bathroom sounds",
    "Sink (filling or washing)", "Water tap, faucet", "Bathtub (filling or washing)",
    "Toilet flush", "Frying (food)", "Microwave oven", "Door", "Sliding door",
    "Cupboard open or close", "Drawer open or close", "Cutlery, silverware",
    "Chopping (food)", "Vacuum cleaner", "Television",
}

# Narrativa delta-based (v0.6.0): la prima finestra ha descrizione completa,
# le successive vengono descritte solo se almeno una di queste feature
# cambia significativamente rispetto alla finestra precedente. Le finestre
# senza delta vengono accumulate come "plateau" con una sola riga finale.
# Driver: bug del v0.5.x in cui le feature timbriche globali erano ripetute
# identiche in 40+ blocchi (audio6_report.pdf pp. 14-21).
NARRATIVE_DELTA_CENTROID_PCT = 0.15  # +/- 15% sul centroide
NARRATIVE_DELTA_FLATNESS_PCT = 0.30  # +/- 30% sulla flatness
NARRATIVE_DELTA_RMS_DB = 6.0  # +/- 6 dB sul RMS

# Segmentazione strutturale (v0.6.0): identifica sezioni significative del
# brano via changepoint detection deterministico su gradiente di feature
# multidimensionali per finestra (RMS, centroide, flatness, top-1 PANNs/CLAP).
STRUCTURE_WINDOW_S = 10.0  # finestra di analisi (allineata a CLAP)
STRUCTURE_MIN_SECTIONS = 2  # almeno 2 sezioni anche su file omogenei
STRUCTURE_MAX_SECTIONS = 8  # massimo 8 sezioni anche su file frammentati
STRUCTURE_MIN_SECTION_DURATION_S = 30.0  # min distance fra confini consecutivi
STRUCTURE_GRADIENT_THRESHOLD_MAD_K = 2.0  # soglia adattiva: mediana + K*MAD

# v0.12.6 (P3 caso A): soglie di confidenza sul `dominant_panns` di una
# sezione, basate sulla durata. Sotto 2s la classificazione PANNs e' costruita
# su 0-1 frame e statisticamente inaffidabile; fra 2 e 5s richiede cautela;
# oltre 5s la dominante e' robusta. Driver: caso S5 A (0.74s) classificato
# come "Music" per impulso meccanico con coda armonica.
STRUCTURE_PANNS_CONF_LOW_MAX_S = 2.0
STRUCTURE_PANNS_CONF_MEDIUM_MAX_S = 5.0

# v0.12.6 (P5 caso A): sub-segmentazione interna di sezioni geofoniche/
# biofoniche lunghe quando i PANNs sub-class variano nel tempo. Driver: S3
# A 80s collassa doccia (Water tap dominante) + lavandino (Sink
# dominante) in un'unica sezione "Acqua continua".
SUBSEGMENT_FAMILIES = ("geofonia", "biofonia")  # solo su queste famiglie
SUBSEGMENT_MIN_PARENT_DURATION_S = 30.0  # solo se la sezione padre dura >= 30s
SUBSEGMENT_JACCARD_CUT_MAX = 0.5  # se Jaccard top-3 fra finestre adiacenti < 0.5, possibile cut
SUBSEGMENT_PANNS_TOP3_SCORE_MIN = 0.05  # ignora label PANNs sotto questa soglia nel top-3
SUBSEGMENT_MAX_PER_PARENT = 3  # max sub-sezioni per ogni sezione padre
# Mappa colori per la timeline grafica (per categoria Krause dominante)
STRUCTURE_TIMELINE_COLORS = {
    "biofonia": "#2e7d32",  # verde scuro
    "antropofonia": "#ef6c00",  # arancio
    "geofonia": "#1565c0",  # blu
    "mista": "#6a1b9a",  # viola
    "silenzio": "#757575",  # grigio
}

# Corpus report (v0.3.0)
GOLDEN_REPORTS_DIR = REFERENCES_DIR / "golden_reports"
GOLDEN_VILLA_FICANA = GOLDEN_REPORTS_DIR / "REPORT_ANALISI_villa_ficana.md"
CORPUS_REPORT_MODEL = "opus"
# v0.19.3 (C1 addendum performance): 300 s erano strutturalmente stretti per
# un compito che legge 11 file e scrive 2000-4000 parole (run 12/07: doppio
# timeout, PDF senza sintesi). Stessa lezione della v0.6.2 sull'agente.
# Il retry raddoppia il timeout e ricade sul modello di riserva.
CORPUS_REPORT_TIMEOUT_S = 900
CORPUS_REPORT_FALLBACK_MODEL = "sonnet"
CORPUS_CONFIRM_THRESHOLD_FILES = 10
CORPUS_CONFIRM_THRESHOLD_MINUTES = 30
# v0.19.3 (C5): coefficienti della stima di durata mostrata prima della
# conferma. Calibrati sul run reale del 12/07 su M4 (~0,08-0,10x la durata
# dell'audio con pipeline v0.19.x; 0,12 prudente) + costo fisso per file
# (load modelli, grafici) + sintesi claude. La formula storica
# (durata x 1,2 + 2) sovrastimava di ~10 volte.
CORPUS_EST_AUDIO_FACTOR = 0.12
CORPUS_EST_PER_FILE_MIN = 0.4
CORPUS_EST_SYNTH_MIN = 8.0

# Onset density
ONSET_DENSITY_SPARSE = 0.5
ONSET_DENSITY_DENSE = 2.0

# Hi-Fi / Lo-Fi
HIFI_DR_HIGH = 25.0
HIFI_DR_MID = 15.0
HIFI_FLATNESS_MAX = 0.3

# v0.13.0 (P3 caso B): Hi-Fi/Lo-Fi per sezione strutturale (Intervento A
# dell'addendum dossier P&T 22/05/2026). Un soundscape con marcata variabilita'
# strutturale (bar Mamo' 00:03-00:30 canzone distinguibile vs 01:00 chiacchiericcio
# infittito) merita una lettura locale e non solo globale. Il calcolo riusa
# categoria_hifi su slice di waveform per ciascuna sezione di structure.sections.
HIFI_LOFI_PER_SECTION = True

# v0.13.0 (P4 caso B): alert sub-bass+bass anomalo (Intervento B).
# Quando la somma delle bande Sub-bass + Bass supera la soglia, plausibile
# artefatto di handling/microfono mobile/vibrazione del piano d'appoggio.
# Caso scuola: B iPhone 8 in mano + appoggiato -> Sub-bass 41.48 +
# Bass 40.66 = 82.14%. Soglia conservativa 60% per evitare falsi positivi su
# soundscape genuinamente low-energy.
BANDS_SCHAFER_ALERT_LOW_SUM_PCT = 60.0

# v0.13.0 (P5 + P6 caso B): signature_label a 4 dimensioni e soglie
# tonale piu' fini (Intervento D). Le sezioni strutturali ricevevano etichette
# ripetute (S1/S2 entrambe "antropofonia moderata tonale") perche' il template
# combinava 3 dimensioni a basso numero di valori discreti. Espansione a 4
# dimensioni: krause x intensita x centroide_banda x onset_density.
#
# Soglie centroide_banda (4 fasce): aggregate dalle bande Schafer.
SIGNATURE_CENTROID_BAND_SCURO_MAX_HZ = 250.0
SIGNATURE_CENTROID_BAND_MEDIO_MAX_HZ = 1000.0
SIGNATURE_CENTROID_BAND_CHIARO_MAX_HZ = 4000.0
# Sopra 4000 Hz: brillante.
#
# Soglie tonale fini (pattern 6): sotto 0.005 "molto tonale", 0.005-0.015
# "moderatamente tonale", 0.015-0.05 "tonale", 0.05-0.2 "tendenzialmente
# tonale", 0.2-0.5 "misto", >=0.5 "molto rumoroso". Soglie applicate sia in
# narrative._describe_spectrum sia in structure._label_section_signature
# (per coerenza fra blocco narrativo e tabella sezioni).
FLATNESS_MOLTO_TONALE_MAX = 0.005
FLATNESS_MODERATAMENTE_TONALE_MAX = 0.015
FLATNESS_TONALE_MAX = 0.05
FLATNESS_TENDENZIALMENTE_TONALE_MAX = 0.2
FLATNESS_MISTO_MAX = 0.5

# Ecoacoustic
ECO_BIOPHONY_BAND = (2000, 8000)
ECO_ANTHROPOPHONY_BAND = (1000, 2000)

# v0.9.0 Step A: backend indici ecoacustici.
# - "legacy": implementazione custom storica (scripts/ecoacoustic.py, v0.2+).
# - "maad": thin wrapper sopra scikit-maad (scripts/ecoacoustic_maad.py),
#   libreria peer-reviewed (Ulloa et al. 2021, SoftwareX). Stesse chiavi.
# I due motori danno valori su scale diverse (ACI e BI), da tenere in confronti
# separati.
ECO_BACKEND = "legacy"

# v0.22.0 (revisione di Astra sulla 0.21.0, rilievo R07, e sulla 0.21.1,
# rilievo R09). Lunghezza minima del segnale per gli indici ecoacustici, due
# finestre di analisi (2048 campioni più un passo di 1024), circa 0,14 s a
# 22050 Hz. Sotto, e con campioni non finiti, i due motori restituiscono gli
# indici a None con il motivo in `unavailable_reason`; fino alla 0.21.1 il
# motore maad cadeva sotto i 3072 campioni e il legacy dava valori senza
# senso (su un campione NDSI 0,714 e ADI ln 10).
ECO_CAMPIONI_MINIMI = 3072

# Parametri di serie di ADI e AEI nei due motori (Villanueva-Rivera 2011).
ADI_FREQ_MASSIMA_HZ = 10000.0
ADI_SOGLIA_DB = -50.0
ADI_PASSO_HZ = 1000.0

# v0.21.1 (revisione di Astra sulla 0.21.1, rilievi R02 e N01). Revisione del
# calcolo, cioè l'ultima versione che ha cambiato un valore scritto nel
# summary. Il summary la porta in `calc_revision`; la cache dei report e le
# serie di tabulate la confrontano insieme alla versione minore, così una
# patch che cambia i calcoli non si mescola con la precedente. Si aggiorna a
# ogni rilascio che cambia un valore, anche solo in un caso limite. La 0.22.0
# cambia i valori del motore maad e la diagnosi tecnica sui file ordinari.
REVISIONE_CALCOLO = "0.22.0"

# v0.21.0 (rilievo R22 della prova pilota, rilievi N02 e R12 della revisione
# di Astra). Il BI del motore legacy è un'area in dB·kHz e il summary lo
# dichiara in ecoacoustic.bi_unit. Radar e commento del PDF erano tarati sulla
# somma sui bin a 22050 Hz con finestra 2048, e per i valori in dB·kHz le soglie
# si moltiplicano per la larghezza del bin in kHz; per i summary fino alla
# 0.20.0, senza unità, restano quelle di prima, e per il motore maad valgono
# le regole qui sotto (`ecoacoustic.fattore_soglie_bi`).
BI_UNITA_KHZ = "dB·kHz"
# Scala del BI del motore maad (modo soundecology di scikit-maad). v0.22.0
# (revisione di Astra sulla 0.21.0, rilievo R11, e sulla 0.21.1, rilievo
# R04-b). Dalla 0.22.0 maad riceve lo spettrogramma in ampiezza, come
# vogliono le sue funzioni, e il BI è la somma dei dB sopra il minimo della
# banda divisa per la larghezza del bin in Hz; per le soglie del radar e del
# commento quelle storiche sulla somma dei bin (50000 e 20000) si dividono per
# la larghezza del bin, 4644,0 e 1857,6 a 22050 Hz con finestra 2048. La
# scala della 0.21.x, con la PSD letta come ampiezza (dB raddoppiati), resta
# senza soglie.
BI_UNITA_MAAD = "scikit-maad, soundecology, ampiezza"
BI_UNITA_MAAD_PSD = "scikit-maad, soundecology"
BI_LARGHEZZA_BIN_HZ = 22050 / 2048
BI_FATTORE_BIN_KHZ = (22050 / 2048) / 1000.0
BI_RADAR_SCALA_SOMMA = 50000.0
BI_ELEVATO_SOMMA = 20000.0

# Palette ABTEC40 (hex)
PALETTE = {
    "dark": "#1a2a3a",
    "dark_mid": "#2d4a5e",
    "teal": "#3d6a7a",
    "teal_light": "#7eb8c9",
    "beige_warm": "#c9a87c",
    "terracotta": "#c17f59",
    "terracotta_dk": "#8b4513",
    "bg": "#f5f0eb",
    "bg_light": "#f8f5f0",
    "bg_muted": "#e8e0d8",
    "gold": "#ffd700",
    "white": "#ffffff",
    "muted_gray": "#6b7280",
}

# Report PDF
PDF_PAGE_SIZE_MM = (210, 297)  # A4
PDF_MARGINS_MM = {"top": 22, "right": 20, "bottom": 20, "left": 22}

# Timeouts
# v0.5.3: prompt agente esteso con identificazione preliminare obbligatoria
# (3 step: leggi signature, formula 2-3 ipotesi attribuzione, decidi).
# Il ragionamento iniziale + lettura del file JSON puo' richiedere oltre 120 s
# su file lunghi (~20 min audio con timeline densa). Aumentato a 300 s per
# evitare timeout su Presque Rien e simili.
# v0.6.2: con payload esteso da structure + schaeffer_detail + smalley_growth
# e narrative delta-based espansa su file ~20 min, 300 s restano stretti.
# audio7_report.pdf ha mostrato timeout x2 senza output. Portato a 600 s.
AGENT_TIMEOUT_S = 600
AGENT_RETRIES = 1

# Testo output
LANG_DEFAULT = "it"
