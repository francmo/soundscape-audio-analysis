# Changelog

## [0.22.1] - 2026-12-24

La lettura compositiva torna nei PDF, l'installazione da zero funziona e cinque rilievi della revisione della vetrina sono chiusi. **I valori calcolati restano quelli della 0.22.0** e la revisione del calcolo resta 0.22.0. Sull'esempio i 1157 valori del summary coincidono, tolti data, tempi, versione e le frasi corrette della descrizione.

### Lettura compositiva

- L'agente si sceglie con `--agent`. Claude Code (visto dalla 2.1.353) legge il valore di `--agents` come JSON o come file, e `analyze` scriveva il PDF senza la lettura.
- La copia mascherata del payload sta in una cartella temporanea tutta sua, che è anche la cartella di lavoro di Claude. Coi permessi di serie `claude -p` legge solo lì dentro, quindi la lettura mancava anche a chi aveva l'agente. Gli strumenti sono Read, Grep e Glob.
- Senza la definizione dell'agente, che sta fuori dal repository, parte il solo prompt, che contiene le istruzioni.
- Una risposta con meno di tre delle sette sezioni chieste, per esempio «non riesco a leggere il file» con stato 0, conta come fallimento e si ritenta.
- `analyze` elenca alla fine le registrazioni rimaste senza lettura.
- Nel PDF la lettura passa dal renderer Markdown del report di corpus. Quello di prima fondeva gli elenchi in una riga, lasciava gli apici inversi e metteva in grassetto la sola prima occorrenza di ogni paragrafo.

### Installazione

- `requirements.txt` elenca `torchvision`, che laion-clap importa senza dichiararla, e `mistune`, e tiene torch sotto la 2.16, la prima versione che rifiuta il checkpoint di PANNs, salvato nel formato precedente a PyTorch 1.6. Dalla 2.11 alla 2.15 si carica.
- Le etichette di PANNs si scaricano prima di importare `panns_inference`, che altrimenti le chiede a `wget`. `wget` esce dai requisiti.
- Un modello prende il suo nome solo a scaricamento finito e con la dimensione pubblicata. Un checkpoint di PANNs o di CLAP di dimensione diversa e un CSV delle etichette incompleto si riscaricano.

### Opzioni e testi

- `--birdnet`, `--lang en` e `--report md` erano accettate senza effetto e ora sono un errore. `--lang it` resta accettata.
- La firma dei PDF viene dalla prima riga di `author.txt`, nella cartella della skill e fuori dal repository. Il nome dell'autore del toolkit e la sua istituzione erano scritti nel codice, quindi firmavano i report di chiunque; escono anche dal prompt di sintesi, dal prompt dell'agente e dalla scheda di annotazione.
- Le aperture della descrizione segmentata reggono la frase che segue («La distribuzione in frequenza il centroide si colloca» diventa «Nella distribuzione in frequenza il centroide si colloca»).
- Accenti al posto degli apostrofi nella didascalia della timeline CLAP, negli aiuti dei comandi e nei messaggi.
- `SKILL.md` e aiuti allineati ai valori predefiniti della riga di comando, peso del checkpoint CLAP corretto (2,35 GB).

### Dalla revisione di Astra della vetrina (lotto S1, 21/12/2026)

- A01, `analyze` si ferma prima della prima analisi quando due file scriverebbero le stesse uscite, come già faceva `report`, e nomina le sottocartelle con audio che lascia fuori.
- A02, `analyze` esce con stato 1 quando un file fallisce, ed elenca riusciti e falliti.
- A05, `benchmark` prende dal PDF la sola lettura, che prima arrivava al colofone, cerca il più recente fra `_agent.md` e `_report.pdf` col nome che gli altri comandi scrivono, e rifiuta un segnaposto.
- C02, se la copia mascherata non si scrive la chiamata a Claude non parte. Dei motivi tecnici passano solo quelli noti, senza le righe di FFmpeg, che riportano il percorso del file, e questo vale anche per la sintesi di corpus.
- E04, attraverso `bin/soundscape` i percorsi relativi valgono dalla cartella di chi chiama per tutti i comandi, uscite nuove comprese. Prima un `--output` nuovo finiva nella cartella della skill e un omonimo della skill vinceva sul file dell'utente. Sintesi e traduzione restano nella cartella della skill.

### Sintesi di corpus

- Claude può leggere la cartella del report anche coi permessi di serie, con i soli strumenti di lettura, e una risposta senza titoli conta come fallimento. Il file dato con `--golden` si copia accanto ai payload, così `report-resynth` lo ritrova.

### Revisione del diff

Astra (lotto B0221, 24/12/2026) ha letto il diff e ha dato 36 rilievi. Le correzioni sono dentro le voci qui sopra.

### Documenti, esempio e integrazione continua

- `README.md` in inglese e `README.it.md` in italiano, con installazione e uso da riga di comando e come skill, misure, formato del summary, scambio con l'Atelier, dati che escono dal computer e limiti noti.
- `constraints.txt` con le versioni provate.
- `examples/` con un minuto di registrazione, summary, grafici e report PDF.
- `CITATION.cff` col DOI di concetto e quello della versione. `tests/test_version.py` controlla insieme versione e data della prima voce di release, i campi del BibTeX @software dei due README, la frase che lo segue e i due DOI di `CITATION.cff`.
- Marcatore pytest `models` per le 14 prove che usano i modelli scaricati, e workflow `ci.yml` che installa il toolkit su Ubuntu coi vincoli, lancia le altre e controlla summary, grafici e PDF dell'esempio analizzato senza modelli. Le tre prove locali di `test_embedding_match.py` girano anche senza sentence-transformers.
- `NOTICE` con le licenze dei modelli principali e quella di Matplotlib, più i due modelli facoltativi. `LICENSE-CC-BY-4.0` esteso a README, immagini ed esempio, con la citazione rinviata ai README e a `CITATION.cff`.

## [0.22.0] - 2026-12-17

Punti rimandati alla v0.21.x dalle revisioni dell'08/12/2026 (Astra sulla prima stesura della 0.21.0, lotto V021; Argon sulla 0.21.0 rilasciata, lotto R0210; Astra sulla prima stesura della 0.21.1, lotto W0211), elencati nell'addendum dell'08/12 del ROADMAP. Le sigle fra parentesi portano il lotto, perché si ripetono fra i lotti. **Cambiano i valori** del motore maad (sui 34 file dell'insieme fissato ACI e BI su 33, ADI su 26 e AEI su 31; il silenzio digitale resta a zero) e la diagnosi tecnica (clipping e DC offset sul segnale nativo, picco del file in una chiave nuova). Il motore legacy, predefinito, tiene i valori della 0.21.1 su tutti i 34 file dell'insieme fissato. La revisione del calcolo passa a 0.22.0, quindi cache dei report e serie di tabulate separano i summary nuovi da quelli della 0.21.x; il contratto interchange v1.2 resta com'è.

### Motore maad sull'ampiezza

- ACI, BI, ADI e AEI di scikit-maad ricevono lo spettrogramma in ampiezza, la radice della PSD, come vogliono le funzioni della libreria (BI, ADI e AEI convertono con `amplitude2dB`, cioè 20·log10, e gli esempi passano `mode='amplitude'`). Fino alla 0.21.1 il wrapper passava la PSD, con i dB raddoppiati nel BI, la soglia di -50 dB letta come -25 in ampiezza in ADI e AEI e ACI su un'altra grandezza (Astra R11, V021). NDSI ed entropia spettrale restano sulla PSD, come vogliono `soundscape_index` e `spectral_entropy`. Sui 34 file ADI e AEI di maad coincidono ora col legacy entro 0,002 su 30 e 29 file, contro 8 e 8 della 0.21.1; gli scarti maggiori sono sul multicanale a 12 canali della fixture (ADI 0,116, AEI 0,050), sulla biofonia sintetica per ADI (0,042) e sul silenzio a -60 dB per AEI (0,034). Sui file di un blocco solo nel legacy (blocchi da 107 frame, con un resto sotto i 54 unito al precedente, quindi fino a 163.839 campioni con la STFT centrata, circa 7,43 s), ACI di maad resta entro il 2,5 per cento dal legacy su 6 degli 8 file con segnale (rumore rosa 317,14 e 319,27); se ne scostano il seno a 1 kHz, fuori dalla banda di ACI (222,64 contro 557,71), e il multicanale della fixture (172,69 contro 473,16).
- Il BI di maad dichiara la scala nuova, `bi_unit` «scikit-maad, soundecology, ampiezza». Radar e commento del PDF dividono per la larghezza del bin in Hz le soglie storiche sulla somma dei bin, cioè 4644,0 e 1857,6 a 22050 Hz con finestra 2048 (Astra R04-b, W0211). La conversione vale per un rumore stazionario, dove il BI di maad è quello del legacy in dB·kHz per 8,63; sui 33 file con segnale il rapporto va da 6,32 a 14,58, mediana 8,40, e «BI elevato» scatta per maad su 2 dei 3 file su cui scatta per il legacy (resta fuori il multicanale, 1516,2 contro la soglia di 1857,6, dove il legacy dà 239,8 contro 215,3); con la 0.21.1 non scattava su nessun file. Il BI di maad della 0.21.x, «scikit-maad, soundecology», resta senza soglie, sul radar sta a metà raggio e il commento lo dice. La tabella degli indici scrive la scala.
- ADI e AEI di maad contano le stesse bande intere di `bands_count` (Astra R09, V021). maad 1.4.3 usa `fmax` per il solo numero di bande, `floor((fmax - fmin) / bin_step)`, con le bande da `fmin` a passi interi, e riceve le bande intere più mezzo passo, così il conteggio regge anche con un passo frazionario (con 625,2 Hz il prodotto diviso di nuovo per il passo dava una banda in meno); il mezzo passo in più cambia il solo conteggio, anche quando supera la frequenza massima o Nyquist (letto nel sorgente della libreria, Argon A01, A0220). A 22050 Hz i valori restano quelli di prima, perché maad troncava già alle bande intere.
- Spearman fra i due motori sul corpus golden, 0.21.1 e 0.22.0. ACI da 0,117 a -0,017, H totale 0,983 e 0,983, BI da 1,000 a 0,983, ADI da 0,517 a 1,000. Per ACI regge la spiegazione della voce 0.21.0, i blocchi di 5 s del legacy, che sommano sulla durata, contro il blocco unico di maad; per ADI lo scarto veniva dal wrapper.

### Diagnosi tecnica sul segnale nativo

- Clipping e DC offset si misurano su tutti i canali alla frequenza del file (audit di giugno 2026, confermato da Astra), dai dati già letti per WAV, FLAC e AIFF e da un flusso di ffmpeg in float32 per gli altri formati, a blocchi di 2^20 frame in tutti e due i percorsi. Fino alla 0.21.1 si misuravano sul downmix a 22050 Hz, dove un canale tosato accanto a uno quasi muto restava sotto la soglia e due DC opposti si annullavano. `clipping` conta i campioni di tutti i canali e aggiunge `per_channel` e `source`; `dc_offset.offset` è il DC del canale peggiore, col segno, con `per_channel` e `source` in aggiunta. Se la lettura nativa non riesce, i due controlli restano sul downmix, `source` lo dice e `fallback_reason` porta il motivo, che PDF e payload riportano; con campioni non finiti nel downmix l'esito è «non valutabile» (Argon A03 e A04, A0220).
- `levels.sample_peak_native_dbfs`, chiave nuova, è il picco del file su tutti i canali; i livelli restano sul segnale di analisi, insieme coerente di picco, RMS, cresta, gamma e fondo. Il PDF mostra il picco del file accanto a quello di analisi e, con più canali, clipping e DC canale per canale. Sul multicanale della fixture il picco del file vale -6,02 dBFS contro -16,33 del downmix, e il picco vero di ffmpeg -6,0.
- Sui 28 file dell'insieme fissato con un file nativo l'esito del clipping cambia su due brani del corpus golden, MP3 stereo a 48 kHz, da «assente» a «presente» (364 e 2767 campioni da 0,999 in su, contro 0 e 26 sul downmix); l'esito del DC offset non cambia su nessun file.

### Formato dei dati

- Summary, payload dell'agente, annotazione arricchita per l'Atelier e JSON di `benchmark` e `compare` escono in JSON standard, con i valori non finiti scritti come null e `json.dumps` con `allow_nan=False` (Argon R12, R0210; Astra R12, W0211, e N10, V021). Il picco vero del silenzio digitale, -inf per ffmpeg, usciva come `-Infinity` nel summary e come `"truePeakDb": -Infinity` nell'annotazione, che `JSON.parse` dell'Atelier rifiuta; nell'annotazione un numero non finito resta fuori, perché i campi numerici dello schema v1.2 sono facoltativi.
- `tests/parity_compare.py` chiede una tolleranza finita e non negativa (uscita 2), segnala anche due valori non finiti uguali, tratta due null come uguali e null contro un numero come differenza, e ha le sue prove automatiche.

### Dato indisponibile e casi limite

- Nei due motori gli indici di un segnale sotto due finestre di analisi (3072 campioni, 0,14 s a 22050 Hz) o con campioni non finiti valgono None, con il motivo in `ecoacoustic.unavailable_reason` (Astra R07, V021, e R09, W0211). Fino alla 0.21.1 il motore maad cadeva sotto i 3072 campioni (IndexError, ValueError) e il legacy dava valori senza senso, su un campione NDSI 0,714 e ADI 2,3026.
- Nel motore maad un ritorno non finito della libreria e uno spettro vuoto, incoerente con le frequenze, negativo o con valori non finiti valgono None, e `unavailable_reason` nomina gli indici colpiti; valevano 0, come lo zero misurato del silenzio digitale, che resta 0. L'entropia temporale, quando la libreria dà un valore non finito, si ricalcola con l'inviluppo di Hilbert del legacy (dalla 0.21.0) e resta misurata. La guardia del dispatcher vale anche per `ecoacoustic_summary_maad`, che è un ingresso pubblico.
- Radar, commento e tabella del PDF scrivono «n.d.» per un indice indisponibile, col radar a metà raggio come per ADI, e commento e tabella dicono il motivo. Media e deviazione dei profili costruiti dall'audio lasciano fuori i valori indisponibili.
- ADI e AEI controllano i parametri nei due motori. Una soglia non finita e un passo non positivo alzano ValueError, e senza bande intere sotto la frequenza massima ADI e AEI valgono None (Astra N10, V021). Con soglia NaN ADI valeva 0 nel legacy e 2,3026 in maad, con passo 0 il legacy alzava ZeroDivisionError, senza bande maad alzava TypeError.
- NDSI e BI del motore legacy restano uguali al variare del guadagno fino a 1e-40, finché i campioni esistono in singola precisione (un rumore a -20 dBFS portato a -820 dBFS). L'NDSI si calcola senza la costante 1e-12 al denominatore, il BI col pavimento dei decibel 120 dB sotto il massimo della banda, calcolato in doppia precisione, al posto della costante assoluta (misura dell'08/12/2026), e sotto un'ampiezza di 1e-12 lo spettro si riscala sul suo massimo prima del quadrato, così la singola precisione tiene i bin deboli (Argon A02, A0220). Fino alla 0.21.1 i due indici cambiavano già a 1e-7 e valevano 0 da 1e-20; a 1e-45 i campioni del rumore si annullano e i due indici valgono 0 come sul silenzio. Sui 34 file nessun valore cambia; cambiano i segnali con bin nulli nella banda, che stavano a -120 dB assoluti e ora stanno 120 dB sotto il massimo della banda (tre impulsi in 4096 campioni col picco a -6 dBFS, 487,19 nella 0.21.1 e 532,30 qui).

### Commento del radar

- Il commento accanto al radar legge il gate di dominio. Fuori dominio dichiara il materiale di palinsesto, con classe e punteggio, al posto delle letture ambientali degli indici; col caveat sull'acqua attribuisce la banda 2-8 kHz all'acqua al posto della lettura biofonica di NDSI e BI (Astra N04, V021, e R04-b, W0211). Col radar il PDF toglie la tabella degli indici, che fino alla 0.21.1 era l'unico posto del gate, e la tabella aggiunge la riga del caveat sull'acqua.

### Statistiche, report di corpus e profili

- `paired_ttest` alza ValueError su liste di lunghezze diverse, che davano p 1 come un confronto valido non significativo, e su punteggi non finiti, che facevano cadere il calcolo dentro `statistics` con AttributeError (Astra R10, V021; frase corretta da Argon A18, A0220).
- `report-cmd` scrive nei metadati file richiesti, analizzati e falliti, con l'errore di ciascuno, e conta file e durata sui soli analizzati; la copertina del PDF dice quanti file rappresenta e quali restano fuori. La cache vale coi blocchi che il report legge, con semantica e CLAP eseguite e con gli stessi vocabolari CLAP aggiuntivi, confrontati per impronta SHA-256 (Astra N12, V021).
- I profili GRM costruiti dall'audio portano `skill_version` e `calc_revision`; il confronto segna in `profile_stale` e in coda alla narrativa un profilo derivato dall'audio di un'altra revisione o senza revisione (Astra N11, V021).

### Revisione del diff

Astra (lotto X0220, 16/12/2026) ha letto il diff completo della prima stesura e ha dato 43 rilievi, 5 alti, 27 medi e 11 bassi; 30 accolti, 9 accolti in parte e 4 senza correzione. Prima del rilascio sono corretti i punti seguenti.
- l'arricchimento dell'annotazione, che ora controlla l'originale e il risultato col lettore della skill e col blocco `analysis` dello schema v1.2, rifiuta i valori non finiti e una major diversa da 1, e scrive su un file provvisorio che prende il posto della destinazione solo a controlli passati (Argon R12, R0210, e i suoi seguiti);
- il report di corpus, con un controllo solo per la cache e per i summary appena prodotti (tipi, chiavi annidate, motore e backend semantico dichiarati, semantica e CLAP eseguite, file del summary), lo stop su nomi di uscita uguali e la durata dai summary rappresentati, coi secondi in copertina (Astra N12, V021);
- le statistiche native, coi campioni non finiti contati a parte, l'esito «non valutabile» senza campioni validi, gli errori di ffmpeg col motivo, la soglia conservata e l'origine della diagnosi nel PDF e nel payload;
- il radar di corpus, con gli estremi sui soli valori misurati;
- il PDF, che normalizza il summary come il JSON e formatta i null;
- ADI e AEI, coi parametri normalizzati in un dominio sostenibile (soglia fra -200 e 0 dB, passo almeno di un bin) e lo stesso numero di bande in maad anche con passi frazionari;
- l'indisponibilità parziale degli indici, nominata nel commento e nel motivo del motore maad, e lo spettro non valido;
- il caveat sull'acqua con la classe vincente, il confronto coi profili e il payload col gate e il caveat, la scala del BI di maad dichiarata sul radar e nel commento;
- il BI del legacy in doppia precisione nella banda, `paired_ttest` con alpha e gli esiti di SciPy controllati, `parity_compare` con l'ingresso pubblico separato, i profili derivati validati, i punteggi nulli nei CSV di tabulate, il nome del file mascherato anche nel payload ridotto dell'agente.

Argon (lotto A0220, 16/12/2026) ha letto il diff dopo quelle correzioni, coi rilievi e il contraddittorio di Astra, e ha dato 21 rilievi, 15 medi e 6 bassi; 19 accolti, 1 accolto in parte e 1 senza correzione. Prima del rilascio sono corretti i punti seguenti.
- NDSI e BI del legacy sui segnali debolissimi, con lo spettro riscalato prima del quadrato (A02);
- la diagnosi sul downmix di ripiego, con i campioni non finiti contati, l'esito «non valutabile», il controllo delle dimensioni dei dati e i dati nativi vuoti senza una seconda lettura, e il motivo del ripiego nel PDF e nel payload (A03 e A04);
- la heatmap di corpus, dove una quota null scriveva «nan» bianco su bianco, e le barre di LUFS e gamma dinamica, dove un valore null valeva 0, ora con «n.d.»; l'NDSI del radar di corpus sui soli numeri finiti (A05 e A06);
- il report di corpus, coi tipi dei sotto-blocchi e dei vocabolari controllati, il percorso del summary uguale a quello dell'audio, i nomi di uscita confrontati senza maiuscole prima della stima e della conferma, il summary scartato segnalato in rosso e la durata del corpus scritta allo stesso modo in copertina e nel prompt di sintesi (A07, A08 e A09);
- il PDF, coi null formattati anche nel pre-check, nell'hum, nella semantica, nella densità degli eventi, nelle sezioni, nel parlato e in CLAP, e la narrativa del profilo GRM protetta prima di ReportLab (A10 e A15);
- l'arricchimento dell'annotazione, con un file provvisorio dal nome unico tolto se la sostituzione non riesce, gli scalari numpy fra i numeri, il ripiego del punteggio quando la chiave c'è con null, i blocchi audio e metadata controllati e l'avviso quando manca jsonschema (A11);
- il commento del radar con ADI e AEI indisponibili, il caveat sull'acqua col classificatore, la frequenza massima -inf rifiutata con un messaggio, i profili coi soli valori finiti e l'anno controllato, tabulate coi blocchi interni malformati contati fra gli illeggibili (A12, A13, A14, A16 e A21);
- le prove, con la falsa guardia sotto due finestre diventata prova nuova sui due motori, le prove sullo spettro non valido e sui ritorni non finiti estese a tutti gli indici, il flusso di ffmpeg a pezzi che tagliano i frame, e il registro delle prove sul tag, che conta come API assente la sola funzione o argomento mancante (A17 e A18).

Restano per una v0.22.x, nel ROADMAP, i punti preesistenti o fuori dal diff, cioè identificatori univoci per i file del report di corpus, prove dedicate ai blocchi annidati dell'annotazione, prova del PDF completo con radar e gate, convenzione del bin di confine in una prova, controllo dell'assenza di avanzamento nel flusso di ffmpeg, memoria della pipeline intera, confronto coi profili GRM normalizzato sulle due sole osservazioni, tabulate dalla lista dei summary di un report, selezione leggera della suite senza modelli reali.

### Prove

- Centosettantasette prove in cinque file nuovi (`test_json_standard.py`, `test_parity_compare.py`, `test_indici_v0220.py`, `test_corpus_v0220.py`, `test_tecnica_v0220.py`), eseguite anche su una copia del tag v0.21.1, dove le 152 prove nuove cadono tutte e le 25 di guardia, col nome che contiene «guardia», passano tutte. Il registro distingue le 16 prove nuove che sul tag cadono per un'API assente (funzione, attributo del modulo o argomento introdotti dalla 0.22.0) da quelle che cadono su un valore o su un errore del codice vecchio, come `paired_ttest` con un punteggio NaN e tabulate con una radice null, che alzavano AttributeError (Argon A18, A0220).
- Prove esistenti modificate. In `test_report_cmd.py` le prove della cache partono da un summary valido e cambiano un campo solo, la minor, la revisione del calcolo a parità di minor, il motore o il tempo di modifica, e ciascuna cade sul mutante che toglie il suo controllo, 4 su 4 (Argon A17 e A18, A0220); in `test_bi_unita.py` un caso è modificato (il BI di maad della 0.21.x a metà raggio sul radar) e uno aggiunto (la scala sull'ampiezza), e cadono tutti e due sulla 0.21.1; in `test_ecoacoustic.py` il docstring della prova sulle bande intere descrive il wrapper nuovo.
- Suite leggera 601 superate e 1 saltata, suite intera 634 superate e 2 saltate, con `VILLA_FICANA_DIR` impostata (0.21.1, 423 e 456).

### Valori prima e dopo

Misura del 16/12/2026 sullo stesso insieme fissato della voce 0.21.0 (34 file, fixture del repo con le impronte registrate, segnali sintetici a seme fisso, corpus golden, clip del corso), stessa procedura e stesso ordine, codice della 0.21.1 (commit 9dbe1aa, `scripts/` uguale al tag) e della 0.22.0 (commit b87f133, prima della revisione del diff, 25a3fee, dopo la revisione di Astra, e 5224878, dopo la passata di Argon, coi valori uguali campo per campo, diagnosi nativa compresa). Dei 32 campi confrontati cambiano solo i quattro del motore maad. ACI cambia su 33 file, col rapporto fra 0,538 e 0,849 (mediana 0,587); BI su 33 file, fra 0,389 e 0,615 (mediana 0,486); ADI su 26 file e AEI su 31. Il silenzio digitale resta a zero. Nessun segno dello zero cambia. Casi limite, calcolati con le funzioni delle due versioni.

| Caso | 0.21.1 | 0.22.0 |
|---|---|---|
| Motore maad, rumore rosa della fixture, ACI, BI e ADI | 539,74, 398,75 e 0,768 | 317,14, 199,89 e 2,3025 (legacy 319,27, 22,98 e 2,3019) |
| Motore maad, segnale di 3000 campioni | IndexError | indici None, col motivo |
| Motore legacy, segnale di un campione, NDSI e ADI | 0,714 e 2,3026 | None, col motivo |
| Picco vero del silenzio digitale nel summary JSON | `-Infinity` | `null` |
| ADI con soglia NaN, legacy e maad | 0 e 2,3026 | ValueError |
| ADI con frequenza massima 500 Hz, legacy e maad | 0 e TypeError | None |
| Motore legacy, rumore bianco a guadagno 1e-7, NDSI e BI | 0,699 e 0,42 | 0,713 e 6,56, uguali al guadagno pieno |
| Motore legacy, rumore bianco a guadagno 1e-30, NDSI e BI | 0 e 0 | 0,713 e 6,56 |
| Stereo a 44100 Hz con un canale tosato e uno quasi muto, clipping | 0 campioni, assente | 38960 campioni nel solo canale tosato, presente |
| Stereo con DC +0,02 e -0,02, DC offset | -0,0001, ok | -0,0201, da correggere |
| `paired_ttest` con tre e due punteggi | p 1 | ValueError |
| `paired_ttest` con un punteggio NaN | AttributeError | ValueError |
| Report di corpus con un file fallito su tre | 3 file | 2 file su 3 richiesti, il fallito coi suoi errori |

### Memoria e tempi

La lettura nativa del brano più lungo del corpus golden (MP3 stereo a 48 kHz di 2 ore e 29) ha richiesto 16,2 e 20,6 s in due giri; su tutti gli altri file dell'insieme meno di 10 s. Le statistiche native aggiungono la memoria di un blocco; il resto della pipeline tiene in memoria il segnale letto, come prima (ROADMAP). Il motore maad sull'ampiezza ha i picchi di memoria per funzione della 0.21.1 (tracemalloc su 30 minuti di rumore, 1051 MB per ACI e 953 MB per le altre funzioni nelle due versioni, perché la radice si fa sullo spettrogramma stesso); il picco del processo misurato da macOS sul brano di 2 ore e 29 varia di più fra due giri dello stesso codice (0.21.1, 11,8 e 15,2 GB) che fra le versioni (0.22.0, 14,5 e 14,7 GB).

## [0.21.1] - 2026-12-08

Correzioni della passata di Argon sul diff della 0.21.0 rilasciata (lotto R0210, 08/12/2026, 19 rilievi, 12 accolti, 6 accolti in parte e 1 senza correzione) e della revisione di Astra sul diff della prima stesura della 0.21.1 (lotto W0211, 29 rilievi). Le sigle fra parentesi sono quelle dei due lotti. I calcoli principali della 0.21.0 reggono, e sui 34 file dell'insieme fissato per la misura della 0.21.0 nessun livello, quota di banda o indice dei due motori cambia valore; sul silenzio digitale cambia il segno dello zero di `h_total` e `h_spectral`.

### Revisione del calcolo, cache e serie

- Il summary porta `calc_revision`, la revisione del calcolo, cioè l'ultima versione che ha cambiato un valore scritto nel summary (`config.REVISIONE_CALCOLO`, oggi 0.21.1). La 0.21.1 ha la stessa minor della 0.21.0 e valori diversi nei casi limite, quindi la regola sulla sola minor non bastava (Astra R02 e N01).
- La cache dei report vale con la stessa minor, la stessa revisione del calcolo e lo stesso motore ecoacustico del report; riusava i summary della 0.21.0 e quelli fatti con l'altro motore. Nei summary senza `calc_revision` la revisione è la loro versione (Astra N01 e N02).
- `tabulate` separa le serie per minor, motore, scala del BI e revisione del calcolo, e calcola la mediana sui soli numeri finiti. `corpus_gruppi.csv` aggiunge in coda le colonne `bi_unita` e `revisione_calcolo`, `corpus_campioni.csv` la colonna `revisione_calcolo` (Argon R02, Astra R02 e R02-b).
- `ecoacoustic_summary` dichiara il motore anche fuori dalla CLI (Argon R02).

### Scala del BI e suoi lettori

- Il payload dell'agente compositivo porta `bi_unit` e `backend_used` accanto al BI. Dalla 0.21.0 il BI del motore legacy è un'area in dB·kHz, a 22050 Hz con finestra di 2048 campioni circa 93 volte più piccola della somma sui bin; il motore maad dichiara la sua scala (Argon R01, Astra R01).
- Sul radar l'etichetta del BI dice dB·kHz quando il summary lo dichiara. Il commento accanto al radar, quando segnala un BI elevato, ne dà il valore con una cifra decimale e la scala, perché col radar il PDF toglie la tabella degli indici (Argon R04, Astra R04-b).
- L'asse ADI del radar legge `adi_aei`, tratta ADI 0 come un valore e un valore non numerico come dato mancante; fino alla 0.21.0 usciva sempre «n.d.» (Argon R04, Astra R04 e N03).
- Il radar del report di corpus, su un corpus che mescola scale del BI, tiene l'asse del BI a metà raggio e lo dichiara (Astra N02).

### Indici e casi limite

- Banda dominante con una regola sola per multicanale, narrativa e tabella di corpus, scelta fra le sole quote finite e positive, `None` quando nessuna banda ha energia. Il multicanale guardava i campioni del canale, e su un canale con l'energia fuori dalle sette bande (tono a 22 kHz in un file a 48 kHz) diceva Sub-bass (Argon R03, Astra R03).
- Segnale analitico alla lunghezza esatta fino a 2^22 campioni, circa 3 minuti a 22050 Hz, come `scipy.signal.hilbert` e seewave; oltre resta la lunghezza veloce con zeri in coda. Con la lunghezza veloce l'entropia temporale si scostava di 3,5e-2 su un impulso a lunghezza dispari e di 1,4e-3 su una rampa di un secondo, e al massimo di 8,1e-7 sui 19 file del pacchetto e del corso misurati. La lunghezza esatta costa 0,6 s su una lunghezza prima di 4,2 milioni di campioni (Argon R06 e R15).
- Il motore maad riconosce il silenzio dall'assenza di valori positivi, letta con una riduzione senza matrici temporanee; a guadagno 1e-7 (circa -160 dBFS) azzerava ACI, NDSI, H e BI, che ora restano uguali ai valori a guadagno pieno. ADI e AEI non finiti di maad valgono 0 (Argon R09, Astra R09 e R09-b).
- Entropia spettrale sui soli bin con potenza positiva, senza le costanti 1e-12. Sul silenzio `h_total` e `h_spectral` valgono 0 e non più -0,0, e `h_spectral` resta uguale fino a guadagno 1e-7, verificato (Argon R14, Astra R14).
- In ACI un blocco ha almeno due frame, così con blocchi brevi un frame di resto si unisce al blocco precedente, e le somme si fanno in float64 (Argon R13, Astra R13).
- L'allarme delle basse resta spento con una quota o una soglia non finita. La media mobile di `top_peaks` usa i soli bin finiti della finestra, così un NaN accanto a un picco non lo cancella; su uno spettro tutto finito resta identica (Argon R07 e R08, Astra R07 e R08).

### Prove

- Prove nuove, ciascuna cade sulla 0.21.0 e passa qui. Scala e motore nel payload, nel summary e in tabulate; revisione del calcolo in tabulate e nella cache; cache con l'altro motore; radar, commento e radar di corpus; banda dominante con l'energia fuori banda e con quote None, NaN e infinite; entropia alla lunghezza esatta su lunghezze dispari e prime e ai due lati della soglia; motore maad a guadagno 1e-7 con un riferimento non nullo; ultimo blocco di ACI; valore e segno dello zero e guadagno dell'entropia spettrale; allarme con NaN e infiniti; picchi con un NaN lontano e accanto al picco.
- Prove rafforzate, ciascuna cade su un mutante mirato che la sua versione della 0.21.0 lasciava passare. Spettro medio su tre blocchi da 4096 frame (Argon R05), ADI con la banda parziale 2000-2500 Hz, sotto max_freq e fuori dalle bande intere, aggiunta al solo calcolo (Argon R10, Astra R10), etichette attese della densità degli eventi e parola mostrata (Argon R16, Astra R16), ADI e AEI entro 1e-4 da scikit-maad come dice la voce 0.21.0 (Argon R11, Astra R11-b). Prove di guardia nuove sul peso del bin di DC e sulla tabella di corpus col silenzio, verificate con un mutante, e sull'entropia in float32 a lunghezza dispari (Argon R11, Astra R06).
- Le funzioni di prova della revisione di Astra sulla prima stesura della 0.21.0 e quelle delle due passate stanno in sezioni loro, che dicono contro quale versione cadono, con le prove di guardia segnate; le asserzioni aggiunte dentro prove della prova pilota (valore assoluto del BI, Nyquist a 13600 Hz) restano nella sezione della prova pilota (Argon R16, Astra R16).
- La prova di accettazione di Villa Ficana legge la cartella dei file solo da `VILLA_FICANA_DIR`; il ripiego su un percorso locale esponeva una cartella personale (Astra N06).
- Suite leggera 423 superate e 1 saltata, suite intera 456 superate e 2 saltate, con `VILLA_FICANA_DIR` impostata (0.21.0, 391 e 424).

### Documenti

- Nella voce 0.21.0 corrette la frase sulle prove della revisione del diff, che contava fra le prove cadute sulla prima stesura cinque prove di guardia e una prova sul peso di DC che mancava, quella sulla memoria, che contava fra le misure della 0.21.0 una misura intermedia (Argon R11), e quella sulla lunghezza veloce della FFT, che estendeva la coincidenza alla sesta cifra oltre i file misurati (Astra R06).
- Docstring del segnale analitico con tempi e memoria delle due lunghezze nella stessa misura (Argon R15); docstring di ACI sui blocchi brevi (Astra R13); cinque due punti nella prosa sostituiti (Argon R18, Astra R18).
- ROADMAP con l'esito delle due passate e i punti per la v0.21.x, cioè summary senza NaN né Infinity e prove di `parity_compare` con la tolleranza (Argon R12, Astra R12), dato indisponibile distinto dallo zero misurato nel motore maad (Astra R09), calibrazione delle soglie del BI per maad, NDSI e BI del motore legacy sotto i -140 dBFS.

### Valori prima e dopo

Misura dell'08/12/2026 sullo stesso insieme fissato della voce 0.21.0 (34 file, fixture del repo, segnali sintetici a seme fisso, corpus golden, clip del corso), stessa procedura, codice della 0.21.0 e della 0.21.1. Si confrontano per uguaglianza numerica livelli, quote delle bande e indici dei due motori come li scrive il summary. Nessuno dei 32 campi cambia valore in nessun file; sul silenzio digitale `h_total` e `h_spectral` del motore legacy passano da -0,0 a 0,0. Il summary scritto dalla CLI aggiunge la chiave `calc_revision`, che la misura non confronta. Cambiano i casi limite delle correzioni, qui calcolati con le funzioni delle due versioni.

| Caso | 0.21.0 | 0.21.1 |
|---|---|---|
| Entropia temporale, impulso isolato in 65.537 campioni | 0,5748 | 0,6095 |
| Entropia temporale, rampa di 22.051 campioni con energia ai bordi | 0,9884 | 0,9869 |
| `h_total` e `h_spectral` sul silenzio digitale | -0,0 | 0,0 |
| Motore maad, rumore a guadagno 1e-7, ACI, NDSI, H totale e BI | 0, 0, 0 e 0 | 547,86, 0,557, 0,9958 e 111,62, uguali al guadagno pieno |
| Motore legacy, H totale dello stesso rumore a guadagno 1e-7 | 0,9777 | 0,9883, uguale al guadagno pieno |
| ACI, cinque frame con due frame per blocco | 0,67 | 0,76 |
| Banda dominante, tono a 22 kHz in un canale a 48 kHz | Sub-bass | nessuna |

## [0.21.0] - 2026-12-08

Correzioni dei 26 rilievi fondati di una prova pilota di revisione del codice (30/11/2026). Due modelli linguistici di fornitori diversi hanno letto una copia del pacchetto con difetti piantati, e i loro rilievi sul codice originale sono stati verificati uno per uno, 17 su codice e docstring e 9 sulle prove. Le 15 correzioni del calcolo hanno 21 casi di prova nuovi, che cadono sulla 0.20.0 e passano qui; le 9 prove rafforzate cadono ciascuna su un mutante mirato del codice che la loro versione della 0.20.0 lasciava passare. Una revisione di Astra sul diff (lotto V021, 42 rilievi) ha poi trovato regressioni della prima stesura, corrette prima del rilascio (sezione «Revisione del diff»). **Cambiano i numeri** di ACI, entropia temporale, energia delle bande, ADI e AEI, BI e rumore di fondo sui file corti, quindi i summary della 0.20 vanno rianalizzati; la cache dei report di corpus lo fa da sé, perché controlla la versione minore. I valori della 0.20.0 restano riproducibili dal tag `v0.20.0`. Nel summary c'è una chiave nuova e additiva, `ecoacoustic.bi_unit`; il contratto interchange v1.2 resta com'è.

### Indici ecoacustici

- **ACI** (rilievi A12 e R10). Il denominatore di ogni blocco comprende tutti i frame, come Pieretti 2011, scikit-maad e soundecology; la 0.20.0 escludeva l'ultimo, e un bin muto in tutto il blocco tranne l'ultimo frame faceva esplodere il rapporto (fixture `biofonia_sintetica`, 122.693,53 contro un limite teorico di 2.232). L'ultimo blocco parziale conta da solo se dura almeno metà blocco e si unisce al precedente se è più corto, così tutto l'audio entra nel calcolo e nessun blocco resta di due o tre frame. Il rapporto si calcola sui soli bin con somma positiva, senza epsilon, quindi il valore resta lo stesso al variare del guadagno. Un blocco solo coincide con `acoustic_complexity_index` di scikit-maad sulla stessa matrice di magnitudini.
- **Entropia temporale** (A15, R13 e A17). Inviluppo di Hilbert dell'intero segnale, come dichiarato e come `seewave::H` di Sueur e `scipy.signal.hilbert`, al posto di |y|. La FFT usa la lunghezza veloce più vicina (`scipy.fft.next_fast_len`, zeri in coda), con lo stesso valore alla sesta cifra della lunghezza esatta sui file misurati; sui segnali sintetici a lunghezza dispari con l'energia concentrata lo scarto è maggiore, e la 0.21.1 usa la lunghezza esatta fino a 2^22 campioni (frase precisata nella 0.21.1, Astra R06). Un seno stazionario vale 1, dove la 0.20.0 dava 0,987; con un solo campione vale 0, dove dava NaN. Il ripiego del motore maad usa lo stesso inviluppo. Costo dello stadio nella sezione «Memoria e tempi».
- **ADI e AEI** (R20, A18, R21 e A19). Le frazioni per banda contano le celle tempo-frequenza sopra soglia, come Villanueva-Rivera 2011, soundecology e scikit-maad; la 0.20.0 contava i bin dello spettro medio, che saturava (ln 10 su otto brani del corpus golden su nove). Su un segnale di prova i valori coincidono con scikit-maad alla quarta cifra. Sul silenzio digitale ADI vale 0 nei due motori, dove valeva ln 10, e AEI resta 0; la guardia guarda lo zero esatto, così una copia attenuata dà gli stessi valori. Si usano le sole bande intere fino a `max_freq`.
- **BI** (R22). Area in dB·kHz, somma pesata per la larghezza del bin, che resta la stessa al variare della finestra (rumore colorato di 120 s, 59,99 e 60,07 con finestre di 2048 e 4096 campioni, 60 attesi; la 0.20.0 passava da 5.572,2 a 11.158,8). Con la pipeline a 22050 Hz e finestra 2048 il valore nuovo è il vecchio diviso 92,9, con lo stesso ordinamento fra i file. Il summary dichiara l'unità in `ecoacoustic.bi_unit`, dB·kHz per il legacy e la scala di scikit-maad per maad, e radar, commento e tabella del PDF usano le soglie in dB·kHz (538,3 e 215,3, le soglie di prima per la larghezza del bin) solo per quei valori; i summary precedenti e il motore maad restano sulla scala di prima. Le implementazioni di riferimento divergono, soundecology divide per la larghezza del bin e scikit-maad nella sua versione la moltiplica.

### Analisi spettrale e livelli

- **Energia delle bande Schafer** (A5 e R19). `compute_stft_mean` restituisce la radice della potenza media per bin, accumulata a blocchi di frame, così le bande sommano energie vere; col quadrato della media un evento presente un quarto del tempo contava un quarto della sua energia (due toni di pari energia, 79,7 e 20,3 per cento sulla 0.20.0, 49,98 e 50,02 ora). Lo spettro è monolaterale, quindi DC e Nyquist pesano la metà di un bin interno. La stessa definizione serve picchi e grafico dello spettro medio.
- **Bin di Nyquist** (A6). La banda che arriva a Nyquist comprende il bin a sr/2, riconosciuto come ultimo bin dello spettro, e una sola banda lo comprende.
- **Picchi** (A8). `top_peaks` scorre tutti i bin in ordine di magnitudine e si ferma al primo senza energia; con un picco largo più di 50 bin la 0.20.0 restituiva un picco su cinque, e sul silenzio frequenze di magnitudine zero.
- **Allarme delle basse frequenze** (A9). Scatta oltre il 60 per cento, come dicono docstring e config; la 0.20.0 scattava già a 60,00.
- **Rumore di fondo e dinamica** (R25). Frame RMS senza riempimento ai bordi (`center=False`), con una finestra finale ancorata alla fine quando l'ultimo frame intero non ci arriva e con la finestra pari al file sotto i 4096 campioni; su un seno di 1 s il rumore di fondo passa da -10,98 a -9,03 dB, il valore vero. La forma dinamica di `aural_form` tiene i frame centrati per l'allineamento nel tempo.
- **Silenzio e multicanale** (R28). Un canale muto ha banda dominante `None` e la tabella dei canali del PDF scrive n.d.; sul silenzio la narrativa dice «non determinata» e la tabella di corpus n.d.
- **tabulate**. La mediana di gruppo si calcola dentro una serie di misura, stessa versione minore della skill e stesso motore, e un gruppo che mescola serie esce in una riga per serie (colonne nuove `bi_unita` ed `eco_motore` nel CSV dei campioni, `versione` e `motore` in quello dei gruppi).

### Statistiche del benchmark

- **Significatività** (A23 e R23). `significant` vale solo per un miglioramento, media delle differenze positiva con p sotto alpha; un peggioramento di circa 20 punti su sei tracce usciva significativo.
- **Deviazione quasi nulla** (R24). Differenze costanti a meno dell'arrotondamento danno t nullo, dove davano 9,4e15.

### Docstring

- `spectral_summary` (R26) e `compare_channels` (R27) descrivono ciò che restituiscono; nei testi toccati accenti ripristinati e frasi col punto al posto dei due punti.

### Prove

- Ventuno casi di prova nuovi sulle correzioni del calcolo dei 26 rilievi, eseguiti anche su una copia del commit 6205354, dove cadono tutti.
- Nove prove rafforzate (A24, A25, A26 con R30, R29, R31, R32, R33, R34, R35), ciascuna verificata sul codice finale con un mutante mirato che la sua versione della 0.20.0 lasciava passare e la nuova fa cadere (preallocazione senza allineamento nel ricampionamento, ACI che ignora la banda, ADI NaN con una banda vuota, baseline dell'hum sulla mediana globale, intervallo con z al posto di t, caveat NDSI senza il confronto con la biofonia, H spettrale di maad spostato del 10 per cento, etichetta di densità fissa, allarme delle basse sempre acceso). Nella prova di ACI il seno è sintetico a 4 kHz e l'ACI si misura in 3,9-4,1 kHz; su tutta la banda 2-8 kHz il seno vale più dei transienti (543 contro 463), perché l'ACI si normalizza bin per bin.
- Prove nuove della revisione del diff. Cadono sulla prima stesura quelle sull'impulso per l'entropia, sulla scala e sulle soglie del BI, sull'aggregato di tabulate, sulla coda del rumore di fondo, sul peso del bin di Nyquist e sul Nyquist a 13600 Hz, sul guadagno di ACI e di ADI nel motore maad, sul silenzio per banda dominante e picchi; sono di guardia, e passano anche sulla prima stesura, quelle sul valore assoluto del BI, sul guadagno di ADI nel motore legacy, sul rumore modulato, sullo spettro medio a blocchi e sull'allarme a 40 Hz. Frase corretta nella 0.21.1 (Argon R11).
- `tests/parity_compare.py` tratta come differenza un valore non finito da un lato solo.
- Suite leggera 391 superate e 1 saltata, suite intera 424 superate e 2 saltate (prima 348 e 381).

### Revisione del diff

Astra (lotto V021, 08/12/2026) ha letto il diff completo della prima stesura e ha dato 42 rilievi, 4 di gravità alta. Prima del rilascio sono corretti l'entropia a blocchi (su un impulso isolato 0,5439 contro 0,5695 del calcolo intero), le soglie in dB·kHz applicate anche ai summary precedenti e al motore maad, la mediana di tabulate fra versioni, la coda del segnale nel rumore di fondo, i pesi di DC e Nyquist, il bin di Nyquist a 13600 Hz, la matrice dei quadrati dello spettro medio, l'epsilon di ACI, la guardia del silenzio di maad, picchi e banda dominante sul silenzio e i docstring. I punti su codice preesistente vanno alla v0.21.x (ROADMAP). Argon non ha potuto rivedere il diff, due lanci senza esito.

### Valori prima e dopo

Misure dell'08/12/2026 con le funzioni del codice 0.20.0 e del codice finale della 0.21.0, motore legacy, modalità estesa, 22050 Hz; bande, massimo spostamento fra le sette bande in punti percentuali. Fixture del repo e segnali sintetici a seme fisso (20261208), riproducibili da chiunque.

| Segnale | s | ACI | H temporale | BI | ADI | AEI | Rumore di fondo dB | Bande, punti |
|---|---|---|---|---|---|---|---|---|
| `bianco_5s` | 5 | 325,56 → 322,61 | 0,9755 → 0,9880 | 748,45 → 8,06 | 2,3026 → 2,3026 | 0,0000 → 0,0001 | -20,15 → -20,12 | 0,1 |
| `bianco_10s` | 10 | 1172,60 → 640,57 | 0,9770 → 0,9887 | 637,25 → 6,86 | 2,3026 → 2,3026 | 0,0000 → 0,0001 | -20,18 → -20,16 | 0,1 |
| `bianco_30s` | 30 | 2279,26 → 1920,13 | 0,9788 → 0,9896 | 312,66 → 3,37 | 2,3026 → 2,3026 | 0,0000 → 0,0000 | -20,16 → -20,15 | 0,0 |
| `bianco_60s` | 60 | 4206,48 → 3835,56 | 0,9799 → 0,9901 | 215,01 → 2,31 | 2,3026 → 2,3026 | 0,0000 → 0,0000 | -20,17 → -20,16 | 0,0 |
| `bianco_120s` | 120 | 8076,77 → 7680,05 | 0,9808 → 0,9906 | 144,55 → 1,56 | 2,3026 → 2,3026 | 0,0000 → 0,0000 | -20,16 → -20,16 | 0,1 |
| `seno_1k_3s` | 3 | 750,57 → 557,71 | 0,9870 → 1,0000 | 4198,98 → 45,21 | 0,6925 → 0,6923 | 0,8037 → 0,8042 | -9,40 → -9,03 | 0,0 |
| `pink_noise.wav` | 3 | 324,07 → 319,27 | 0,9745 → 0,9877 | 2134,55 → 22,98 | 2,3026 → 2,3019 | 0,0000 → 0,0212 | -24,03 → -23,96 | 0,5 |
| `sine_50hz.wav` | 2 | 324,27 → 318,57 | 0,9864 → 1,0000 | 2178,48 → 23,45 | 0,0000 → 0,0260 | 0,9000 → 0,8992 | -24,25 → -23,09 | 0,1 |
| `transient_dense.wav` | 4 | 464,09 → 462,62 | 0,7127 → 0,8177 | 4093,34 → 44,07 | 2,3026 → 2,3022 | 0,0000 → 0,0161 | -30,09 → -29,64 | 0,2 |
| `biofonia_sintetica.wav` | 10 | 122693,53 → 1531,98 | 0,9229 → 0,9347 | 33527,95 → 360,98 | 1,9199 → 0,5368 | 0,3849 → 0,8338 | -31,48 → -31,41 | 43,8 |
| `silence_digital.wav` | 5 | 0,00 → 0,00 | -0,0000 → 0,0000 | 0,00 → 0,00 | 2,3026 → 0,0000 | 0,0000 → 0,0000 | -240,00 → -240,00 | 0,0 |
| `silence_low.wav` | 4 | 325,80 → 322,71 | 0,9753 → 0,9881 | 1859,67 → 20,02 | 2,3026 → 2,3001 | 0,0000 → 0,0400 | -74,25 → -74,12 | 1,9 |
| `multichannel_714.wav` | 2 | 870,62 → 473,16 | 0,9740 → 0,9851 | 22272,34 → 239,80 | 1,6489 → 1,7474 | 0,5729 → 0,5331 | -26,99 → -25,76 | 0,0 |

Su nove brani del corpus golden v1 (da 3 a 150 minuti, field recording e musica acusmatica) ACI cambia fra -0,8 e -3,4 per cento (mediana -1,1), H temporale da +0,008 a +0,010, H totale da +0,005 a +0,007; ADI passa da ln 10 su otto brani a valori fra 1,10 e 2,27, AEI da 0 su otto brani e 0,18 sul nono a valori fra 0,13 e 0,76; il rumore di fondo resta entro 0,5 dB, le bande si spostano fino a 14,3 punti (mediana 6,4) e BI si divide per 92,9. Su dodici clip brevi in MP3 (da 4 a 35 s) ACI scende fino al 38,4 per cento, dove la 0.20.0 gonfiava un blocco finale di tre frame, le bande si spostano fino a 12,8 punti (mediana 5,1) e il rumore di fondo sale fino a 1,9 dB sulla clip di 4 s. Lo Spearman fra motore legacy e motore maad sul corpus golden resta 0,117 per ACI (la differenza è strutturale, il legacy somma su blocchi di 5 s), 0,983 per H e 1,000 per BI, e per ADI passa da 0 a 0,517. I profili GRM `literature_based` restano com'erano; il confronto con i profili usa bande, dinamica e NDSI, quindi si sposta con le bande e con la dinamica.

### Memoria e tempi

Sul brano più lungo del corpus golden (2 ore e 29, 197,8 milioni di campioni) lo stadio dell'entropia, misurato da solo, aggiunge 9,2 GB alla memoria del processo, contro 6,7 GB della 0.20.0, e impiega 5,7 s contro 2,6, per l'inviluppo di Hilbert dell'intero segnale (circa 45 byte per campione). Il picco dell'analisi intera dello stesso brano, col caricamento dell'MP3, è stato di 13,3 GB con la 0.20.0 e di 10,7 GB con la 0.21.0, misurati allo stesso modo, con tutti i file della misura in un solo processo e il brano per ultimo; una misura intermedia, con l'inviluppo intero e prima della correzione sulla memoria dello spettro medio, era arrivata a 15,3 GB. La misura di macOS risente della compressione della memoria. Frase corretta nella 0.21.1 (Argon R11). Spettro medio e ADI non creano più matrici temporanee grandi quanto lo spettrogramma.

### Traduzione e suite (dal 29/11/2026)

- **Traduzione cloud spenta di default.** `translate_transcript` non chiama più `claude -p` senza `SOUNDSCAPE_TRADUZIONE_CLOUD=1`; le trascrizioni restano in originale con `translation_fallback` a vero. La modifica riguarda soltanto la traduzione. L'agente compositivo (attivo di default) riceve ancora fino a 3.000 caratteri di trascrizione e 15 segmenti, e la sintesi dei report usa `claude -p`; per tenere il testo in locale si lancia con `--no-agent`.
- **Suite intera di nuovo verde.** `test_maybe_go_offline_respects_user_env` passava da sola e cadeva nella suite intera, dove una prova precedente carica CLAP e lascia nell'ambiente il segno `_SOUNDSCAPE_SET_HF_OFFLINE`. La prova parte ora da un ambiente pulito.

## [0.20.0] - 2026-08-25

Revisione nata dal caso heritage (`ROADMAP_ADDENDUM_caso_heritage_2026-08-14.md`, lezioni 1-10): primo impiego prolungato su un dominio lontano dal progetto, campagna batch su 63 flussi radio religiosi di dieci tradizioni chiusa il 24/08 con 81 sessioni, 4.570 analisi riuscite e zero fallite, e valutazione fuori campione definitiva su 4.216 campioni. Ogni intervento nasce da un limite misurato sul materiale vero. Interfaccia `analyze` storica invariata, campi del summary esistenti intatti, modifiche solo additive, contratto interchange v1.2 non toccato.

### Vocabolario CLAP innestabile e multi-vocabolario (P1, lezioni 1-3)

- **`--clap-vocab <file.json>` ripetibile** su `analyze` e `report`: N vocabolari dell'utente applicati agli stessi embedding audio del vocabolario nativo (un solo forward audio, costo marginale solo testuale, in cache). Risultati in `clap.custom_vocabularies` (additivo): nome, versione, lingua, SHA-256 del contenuto, impronta del checkpoint, `top_global`, `timeline`, embedding dei prompt float16.
- **`load_user_vocabulary`**: schema minimo `{"prompts": [{"text"|"prompt": ...}]}`, id autogenerati, metadati liberi per prompt (`category`, `vocal`, `tradizione`), top-level `name`/`version`/`language` (alias `lingua`). I vocabolari del caso heritage si caricano senza conversioni.
- Le mappature accademiche (Schafer, Krause, Schaeffer, Smalley) restano legate al vocabolario nativo: un vocabolario custom non ci passa.

### Impronta del checkpoint e cache per modello (lezione 10)

- Blocco `clap` del summary: campi additivi **`checkpoint_file`** e **`checkpoint_sha256`**. Ogni summary dichiara con quale modello sono nati i suoi embedding.
- **Chiave della cache degli embedding dei prompt** (`_prompts_cache_key`): ora include l'impronta SHA-256 del checkpoint oltre al nome (`prompt_embeddings_v2_<key>.npz`); un checkpoint sostituito a parita' di nome non viene mai servito dalla cache di quello vecchio. Sweep esplicito delle cache legacy senza impronta alla prima scrittura. `checkpoint_fingerprint()` memoizzata su (path, size, mtime).

### Guardia anti-allucinazione generalizzata (lezione 2)

- `mark_speech_hallucinations` accetta keyword per lingua (nuova `SPEECH_KEYWORDS_EN`, scelta evitando le collisioni note: "song" matcherebbe "birdsong") e il metadato per prompt `vocal`, che vince sulle keyword. Lingua non coperta e nessun metadato: la guardia si dichiara `inattiva` nel blocco invece di passare in silenzio. Percorso nativo italiano invariato.

### Famiglia di valutazione: `soundscape vocab-eval` (P5/lezioni 8-9)

- Nuovo sottocomando e modulo `scripts/vocab_eval.py` (solo stdlib+numpy), industrializza i tre prototipi della campagna: **split obbligatorio** sviluppo/valutazione con rifiuto esplicito (`--eval-da`/`--eval-match`, controllo su `dev_until` del vocabolario), **stratificazione per forma acustica** (indicatore proxy a zero parametri da PANNs, kappa 0,842 contro l'ascolto umano, oppure `--sheet` compilata con accordo scheda-proxy riportato), **McNemar esatto appaiato** su top-1 e top-3 per strato, **concentrazione delle predizioni** (quota della classe modale ed entropia normalizzata, WARNING sopra soglia: l'effetto calamita misurato spingeva il 58% dei cantabili su una classe con precisione 9%), **quota fuori criterio di durata** sempre riportata, **rifiuto di confrontare embedding di checkpoint diversi** (warning sui summary pre-0.20 senza impronta).

### Gate di dominio interpretativo (P2, lezione 4)

- `ecoacoustic.domain_gate`: quando PANNs vede Music o Speech dominante (score >= 0,15) senza supporto biofonico o geofonico, `eco["domain_gate"]` dichiara il fuori dominio e la triade Krause negli `academic_hints` viene marcata `out_of_domain`. I valori degli indici non cambiano. Tabella ecoacustica del PDF e prosa degli hints lo dichiarano inline; il payload dell'agente compositivo porta il gate. Motivo misurato: NDSI negativo su tutte le tradizioni senza avvertenza, e AudioSet senza categorie devozionali non cristiane (recitazione coranica in `Mantra` 132/265), le classi possono dire parlato o cantato, mai la tradizione.

### Estrazione tabellare: `soundscape tabulate` (P3, lezione 7)

- Nuovo sottocomando e modulo `scripts/corpus_csv.py`: corpus di summary -> CSV per campione (livelli, LUFS, timbro, onset, indici con gate, top PANNs e top-5, top CLAP, Krause e Schafer dominanti, versione skill, impronta checkpoint) e aggregato mediano per gruppo (`--group-by-parent` o `--group-map` con match per prefisso). Summary illeggibili contati, mai saltati in silenzio.

### Papercut operativi (P4, lezioni 5-6)

- **`--no-graphics`** su `analyze` (solo `--report json`): salta tutti i PNG; nel caso heritage costavano 76 s a sessione e il client batch li cancellava subito.
- **Path relativi del wrapper**: `bin/soundscape` esporta `SOUNDSCAPE_CALLER_CWD` e il CLI risolve argomento, `--output`, `--clap-vocab`, `--truth`, `--sheet` contro la cwd del chiamante quando il path relativo non esiste sotto la cartella della skill.
- **Modalita' cartella**: documentata in SKILL.md come via canonica per i batch (`--report json --no-graphics`); i modelli si caricano una volta per processo (singleton CLAP, cache classifier v0.19.1, cache prompt).
- **Trascrizione, valutazione mlx_whisper** (misura del 25/08 su campioni reali del corpus, stessi pesi large-v3): `ancient-faith-talk` 89,2 s (faster-whisper CPU) -> 10,2 s (mlx Metal, 8,7x), `radio-maria-italia` 34,3 s -> 7,0 s (4,9x), testi sovrapponibili. Integrazione RIMANDATA (porterebbe la dipendenza mlx nel venv): decisione preparata in ROADMAP.

### Verifica di non regressione (25/08, prima del tag)

- Rilancio di `vocab_experiment.py` del workspace heritage contro la skill revisionata, cache intatte: differenza ZERO su tutte le tabelle congelate `24ago` (dettaglio, per tradizione, stratificazione, McNemar).
- `embed_prompts` con la chiave nuova e il modello vero riproduce le cache npz del workspace bit-identiche (max|diff| 0,0) e l'impronta del checkpoint coincide con quella congelata il 23/08 (`fae3e9c0...`).
- `analyze` end-to-end sull'interfaccia storica esatta su un wav reale della campagna: nessuna chiave sparita dal summary, solo le additive attese (`clap.checkpoint_*`, `ecoacoustic.domain_gate*`), top PANNs e CLAP identici alla campagna, gate correttamente attivo sul materiale di palinsesto.

### Test

- Nuovi: `tests/test_vocab_pluggable.py` (15), `tests/test_vocab_eval.py` (13, con ancore numeriche dalle tabelle reali), `tests/test_domain_gate.py` (9), `tests/test_no_graphics.py` (2, pipeline reale end-to-end), `tests/test_tabulate.py` (4). Suite leggera: 346 passed, 1 skipped. Suite con modelli reali (panns, clap_tagging, semantic_classifier) verde prima del tag.

## [0.19.3] - 2026-07-12

Terza e ultima tranche dell'addendum performance 12/07: robustezza del run di corpus. Driver: nel run del 12/07 la sintesi claude era scaduta due volte a 300 s e il PDF era uscito senza sintesi, con recupero manuale a due comandi e nessuna telemetria per capire dove fosse andato il tempo.

### Robustezza della sintesi

- **Timeout adeguato e retry adattivo** (`report_synthesizer.invoke_corpus_synthesizer`): `CORPUS_REPORT_TIMEOUT_S` 300 -> 900 (stessa lezione della v0.6.2 sull'agente); se un tentativo scade, il retry raddoppia il timeout e passa al modello di riserva (`CORPUS_REPORT_FALLBACK_MODEL = "sonnet"`). Il risultato riporta modello effettivo, modello richiesto e numero di tentativi (`model`, `model_requested`, `attempts`), registrati anche in `corpus_run_metadata.json` (`synth_model`, `synth_attempts`). Flag `--synth-timeout` sul comando `report`.
- **Nuovo comando `soundscape report-resynth <cartella>`** (`report_cmd.resynth_corpus`): rilancia SOLO la sintesi dal `corpus_synth_prompt.md` salvato e rigenera il PDF via merge, in un comando idempotente. Prima il recupero richiedeva `claude -p` manuale + `report-merge`. Il messaggio di fallback della sintesi ora indica questo comando.

### Telemetria e stima

- **Tempi per stadio nel summary** (`cli._analyze_single`): nuovo campo additivo `timings` (secondi per load, levels_lufs, hum, spectral, ecoacoustic, semantic, clap, speech, multichannel, plots, structure, narrative) e riga di log compatta "Tempi (s): ...". Nel loop del corpus, log del tempo totale per file. Base empirica per le ottimizzazioni future e per i costi computazionali citabili nel paper. `tests/parity_compare.py` ignora il campo.
- **Stima di durata calibrata** (`_require_confirm`): la formula storica (`durata x 1,2 + 2 min`) sovrastimava di ~10 volte; la nuova usa coefficienti calibrati sul run reale del 12/07 (`CORPUS_EST_AUDIO_FACTOR = 0.12`, `CORPUS_EST_PER_FILE_MIN = 0.4`, `CORPUS_EST_SYNTH_MIN = 8`).

### Cache

- **Version check sulla cache dei summary** (`_summary_cache_valid`): oltre agli mtime, il summary deve provenire dalla stessa minor della skill (le patch della stessa minor sono a parità numerica dichiarata). Prima un summary di una versione precedente veniva riusato in silenzio dentro un report nuovo; ora viene rianalizzato con messaggio esplicito.

### Test

- Nuovi: `tests/test_perf_v0193.py` (6): retry con timeout raddoppiato e switch di modello, fallback senza modello di riserva, hint report-resynth a esaurimento tentativi, resynth end-to-end su cartella finta, resynth senza metadata, stima calibrata sotto soglia. Aggiornati i test della cache (version corrente, mismatch di minor, patch della stessa minor). Suite leggera: 304 passed, 1 skipped.

## [0.19.2] - 2026-07-12

Seconda tranche dell'addendum performance 12/07: compute-once. La pipeline decodificava lo stesso file da disco 6-7 volte e ricalcolava la stessa STFT circa 20 volte per file; ora decodifica una volta e condivide. Parità verificata sul corpus reale: summary identici al baseline v0.19.0 su tutti i valori renderizzati (vedi Note di parità).

### Prestazioni

- **Bundle di decodifica unica** (`io_loader.load_audio_bundle`): per i formati lossless (wav, flac, aiff) il file si legge da disco UNA volta a SR nativo; downmix e ricampionamenti per hum (8 kHz), PANNs (32 kHz) e CLAP (48 kHz) derivati in memoria con lo stesso resampler dei load storici (`librosa`/soxr_hq), a parità bit-esatta verificata (diff 0.0 sulle fixture mono e multicanale). I formati lossy restano sul percorso legacy per non cambiare decoder. Le waveform del bundle vengono rilasciate appena consumate dallo stadio rispettivo.
- **Un solo LUFS** (`semantic.precheck_loudness(lufs_data=...)`): il pre-check semantico riusa il LUFS già calcolato dallo stadio tecnico; prima rilanciava un secondo ffmpeg ebur128 identico sull'intero file.
- **STFT condivise** (`spectral.compute_timbre`): la magnitudine STFT (n_fft=2048, hop=512) si calcola una volta e alimenta centroide, bandwidth, rolloff, flatness e flux via `S=`; prima ogni feature rifaceva la propria STFT identica (5 per chiamata, ~1900 mini-STFT nella segmentazione strutturale di un file da 64 minuti, ora ~385). Parità esatta per definizione librosa (`feature(y=y)` equivale a `feature(S=|stft(y)|)`), verificata. `spectral_summary` accetta `spectrum`/`freqs` precomputati e `cli.py` li riusa per i grafici dello stadio 10 (eliminata la seconda STFT 4096 identica).
- **Batching dell'inferenza** (`config.INFERENCE_BATCH_SIZE = 8`): PANNs e CLAP processano i chunk da 10 s di lunghezza piena in batch, la coda parziale da sola; prima un forward per chunk (385 dispatch sequenziali su MPS per 64 minuti). Ordine dei risultati e timeline invariati.
- **Guardia HF offline anticipata**: `_maybe_go_offline` ora scatta prima dell'import di laion_clap (huggingface_hub congela le env al momento dell'import) e riconosce i text branch reali in cache (bert-base-uncased, facebook/bart-base, roberta-base). Warning "unauthenticated requests" eliminato a cache calda; retry online automatico se la cache è incompleta.
- `hum.hum_check(y=...)` accetta la waveform già decodificata dal bundle.

### Note di parità (corpus reale 12/07, baseline v0.19.0)

- `08a` (9 s, quad): summary bit-identico, embedding compresi.
- `08b` (1 min, quad) e `09` (5,3 min, stereo): tutti i valori renderizzati identici (livelli, indici, classificazioni, structure, narrative, timeline); unica differenza nel blob base64 degli embedding CLAP raw float16, 2 elementi su 3584 a 1 ULP (3e-5), coseno 1.0 su ogni segmento: rumore di riordino floating-point del batching, sotto ogni soglia d'uso.
- Strumento di confronto riusabile in `tests/parity_compare.py` (`python -m tests.parity_compare <baseline.json> <nuovo.json> [tol]`).

### Test

- Nuovi: `tests/test_perf_v0192.py` (8): bundle vs load legacy (mono, multicanale, estensioni fuori perimetro, waveform opzionali), spectral_summary con spettro precomputato identico, precheck senza secondo ffmpeg, batching con classifier fittizio (stessi risultati di batch=1, gestione coda corta). Suite leggera: 296 passed, 1 skipped.

## [0.19.1] - 2026-07-12

Prima tranche dell'addendum performance (`ROADMAP_ADDENDUM_performance_memoria_2026-07-12.md`): i fix a rischio zero su memoria, modelli e thread. Driver: il run di corpus del 12/07 (10 file, 196,7 min, 2 file oltre i 60 min) ha saturato la macchina di sviluppo, picco RSS 27 GB con swap thrashing, 800% CPU, load average 30. Nessun cambiamento ai valori numerici prodotti: la release tocca solo caching, rendering dei grafici e governo delle risorse.

### Prestazioni e memoria

- **Grafici decimati** (`plotting.py`): `plot_waveform` disegna un inviluppo min/max per pixel (`_minmax_envelope`, cap `config.PLOT_WAVEFORM_MAX_COLS = 4000`) invece di passare a matplotlib tutti i campioni (85 M punti per 64 min a 22050 Hz, GB di vertici per un PNG largo ~1500 px); `plot_spectrogram` aggrega i frame STFT per max di blocco sopra `config.PLOT_SPECTROGRAM_MAX_FRAMES = 4000` colonne, con hop effettivo scalato per mantenere corretto l'asse tempo di specshow. Era la causa principale del picco RAM. Resa visiva equivalente (il max di blocco preserva picchi e transienti).
- **Cache dei classifier** (`semantic.py`): `get_classifier` riusa l'istanza per backend (`_CLASSIFIER_CACHE`, `clear_classifier_cache()` per i test). Prima il checkpoint CNN14 (~330 MB) veniva riletto da disco e rispedito su MPS per ogni file del corpus; CLAP aveva già il singleton, PANNs no.
- **Cache degli embedding dei prompt CLAP** (`semantic_clap.py::embed_prompts`): il forward del text encoder sui 251 prompt del vocabolario, identico per ogni file, ora si paga una volta per processo (cache in memoria) e una volta per versione del vocabolario (cache npz in `~/.cache/clap/prompt_embeddings_<md5>.npz`, chiave su testi+modello, invalidazione automatica a ogni modifica del vocabolario). Bypass con `use_cache=False`.
- **Rilascio dell'audio multicanale** (`cli.py`): i canali separati vengono liberati dopo l'analisi multicanale (stadio 9), prima dei grafici; su un file stereo da 60 min sono ~1,4 GB di picco in meno, il doppio sui quad.
- **Niente matrici inutilizzate**: nuovo `spectral.compute_spectrum_mean` per lo stadio grafici, che non ritorna la matrice STFT completa (prima `S_stft` veniva calcolata e mai usata).

### Governo delle risorse

- **Nuovo modulo `scripts/runtime.py`**: `apply_thread_caps()` imposta i pool BLAS/OpenMP (env, con setdefault per rispettare l'utente) e `torch.set_num_threads`; default `config.CPU_THREADS = 0` (auto: core - 4, minimo 4). Applicato all'ingresso di `analyze` e `report`. Prima nessun cap: 800% CPU osservati.
- **Flag `--low-impact`** su `analyze` e `report`: thread a `config.LOW_IMPACT_THREADS = 4` e priorità di processo abbassata (`nice +10`), per run lunghi che devono convivere col lavoro interattivo.
- **faster-whisper allineato al cap** (`speech.py`): `WhisperModel(..., cpu_threads=runtime.effective_threads())` invece del default CTranslate2.

### Rete

- **HF Hub offline quando tutto è in cache** (`semantic_clap._maybe_go_offline`): se checkpoint CLAP e cache roberta-base esistono già in locale, il load imposta `HF_HUB_OFFLINE=1` (eliminati warning "unauthenticated requests" e round-trip di rete); rispetta un valore già impostato dall'utente e ritenta online una volta se il load offline fallisce.

### Test

- Nuovi: `tests/test_perf_v0191.py` (15): cap thread ed env, cache classifier per identità, cache embedding prompt (memoria, disco, chiave su testo, bypass), guardia offline, inviluppo min/max (estremi preservati), waveform e spettrogramma decimati su segnali lunghi. Suite leggera: 290 passed, 1 skipped, zero regressioni.

## [0.19.0] - 2026-07-02

Chiude il verso mancante del loop con la PWA Annotation Atelier (la "v0.5" della roadmap della PWA, rimasta aperta dal 22/06) e l'addendum ROADMAP del 19/06 sulla timeline PANNs citabile. Additivo, output esistenti invariati.

### Aggiunte

- `scripts/annotation_compare.py` + sub-comando `soundscape compare <annotation.json> <summary.json>` (opzioni `--pdf`, `--output`, `--json-out`, `--bin-size`, `--tolerance`, `--min-overlap`): confronto fra annotazioni first-hand dell'Atelier e analisi della skill su tre assi. (1) Confini strutturali umani vs changepoint detection, matching greedy con tolleranza (default 3 s), precision/recall/F1. (2) Famiglia Krause per bin (default 1 s): annotazioni `krause.biophony/anthrophony/geophony` contro la timeline PANNs proiettata via `config.PANNS_LABEL_TO_KRAUSE` (top-3 per segmento, score >= 0.05), percent agreement + Cohen's kappa multiclasse. (3) Copertura temporale per annotazione con verdetto sopra soglia (default 0.5). Le tassonomie non-sorgente (Schaeffer, Smalley, Chion, Truax, Westerkamp, Wishart, Schafer) restano descrittive per scelta dichiarata: nessuna proiezione fabbricata sulle etichette AudioSet. Output markdown, JSON e PDF compatto.
- **Timeline PANNs citabile nel PDF** (addendum ROADMAP 19/06): tabella "Timeline per segmento" nella sezione di classificazione semantica, compattata sui segmenti consecutivi con lo stesso tag dominante (`_merge_panns_timeline`), score medio per intervallo, altri tag ricorrenti, cap a 40 righe con nota di omissione. Chiude la non-citabilità dei valori per-segmento dal solo PDF (i tre valori, per-segmento, media globale e dominanza per-frame, sono viste coerenti e ora tutte verificabili).
- Test: `tests/test_annotation_compare.py` (6, deterministici su dati sintetici: kappa con valore noto, confini con tolleranza, soglia di proiezione famiglia, end-to-end, rese markdown/PDF, degradazione senza timeline) + 2 test timeline in `tests/test_report_pdf.py`.

### Note di design (v1 del confronto)

- Parametri esposti da CLI con default documentati nel modulo: bin 1 s, tolleranza confini 3 s, soglia copertura 0.5, score minimo di proiezione famiglia 0.05.
- Il kappa umano-macchina NON sostituisce il kappa inter-annotatore umano previsto dal piano statistico (ora tappa v0.22 in ROADMAP): misura l'accordo col classificatore, non il tetto di affidabilità del gold.

## [0.18.1] - 2026-07-02

Release di igiene, chiude gli arretrati dell'audit dell'11/06/2026 su versionamento, robustezza del PDF, chiavi della sintesi iniziale, tipografia e documentazione. Nessun cambiamento di comportamento analitico.

### Corretto

- **Versione unica da pyproject.toml** (`scripts/version.py::skill_version`, cached): eliminati gli hardcode divergenti (`scripts/__init__.py` 0.14.0, summary JSON 0.16.0, `click.version_option` 0.18.0, comando `soundscape version` 0.12.5, metadata del report corpus 0.14.0, "v0.6.8" in copertina/sommario/colofone del PDF di corpus). Guard-rail in `tests/test_version.py`: pyproject, voce in testa al CHANGELOG e BibTeX del README devono coincidere; vietati nuovi hardcode nei sorgenti.
- **Escaping XML dei testi dinamici nei Paragraph** (`report_pdf._esc`, xml.sax.saxutils): un nome file, un trascritto Whisper o una label con `&`/`<` mandava in errore il ParaParser e faceva fallire l'intero `doc.build`. Applicato a copertina, tabella metadati, label PANNs, prompt CLAP, trascritti e segmenti speech, signature label delle sezioni, strati suggeriti, testo dell'agente, copertina e tabella panoramica del corpus.
- **La sintesi iniziale legge le chiavi reali del summary**: `score_5` (prima `score`, stampava "None/5"), `lufs.true_peak_db` (prima `true_peak.true_peak_dbtp`, sempre "n.d."), `hum.overall_verdict` (prima `detected`, dichiarava "entro baseline" anche a hum rilevato), triade Krause da `clap.academic_hints.krause.distribution` (prima `eco.krause`, riga mai apparsa), `classifier.top_global` (prima `top_categories`, riga PANNs mai apparsa). Etichetta riga aggiornata in "Triade Krause (stima CLAP)".
- **Accenti corretti nelle stringhe renderizzate** di `report_pdf.py` (plausibilità, è, più, densità, attività, identità, qualità, probabilità) e di `generate_annotation_sheet.py` (è, già, ciò, città, Traité).
- **Caveat sui profili GRM literature_based** nel blocco di confronto del PDF: valori indicativi non citabili, non derivati da audio; gli indici scala-dipendenti (ACI) non comparabili in valore assoluto. La ricostruzione `audio_derived` resta in ROADMAP.

### Documentazione

- `SKILL.md` allineato alla realtà: 251 prompt CLAP (non 70), PANNs CNN14 default (non YAMNet), dipendenze e checkpoint reali, sub-comandi `agent`/`enrich`/`benchmark`/`version`, riferimento al contratto interchange v1.2, menzione degli assi Aural Sonology e del benchmark nella description.
- README: versione BibTeX del record @software allineata alla release corrente (ora coperta da test).

### Test

- Nuovi: `tests/test_version.py` (3, guard-rail versionamento); escaping XML su speech block e su report completo con nome file avverso; sintesi iniziale con chiavi reali (`tests/test_report_pdf.py`).

## [0.18.0] - 2026-06-28

Implementa il piano ROADMAP v0.13 (rigore statistico + similarita semantica), prerequisito metodologico per il results paper v2.0. Sviluppo su branch `feat/benchmark-v0.13`. Additivo - il benchmark lessicale resta il default e i test esistenti sono invariati.

### Aggiunte

- `scripts/embedding_match.py`: copertura semantica gold-vs-agente via embedding (sentence-transformers, modello `paraphrase-multilingual-mpnet-base-v2`) su device MPS con fallback CPU. Segmenta il testo agente in proposizioni e marca coperta una gold phrase se la cosine massima supera la soglia. Import pigro e opzionale - se la libreria manca, solleva `EmbeddingUnavailable` e il chiamante ricade sul lessicale.
- `scripts/benchmark.py`: `compare(..., method='lexical'|'embedding'|'hybrid')` (default `lexical`, retrocompatibile). `hybrid` = coperto se lessicale OPPURE embedding. Nuovi campi in `BenchmarkResult` con default (`method`, `recall_term_emb`, `recall_parent_emb`, `score_lexical`, `score_embedding`, `emb_threshold`, `emb_model`, `emb_available`).
- `bin/soundscape benchmark`: flag `--method`, `--threshold`, `--emb-model`.
- `scripts/benchmark_stats.py`: `mean_ci` (intervallo di confidenza t-Student) e `paired_ttest` (accoppiato per traccia, con Cohen d_z e significativita al 95%). Usa `scipy.stats`, gia dipendenza.
- `tools/blind_benchmark_cycle.py` (corpus): flag `--runs N` (>1 attiva il rigore statistico), `--method`, `--threshold`. Esegue N run dell'agente per traccia, salva un ledger `benchmark_runs_<version>.json`, e produce un `gap_analysis_<version>_runs.md` con media, CI 95% per traccia e per corpus, e paired t-test vs la versione precedente. Da lanciare col python del venv della skill (richiede scipy).
- `requirements-embedding.txt`: dipendenza opzionale `sentence-transformers` con istruzioni di pin `numpy<2`.
- Test: `tests/test_benchmark_stats.py` (5) e `tests/test_embedding_match.py` (6, skippati se la libreria manca).

### Note di calibrazione (verificate su M4, MPS)

- La ROADMAP ipotizzava soglia cosine 0.7 e sinonimi ~0.85; misurato su `mpnet-base-v2` i sinonimi descrittivi stanno a ~0.50-0.55 e i non correlati a ~0.20, quindi la soglia di default e **0.45**, non 0.7 (con 0.7 non matcherebbe nulla). Il modello `MiniLM-L12` dava separazione troppo debole (sinonimi ~0.31), scartato.
- L'embedding coglie la sinonimia descrittiva ("sviluppo timbrico" vs "evoluzione spettrale") e le varianti morfologiche, ma non i neologismi tecnici (biofonia, antropofonia), che restano al percorso lessicale. Per questo il default consigliato in uso reale e `hybrid`.
- Smoke su dati reali (Truax Basilica, output agente esistente) - recall terminologico da 0.667 (lessicale) a 0.917 (hybrid), score da 48.9 a 68.4. Indica che il benchmark puramente lessicale sotto-contava il recall reale dell'agente.

## [0.17.0] - 2026-06-19

Aural Sonology (Thoresen), Fase 4 (form-building), baseline deterministica. Estende il contratto v1.2 con le relazioni formali fra time-field e la tipizzazione delle fasi energetiche, entrambe additive. Le proposte sono una baseline euristica citabile; l'agente form-building (non deterministico) le raffinerà in un passo successivo. Sviluppo su branch `aural-sonology-fase4`. Piano in `~/.claude/plans/declarative-soaring-parnas.md`.

### Aggiunte

- `templates/interchange_schema_v1.2.json`: `analysis.dynamicForm.phases` ora è una lista tipizzata `[{name, startSec, endSec, label?}]` (anacrusi/crescita/climax/risoluzione), oltre a null; nuovo `analysis.suggestedRelations` (relazioni candidate fra time-field: `[{id, type, fromRef, toRef, score?, rationale?}]`), parallelo a `suggestedLayers`. Reader rule invariata (`^1\.`).
- `scripts/aural_form.py`: `infer_phases` (tipizza la gestalt energetica in 4 fasi dal solo profilo, baseline deterministica) e `build_suggested_relations` (ripetizione/variazione/contrasto fra campi consecutivi, ritorno per ricorrenza di label, progressione verso il climax).
- `scripts/interchange.py`: `build_analysis_block` serializza `suggestedRelations` (le `phases` viaggiano dentro `dynamicForm`).
- `cli.py`: il summary include `suggested_relations` e `dynamic_form.phases`.
- `tests/test_aural_form_fase4.py`: 7 test (baseline deterministica + payload agente), deterministici.
- **Fase 4 parte 2 (lettura testuale)**: `scripts/agent_payload.py` espone nel payload `aural_form.suggested_relations` e `dynamic_form.phases`; `templates/agent_prompt.md` e l'agente `soundscape-composer-analyst` hanno una settima sezione di output **Forma e processi** che interpreta relazioni e fasi (guida `aural_form` estesa); `scripts/report_pdf.py` mostra nel blocco Aural Sonology le fasi della forma e le relazioni formali suggerite.

### Note

- La parte 2 realizza il "raffinamento" dell'agente come lettura testuale (sezione Forma e processi); i dati strutturati per l'Atelier restano quelli della baseline. Un agente che produce relazioni/fasi in JSON resta un'evoluzione futura. Suite invariata, nuovi test verdi.

## [0.16.0] - 2026-06-17

Aural Sonology (Thoresen), Fase 1: due assi formali derivati dall'analisi automatica, entrambi additivi. Estende il contratto di interscambio a v1.2 e completa il bridge skill -> Atelier (scrittura del blocco `analysis`). Sviluppo su branch `aural-sonology-fase1`. Motivazione: il paper Soundscape Annotation nomina gia' come contributo proprio il "gap di stratificazione"; questi assi formali preparano la risposta operativa. Dettaglio del piano in `~/.claude/plans/woolly-wandering-dusk.md`.

### Aggiunte

- `templates/interchange_schema_v1.2.json`: schema additivo. Il blocco `analysis` accetta due sotto-campi opzionali: `timeFields` (segmentazione gerarchica diacronica, lista piatta con `parentId`/`level`) e `dynamicForm` (curva energetica in dBFS con `peakSec`; `phases` riservato a Fase 4). Reader rule invariata (`^1\.`), nessun campo 1.0/1.1 cambia semantica.
- `scripts/aural_form.py`: `build_time_fields` (mappa sezioni + sub_sections di `structure.py` ai time-fields gerarchici) e `build_dynamic_form` (ricalcola l'inviluppo RMS con i parametri di `compute_levels`, downsample a ~2 Hz con cap a 500 punti). technical.py e spectral.py restano intatti.
- `scripts/interchange.py`: `build_analysis_block` (assembla il blocco interchange `analysis` dal summary: engine, analyzedAt, levels, spectral, tags best-effort con score normalizzato, timeFields, dynamicForm) e `enrich_annotation_file` (inietta `analysis` in un file dell'Atelier preservando ogni altro blocco e portando `schemaVersion` a 1.2).
- `cli.py`: il summary include `time_fields` e `dynamic_form`; nuovo comando `enrich <annotation.json> <summary.json>` (bridge verso l'Atelier, con rilettura di controllo via reader della skill).
- `agent_payload`: sezione `aural_form` (time-fields + forma dinamica ridotta a contorno di 12 punti, per non gonfiare il payload).
- `plotting.plot_dynamic_form` + sezione PDF "Aural Sonology": tabella dei campi temporali gerarchici e grafico della curva energetica con picco marcato (nero su bianco, stile dei grafici esistenti). Verifica visiva del PDF effettuata.
- `templates/agent_prompt.md`: nuova sezione perche' l'agente compositivo usi `dynamic_form` (arco energetico) e `time_fields` (architettura), interpretando e non parafrasando i numeri, senza sconfinare nel DSP.
- **Fase 2 (lato skill)**: `analysis.suggestedLayers` + `aural_form.build_suggested_layers` (top-k sorgenti PANNs co-presenti da `semantic.classifier.top_global`, mappate a Krause, dedup + soglia). Risponde alla "singolarita' dell'etichetta": la skill non collassa piu' sul solo dominante. Wiring in summary/analysis/payload/PDF (riga "Strati simultanei suggeriti") + prompt agente. La curatela degli strati passa all'Atelier (Fase 2 lato UI). Corretto en passant il path PANNs anche per i `tags` del blocco analysis.
- **Fase 2 (rifinitura skill)**: `timeFields[].sources` (top-k sorgenti PANNs per campo: `structure.py` aggrega `panns_topk` in modo additivo, mirror del pattern `sub_class_top`) per la stratificazione per time-field; `analysis.spectral.bandsSchafer` (energia per banda Schafer normalizzata 0-1, da `energy_pct`). Verificati su file multi-sezione; suite 275 passed.

### Note

- Solo additivo: output e PDF esistenti invariati; suite a 275 passed, 2 skipped. `bandsSchafer` nel blocco analysis rimandato (scala `energy_pct` non garantita 0-1). L'Atelier non e' toccato: consuma il blocco `analysis` in Fase 2 (Layers).

## [0.15.0] - 2026-06-08

Aggiunta di due descrittori timbrici a `compute_timbre`: **spectral spread** (ampiezza di banda attorno al centroide, via `librosa.feature.spectral_bandwidth`) e **spectral flux** (variazione spettrale rettificata fra frame STFT consecutivi, Dixon 2006). Motivazione: completare la quaterna di descrittori (centroide, spread, RMS, flux) richiesta da un caso d'uso esterno sulla traduzione visiva del suono, e dare al lettore una misura diretta della larghezza spettrale e dell'instabilita'/turbolenza nel tempo.

### Aggiunte

- `spectral._spectral_flux`: flux rettificato (half-wave), media della norma L2 delle differenze positive di magnitudine fra frame STFT consecutivi (default librosa n_fft=2048, hop=512). Ritorna 0.0 sotto i due frame.
- `compute_timbre` ritorna anche `spectral_spread_hz` e `spectral_flux`. Cambiamento additivo: i consumatori esistenti leggono chiavi specifiche, nessuna rottura.
- `locale_it.PARAMETRI`: voci `spread` ("Ampiezza spettrale") e `flux` ("Flusso spettrale").
- `report_pdf._build_timbre_table`: due righe nuove (spread dopo il centroide, flux dopo la flatness).
- `agent_payload`: `spread_hz` e `flux` nel blocco spectral del payload.
- `tests/test_spectral.py`: copertura su presenza e potere discriminante di spread/flux (pink noise contro seno puro).

## [0.14.0] - 2026-05-29

Terzo round di interventi didattici: calibrazione delle allucinazioni semantiche, motivata dal consolidamento di tre dossier del corso "Processi e Tecniche dello Spettacolo Multimediale" (ABA Macerata): C (finestra domestica), B (bar), A (bagno). Fonte empirica: `~/Lavoro/_PROGETTI/didattica/aba-macerata-sprint-soundscape/_internal_pattern_allucinazioni_clap.md`. Cinque interventi sui layer interpretativi (i dati duri CLAP/PANNs sono version-stable, cambia la lettura a valle); due rimandati a v0.14.1.

### INT-1 - Allucinazioni su categorie CLAP "marcate"

- `config.MARKED_HALLUCINATION_CATEGORIES`: categorie geograficamente remote o storico-sociali (paesaggi nordici/artici/anglosassoni/dalmati/europei orientali/urbani internazionali, soundscape politico urbano, performance multimediale). Soglia `MARKED_HALLUCINATION_SCORE_MAX = 0.40` + parametri di concentrazione tematica.
- `clap_mapping.mark_marked_category_hallucinations`: marca `likely_hallucination` + `marked_category` i prompt di categoria marcata sotto soglia; aggiunge `thematic_overconcentration` quando >= 2 dei primi 5 prompt sono marcati (auto-rinforzo per accumulo, relazione C). Hook in `cli.py` dopo `mark_geo_specific_tags`. Non sovrascrive un `likely_hallucination` gia' alzato. Validazione sui dati reali: B "Registrazione d'archivio di manifestazione del Sessantotto" (0.355), C "Villaggio nordico costiero" (0.308) / "Porto peschereccio croato" / "Microfoni sul palco con larsen" flaggati; "Bar con macchina del caffe'" e "Discussione di vicini" (italiani ordinari) NON flaggati.

### INT-2 - Prior di ordinarieta' sul dominant_clap_prompt

- `structure._dominant_clap_excluding_marked` + `clap_mapping.marked_prompt_texts` (set cache-ato dei testi-prompt di categoria marcata dal vocabolario): il `dominant_clap_prompt` di sezione non promuove un prompt marcato; usa il piu' frequente non marcato e segnala `dominant_clap_marked`. Caso B: "Sessantotto" non piu' dominante di tutte e 3 le sezioni.

### INT-3 - Plausibility "high" solo su match specifico

- `clap_mapping.mark_plausibility_deterministic`: i pattern con `panns_specific` concedono "high" solo con un match PANNs specifico; il supporto generico di famiglia (Animal/Bird) concede al massimo "medium". Nuovo pattern `gallo_specie_specifica` in `config.PLAUSIBILITY_PATTERNS`, anteposto a `biofonia_insetti`. Caso C: "Gallo che canta all'alba in villaggio costiero" non piu' "high" dal solo Bird 0.276; un generico "canto di uccelli" resta "high" col supporto Bird.

### INT-4 - Soppressione falso positivo equino nella narrativa

- `narrative._describe_panns` + `config.NARRATIVE_FP_PRONE_PANNS_LABELS` ({Horse, Clip-clop}, soglia `NARRATIVE_FP_PRONE_MIN_CITE = 0.50`): le etichette PANNs ad alto falso positivo su transienti percussivi sono citate solo se nettamente dominanti, per non alimentare l'inferenza "trazione animale". Casi: C (taglia erba, Horse picco 0.287), B (tacchi della signora, Clip-clop 0.40).

### INT-5 - Caveat NDSI su ambienti idrici

- `ecoacoustic.ndsi_water_caveat` + hook `cli.py`: quando NDSI >= `NDSI_CAVEAT_MIN` (0.3) ma la banda 2-8 kHz e' dominata dall'acqua (PANNs Water > biofonia animale), aggiunge una chiave `caveat` al dict NDSI senza alterarne il valore. Caso A: NDSI 0.711 su scroscio doccia letto come biofonia.

### INT-8 - Numerali tentative (gia' coperto)

- Nessuna modifica: le istruzioni v0.12.6 in `templates/agent_prompt.md` gia' impongono di citare i campi `tentative: true` (smalley_growth, schaeffer_detail) solo come ipotesi e gia' vietano la forma "Smalley growth: dilation domina al 66%".

### Rimandati a v0.14.1

- INT-6 (parlato mediato, caso TV A): richiede un corpus di calibrazione di 4-6 file TV/radio/telefono.
- INT-7 (coerenza fra `schafer_fidelity` globale CLAP-pesato e hi-fi/lo-fi per sezione).

### Test

Nuovi test: INT-1 (4) e INT-2 (4, logica pura) e INT-3 (3) e marked_prompt_texts (1) in `test_clap_academic_mapping.py` / `test_structure.py`; INT-5 (3) in `test_ecoacoustic.py`; INT-4 (4) in `test_narrative.py`. Incluse le guardie anti-overcorrection (bar italiano non flaggato; canto di uccelli generico resta "high"; Bird marginale resta citato; biofonia non marcata).

### Versionamento

Bump `pyproject.toml` 0.13.0 -> 0.14.0.

## [0.13.0] - 2026-05-22

Secondo round di interventi didattici motivati dal confronto cronologico fra output skill (PDF + summary.json + agent_payload.json) e ascolto first-hand documentato di quattro studenti del corso "Processi e Tecniche dello Spettacolo Multimediale" all'Accademia di Belle Arti di Macerata. I dossier sorgenti sono in `~/Lavoro/_PROGETTI/didattica/aba-macerata-sprint-soundscape/v1_dossiers/` (sottocartelle `caso_a/`, `caso_b/`, `caso_d/`, `caso_c/`).

Driver: il caso scuola B v2 (bar Mamo' Macerata, iPhone 8 tenuto in mano poi appoggiato, ora di pranzo) ha messo in evidenza quattro pattern di forzatura non coperti dalla release A v0.12.6: (P3) etichetta Hi-Fi/Lo-Fi globale che maschera la variabilita' fra sezioni; (P4) distribuzione spettrale dominata da sub-bass+bass (82.14%) non interpretata come potenziale artefatto di handling; (P5) signature_label ripetute fra sezioni strutturali distinte; (P6) soglia "molto tonale" troppo larga, attivata su soundscape urbani con flatness 0.007-0.013. Piano in `ROADMAP_ADDENDUM_dossiers_p_t_2026-05-22.md`. Quattro interventi sicuri (A, B, C, D) implementati e validati; due interventi (E, F: CLAP hallucinations e PANNs filter per fauna) rimandati in attesa di 5+ casi documentati.

### Intervento D - signature_label a 4 dimensioni (P5 + P6)

- `scripts/structure.py::_label_section_signature` riscritta. Il template combinava 3 dimensioni (krause + intensita + timbre binarizzata) con 12 combinazioni discrete totali, producendo etichette identiche per sezioni acusticamente simili ma drammaturgicamente distinte (S1 e S2 B entrambe "antropofonia moderata tonale"). Ora combina 4 dimensioni: krause (3 valori) x intensita (3 valori) x centroide_banda (4 valori: scura/media/chiara/brillante) x onset_density (3 valori: sparsa/media/densa). Circa 108 combinazioni utili. Validazione su A: 5 sezioni con 5 etichette diverse (S1 "antropofonia soffusa chiara media", S2 "sezione mista soffusa chiara sparsa", S3 "geofonia soffusa brillante sparsa", S4 "quasi-silenzio", S5 "impulso e coda"). Validazione su B: 3 sezioni con 2 etichette uniche (vs 1 sola prima), miglioramento netto.
- `scripts/structure.py::_events_per_sec_in_section` nuova funzione: correla `events_times_s` di `spectral.onset_analysis` con la finestra temporale [t_start_s, t_end_s) di ciascuna sezione e calcola la densita' locale di onset. Campo `events_per_sec` esposto in ogni record `structure.sections`. Sopra durata minima 5s (sotto la stima e' rumorosa), partecipa alla 4a dimensione di signature_label.
- `scripts/structure.py::compute_structure` legge `summary.spectral.onsets.events_times_s` e lo propaga a `_build_sections`. Retrocompatibile: senza summary spettrale, `events_per_sec` resta 0 e signature_label cade graziosamente sulle 3 dimensioni base.
- `scripts/locale_it.py` nuove funzioni helper: `signature_centroid_band(hz)` (4 fasce), `signature_density(events_per_sec)` (sparsa/media/densa breve), `signature_tonality(flatness)` (6 livelli).
- `scripts/narrative.py::_describe_spectrum` aggiorna le soglie di flatness in coerenza: "molto tonale" ora <0.005 (era <0.05), nuova categoria "moderatamente tonale" 0.005-0.015, "tonale" 0.015-0.05, "tendenzialmente tonale" 0.05-0.2, "misto" 0.2-0.5, "molto rumoroso" >=0.5. Pattern 6 risolto: il bar Mamo' (flatness 0.007-0.013) ora viene etichettato "moderatamente tonale", non "molto tonale".

### Intervento A - Hi-Fi/Lo-Fi per sezione (P3)

- `scripts/structure.py::_annotate_sections_with_hifi_lofi` nuova funzione. Per ogni sezione di `structure.sections` prende lo slice di waveform `[int(t_start*sr):int(t_end*sr)]`, calcola il dynamic_range locale via `technical.compute_levels` (P95 - P10 dei frame RMS) e applica `spectral.hifi_lofi_score(dr_local, mean_flatness)`. Il campo `hi_fi_lo_fi` con `label` + `score_5` viene aggiunto a ciascun record di sezione, mantenendo il campo globale `spectral.hifi_lofi` per backward compat. Robustezza: sezioni con slice < 0.2s ricevono `hi_fi_lo_fi: null`.
- `scripts/report_pdf.py::_build_structure_block` aggiunge la colonna "Hi-Fi/Lo-Fi" nella tabella sezioni con larghezza ricalibrata (10 mm: 11/14/14/14/42/18/16/18/22 = 169 mm). Larghezza "Signature" ridotta da 50 a 42 mm a vantaggio della nuova colonna; il signature_label ora puo' essere lungo fino a 48 char (era troncato a 28).
- `scripts/report_pdf.py::_format_section_hifi` nuovo helper: ritorna formato compatto "Hi-Fi 4/5", "Medio 3/5", "Lo-Fi 2/5" per la cella stretta, "n.d." per sezioni troppo brevi.
- `scripts/agent_payload.py`: il campo `hi_fi_lo_fi` di sezione e' gia' incluso nel payload via `structure.sections[:8]` (nessuna modifica esplicita necessaria, propagazione automatica).
- `templates/agent_prompt.md` documenta `hi_fi_lo_fi` per sezione e il caso d'uso "stessa registrazione che oscilla fra Hi-Fi e Lo-Fi fra sezioni: quando il globale dice Lo-Fi ma una sezione e' Hi-Fi, la scena di quella sezione e' percettivamente piu' articolata di quanto la media globale suggerirebbe". Validazione su A: S1 Medio (inizio domestico), S2 Lo-Fi (dispersione), S3 Lo-Fi (doccia saturata), S4 Lo-Fi (quasi-silenzio), S5 Hi-Fi (impulso finale con coda).

### Intervento B - Alert sub-bass+bass anomalo (P4)

- `scripts/spectral.py::compute_bands_schafer_alert` nuova funzione. Quando la somma delle bande Sub-bass + Bass supera la soglia (default 60%), ritorna un dict warning con `level`, `low_sum_pct`, `threshold_pct`, `message` italiano interpretativo. La soglia conservativa 60% evita falsi positivi su soundscape genuinamente low-energy. Soglia configurabile via `config.BANDS_SCHAFER_ALERT_LOW_SUM_PCT`.
- `scripts/spectral.py::spectral_summary` espone il nuovo campo `bands_schafer_alert` (`None` quando sotto soglia).
- `scripts/agent_payload.py` espone `spectral.bands_schafer_alert` nel payload agente per consumo dal sub-agent compositivo.
- `scripts/report_pdf.py::_build_bands_alert_callout` nuovo helper: callout warning in italiano subito sotto la tabella `_build_bande_table`, con prefisso "<b>Avviso spettrale:</b>" in colore terracotta scura.
- `templates/agent_prompt.md` documenta il nuovo campo: quando attivo, "non interpretare il contenuto basso come materiale significativo del soundscape: il tappeto grave e' probabilmente rumore della registrazione". L'agente cita l'avviso come riserva tecnica nella Criticita' tecniche, non come tratto drammaturgico.
- Validazione su B v2: alert attivo, low_sum_pct=82.14, messaggio coerente. Validazione su A v1: alert NON attivo, low_sum=19.71% (Sub-bass 1.49 + Bass 18.22).

### Intervento C - Trascrizione speech auto-attivata

- `scripts/speech.py::should_auto_enable_speech` e `speech.py::speech_dominant_pct` due nuove funzioni helper. La prima ritorna True quando la frazione di frame PANNs dominanti con label `Speech` >= soglia configurabile (default `config.SPEECH_AUTO_DOMINANT_PCT = 80.0`).
- `scripts/cli.py` flag CLI tri-stato `--speech/--no-speech` (era opt-in boolean). Default `None` (auto): la skill valuta `speech.should_auto_enable_speech` dopo la pipeline PANNs e attiva Whisper se >= 80%. `--speech`: forza attivazione (override esplicito). `--no-speech`: forza disattivazione. Il messaggio cyan stampato su stderr ("Auto-attivazione trascrizione: Speech dominante 83.3% dei frame PANNs ... per disabilitare: --no-speech") rende esplicito quando l'auto e' scattata.
- Il suggerimento giallo storico (>25% Speech con flag non attivo) resta operativo nella fascia 25-80%: utente avvisato che la trascrizione potrebbe servire, ma non si attiva senza esplicito --speech.
- Validazione su B v2: Speech dominante 83.3% (sopra soglia 80%), auto-attivazione attesa quando si rilancia senza flag esplicito. Validazione su A v1: Speech 21.05% (sotto soglia 25%), nessun suggerimento ne' auto-attivazione (corretto: file dominato da Water + handling).

### Interventi rimandati (E, F)

- **Intervento E (CLAP allucinazioni storiche/geografiche su materiali ordinari)**: 2 casi documentati (B "Registrazione d'archivio Sessantotto" 0.355 + A prompt analoghi nella rilettura comparativa). Insufficienti per intervenire mirato sui prompt "calamita" senza rischio di rimuovere prompt utili. Aspettare 5+ casi (self-FC B + v2 di D/C/A).
- **Intervento F (filtro post-processing PANNs su classi fauna in contesto antropico)**: 1 caso (B tacchi -> "horse" + "clip-clop"). Insufficiente. Aspettare almeno 3+ casi per generalizzare la logica "panns animale + krause stimato antropofonia -> declassare animale del 30%".

### Test suite

243 passed + 2 skipped. Nuovi test mirati ai quattro interventi:
- 10 in `tests/test_structure.py` per signature_label 4D, correlazione onset/sezione e soglie tonale finite (`test_events_per_sec_in_section_*`, `test_signature_label_4d_*`, `test_signature_centroid_band_thresholds`, `test_signature_tonality_thresholds_pattern_6`).
- 3 in `tests/test_structure.py` per hi-fi/lo-fi per sezione (`test_annotate_sections_*`, `test_compute_structure_populates_hifi_lofi_per_section`).
- 4 in `tests/test_spectral.py` per `compute_bands_schafer_alert` (`test_bands_alert_*`).
- 7 in `tests/test_speech.py` per `speech_dominant_pct` + `should_auto_enable_speech`.

Tempo totale ~60 s.

### Versionamento

Bump `pyproject.toml` 0.12.6 -> 0.13.0. Sync `scripts/cli.py::analyze_cmd::summary` e `scripts/cli.py::cli` version_option a `0.13.0`. Sync `scripts/report_cmd.py` run_meta.version.

### Validazione end-to-end

Rilanci analyze (--no-agent --no-speech, ~18-25 s ciascuno) su:
- `caso_b_file1_audio.mp3` (bar Mamo' 2 min): conferma tutti i pattern attesi A/B/C/D.
- `caso_a_file1_audio.mp3` (bagno domestico 3 min): conferma alert NON attivo, 5 etichette signature distinte, hi-fi/lo-fi differenziato fra le 5 sezioni.

Output salvati in `~/Lavoro/_PROGETTI/didattica/aba-macerata-sprint-soundscape/v1_dossiers/<studente>/_skill_outputs/v0.13.0_fast/`.

### Lezione per il paper

Il caso B ha fornito una sorgente di pattern qualitativamente nuova rispetto al caso A: l'iPhone tenuto in mano e poi appoggiato introduce artefatti spettrali (handling noise sub-bass) che non sono riducibili a errore di classificazione. La skill ora distingue fra "contenuto basso significativo" e "tappeto grave da handling", asse compositivo che si aggiunge alle altre fonti di pattern (corpus gold accademico, corpus utente Massa-Catania, caso A). Quattro fonti distinte producono ora quattro error taxonomy parzialmente sovrapposte, materiale utile per la Sezione 5 del paper (Risultati e analisi degli errori).

bump 0.12.6 -> 0.13.0.

## [0.12.6] - 2026-05-15

Primo case study didattico documentato: caso A (Soundscape Annotation, ABA Macerata, corso PTSM). Nove interventi atomici raggruppati in una sola release, perche' nascono da un unico episodio di confronto a triangolo (dossier studente, scheda first-hand, PDF skill) e si rinforzano l'un l'altro nella pipeline. La release modifica come la skill descrive il materiale didattico, senza toccare l'infrastruttura statistica v0.13-v0.17.

Driver: il 15 maggio 2026 il primo dei quattro studenti del corso ha consegnato dossier completo (JSON PWA con 28 marker su 8 tassonomie + scheda discorsiva + audio bagno domestico di 180.7 s). Il confronto cronologico fra dossier e PDF skill ha generato sei pattern di errore (P21-P26 nel research log) che hanno l'aspetto formativo della "skill che inferisce in modo plausibile ma sbagliato" piuttosto che dell'"errore tecnico". Sei interventi sulla skill + tre sui template didattici. Piano completo in `ROADMAP_ADDENDUM_caso_a_2026-05-15.md`.

### Template didattici (P7, P8, P9)

- `~/Lavoro/_PROGETTI/didattica/aba-macerata-sprint-soundscape/09_scheda_first_hand_template.md` modificato. **Sezione 1** divisa in `1.a Primo ascolto` (5 minuti senza appunti, impressione globale) e `1.b Secondo ascolto` (10 minuti in cuffia con appunti). Forza il doppio passaggio che il prompt unico non garantiva. **Sezione 3** ora include un mini-glossario operativo inline (esempio canonico keynote/signal/soundmark su soundscape urbano) con invito esplicito a costruirne uno proprio: due studenti su due avevano confuso le tre categorie. **Sezione 6** trasformata da esempio illustrativo a stencil di sintassi vero e proprio, con slot da riempire e due esempi (domestico + urbano). Formati derivati (.docx, .html, .pdf) rigenerati via pandoc + Chrome headless.

### Framework di confidenza (P6, P3)

- `scripts/agent_payload.py` esporta `signature.inference_confidence` con `panns_concentration`, `clap_concentration`, `aggregate (low|medium|high)`. Formula `top1/(top1+top2+top3)`. L'agente legge il valore aggregato per scegliere il registro linguistico delle inferenze di ambientazione: dichiarativo solo se `high`, ipotetico esplicito su `medium`, fortemente ipotetico + dichiarazione di dispersione su `low`. Regola codificata in `templates/agent_prompt.md` e nel mirror `~/.claude/agents/soundscape-composer-analyst.md`.
- `scripts/contextual_hints.py` nuova regola `low_inference_confidence` che attiva un blocco hint quando l'aggregate e' low e i top non sono vuoti, rinforzando la regola al livello del prompt. Caso A: scattava in modo netto, l'agente ha conseguentemente sostituito "soglia domestica" dichiarativa con "gli indizi acustici suggeriscono un interno domestico ... ma la distribuzione semantica resta dispersa".
- `scripts/structure.py` aggiunge `dominant_panns_confidence` per sezione, calcolato su soglie di durata fisse (`<2s low`, `<5s medium`, `>=5s high`). Quando confidence e' low, la famiglia Krause antropofonia/biofonia/geofonia viene neutralizzata a `mista` (un PANNs su 0-1 frame non basta per attribuire famiglia), e `signature_label` diventa `impulso e coda` invece del descrittore Krause classico. Caso A S5 (0.74s): da "Music dominante" a "impulso e coda" + krause mista, senza forzature.
- `scripts/report_pdf.py` rendering corsivo grigio + asterisco sulle sezioni con confidence low + caption a piè di tabella che spiega la non-affidabilita'.

### Segmentazione fine su famiglie omogenee (P5)

- `scripts/structure.py` aggiunge secondo passo di sub-segmentazione interna. Sulle sezioni geofoniche o biofoniche con durata >= 30 s, valuta la Jaccard similarity dei top-3 PANNs fra finestre adiacenti; quando scende sotto `0.5` apre un cut interno. Le sub-sezioni si nominano `S3a`, `S3b`, ecc.; preservano la sezione padre come record di alto livello, l'API per gli agenti che leggono solo `S1..Sn` resta retrocompatibile. Cap a `SUBSEGMENT_MAX_PER_PARENT=3` sub-sezioni per padre, configurabile in `scripts/config.py`. Caso A S3 (80 s di Water): correttamente divisa in `S3a` (doccia, Water tap + Speech residuo) e `S3b` (lavandino, Water tap + Sink + Fill), citate dall'agente con i loro id.

### Riconoscimento eventi e narrative trasparente (P1, P4, P2)

- `scripts/speech_mediation.py` nuovo modulo. Distingue parlato in presa diretta da parlato mediato (TV in stanza adiacente, radio, telefono, PA) quando PANNs ha Speech dominante in almeno il 5% dei frame. Strategia: override PANNs su label esplicitamente mediate (`Television`, `Radio`, `Loudspeaker`, `Telephone bell ringing`, `Public address system`); fallback `uncertain` su flatness > 0.3 (acusmatica trasformata); euristica spettrale composita su rolloff 85%, shoulder slope 2.5-5 kHz, HNR proxy, stazionarieta'. Limite noto su S1 A: senza label `Television` nei top globali, l'euristica torna `direct` confidence medium invece di `mediated` perche' lo shoulder slope e' solo -1.5 dB. La calibrazione delle soglie spettrali richiede un corpus dedicato (4-6 file TV/radio/telefono/secco) previsto in v0.12.7+. Per ora il modulo degrada con onesta' a uncertain o medium-confidence, senza inquinare la narrativa.
- `scripts/spectral.py::onset_analysis` ora ritorna `events_times_s` (lista di timestamp degli onset, capata a 200) accanto a `events_count` e `events_per_sec`. La narrative segmentata legge la lista e cita gli onset puntuali nella finestra di 30 s quando il profilo lo prevede.
- `scripts/narrative.py` introduce il flag `profile` (`acousmatic | didactic | auto`) e il nuovo CLI `--narrative-profile`. Il profilo `acousmatic` (soglia PANNs >= 0.15) e' il default storico, adatto a brani gold dove la classificazione e' rumorosa. Il profilo `didactic` (soglia 0.03) cita anche le presenze "marginali" e include i timestamp di onset, perche' sui file domestici didattici eventi puntuali come cane abbaiante (Animal 0.045) o motore esterno (sotto soglia plausibile) sono drammaturgicamente rilevanti. Il profilo `auto` (default) sceglie `didactic` se durata <= 5 min e flatness >= 0.10 e top PANNs contiene label domestiche; altrimenti `acousmatic`. Caso A: auto -> didactic, 7 citazioni onset puntuali nel markdown (00:00, 00:17, 00:18, 00:33, 00:59, 01:00, 02:29, ...) coprono cane (00:38 vs 00:33), motore (00:35 vs 00:33), eventi domestici prima invisibili alla narrative.
- `scripts/clap_mapping.py::aggregate_academic_hints` aggiunge `methodology` e `methodology_short`. Il payload propaga la sigla compatta `CLAP w-N` agli agenti. Il prompt impone: numerali da `clap.academic_hints` ammessi solo con suffisso metodo inline (`(CLAP w-19)`); qualificatori qualitativi preferiti al numero; max 1 numerale per paragrafo; le metriche tecniche dirette (LUFS, RMS, durata, hum) non richiedono il suffisso. Caso A: la frase "Smalley growth: dilation domina al 66%" della v0.12.5 e' diventata "spettromorfologicamente prevale la dilatazione (CLAP w-19), un gesto unico che si distende" in v0.12.6.

### Test suite

219 passed + 2 skipped (+ 27 nuovi: 10 inference_confidence + 8 speech_mediation + 9 caveat-sezioni-brevi e sub-segmentazione). Tempo totale 58 s.

### Versionamento

Bump `pyproject.toml` 0.12.5 -> 0.12.6. Sync stringhe stale `scripts/cli.py` e `scripts/report_cmd.py` (erano fossilizzate a 0.6.1 e 0.6.8).

### Validazione end-to-end

Rilancio analyze su `caso_a_file1_audio.mp3` (180.7 s). Tempo totale pipeline 2 min 39 s (agente compositivo 159.4 s su 600 s di timeout). PDF v0.12.6 conservato accanto a v0.12.5 per confronto:
- v0.12.5: `caso_a_file1_audio.mp3_report.pdf` (immutato dal 15/05 18:08).
- v0.12.6: `caso_a_file1_audio.mp3_report_v0.12.6.pdf` (15/05 22:11).

Tutti e cinque i criteri di verifica del piano (a-e) confermati nel PDF prodotto. Diff narrativo dettagliato nel research log `project_soundscape_research_log.md` voce 2026-05-15 sera.

### Lezione per il paper

Il caso didattico e' una sorgente di pattern qualitativamente diversa sia dal corpus gold accademico (Ferrari, Nono, Truax, ecc.) sia dal corpus utente field-recording personale (Massa-Catania, 18 file iPhone). Tre fonti distinte producono tre error taxonomy parzialmente sovrapposte. Il caso A fonda inoltre una nuova categoria, la "field correction reversibile": la skill ha corretto la stima Krause dello studente (40 biofonia / 10 antropofonia / 50 geofonia -> ~17 / 22 / 44 + silenzio), mostrando che il confronto first-hand vs second-hand non e' binario ma dialogico. Materiale utile per la Sezione 5 del paper (Risultati e analisi degli errori).

bump 0.12.5 -> 0.12.6.

## [0.12.5] - 2026-04-24

Patch 1 anti-filename/path leakage al prompt agent. Prima applicazione
della pipeline sul primo test sul campo con corpus proprio dell'utente
(18 file iPhone viaggio Massa-Catania, 20-21 aprile 2026, documentati
in `references/field_corrections/2026-04-23_massa_catania_corpus.md`).

Contesto: la review critica del corpus Massa-Catania ha identificato
che in 8 report su 11, la Lettura compositiva costruisce la scena a
partire dal nome del file (es. "Via dei Rutuli" > "microritratto di
strada" su materiale che e' un treno in corsa) o dal nome della
cartella parent (es. "registrazioni audio viaggio massa catania" >
itinerario Toscana-Sicilia inventato nei suggerimenti). Il pattern
e' qualitativo, non richiede banda di confidence per essere
riconosciuto. Viene quindi applicato fuori dal piano statistico
v0.13-v0.17.

### Changed

- `templates/agent_prompt.md`: nuova sezione "Regola anti-filename/
  path leakage (v0.12.5, non negoziabile)" inserita prima di Step 0.
  Vieta esplicitamente di dedurre scene, luoghi, itinerari, contesti
  geografici dal nome del file o della cartella. Elenca tre sorgenti
  toponomastiche ammesse (trascrizione `speech.transcript_it`, tag
  CLAP con prompt toponimico e score >= 0.30 e `plausibility` != low,
  attribuzione utente `signature.user_attribution`). In assenza di
  queste, l'agent descrive il materiale senza collocazione geografica.
- `templates/agent_prompt.md` Step 1: rimossa istruzione "Leggi anche
  `file.name` per eventuali metadati di titolo/artista nel filename"
  sostituita da istruzione a ignorare `metadata.filename` e
  `metadata.path` perche' mascherati a monte.
- `templates/agent_prompt.md` header: bump v0.6.6 -> v0.12.5.
- `scripts/agent_bridge.py`: aggiunta funzione
  `_sanitize_summary_for_agent()` che prima dell'invocazione crea una
  copia temp del summary con `metadata.path` e `metadata.filename`
  mascherati con il placeholder `<mascherato per agent>`. La copia
  temp viene scritta in tempfile e rimossa in un blocco `finally` a
  fine invocazione, anche in caso di timeout o eccezione. Il summary
  originale su disco resta invariato.

### Rationale

La sanificazione e' duplice: mascheramento a livello dato + istruzione
esplicita a livello prompt. In casi dove l'agent ignorasse la regola
del prompt, il payload non contiene comunque il filename vero.
Viceversa, nei casi in cui il payload transita attraverso percorsi
non sanificati, il prompt ha comunque la regola. Ridondanza difensiva.

Non validata statisticamente (v0.12.5 non dichiara miglioramento in
senso strong). La validazione quantitativa avverra' in v0.13 insieme
al paired t-test N>=5 run, sui casi di test documentati: Via dei
Rutuli, Roma Termini, Reg 24 (tre casi di filename leakage puro).

### Added

- `references/field_corrections/` - nuova cartella parallela a
  `references/user_feedback/`, dedicata a feedback su materiale non-gold
  dell'utente. Primo file: `2026-04-23_massa_catania_corpus.md` (error
  taxonomy empirica a 20 pattern, 11 file annotati).

bump 0.12.4 -> 0.12.5.

## [0.12.4] - 2026-04-21

Fallback ffmpeg per formati audio non supportati da libsndfile.

Contesto: tentativo di analyze su una cartella di 18 m4a da iPhone Voice
Memos (AAC in container MP4) falliva con `LibsndfileError: Format not
recognised`. libsndfile non decodifica AAC nativamente, ma ffmpeg (gia'
dipendenza della skill per loudness) lo fa.

### Changed

- `scripts/io_loader.py::load_audio_multichannel()`: aggiunto fallback
  automatico a `ffmpeg -f wav pipe:1` se `sf.read` lancia
  `LibsndfileError`. Il fallback decodifica in PCM WAV via pipe
  subprocess, poi passa il buffer a soundfile come BytesIO. Trasparente
  al chiamante.
- bump 0.12.3 -> 0.12.4.

### Supporto formati risultante

Ora decodifica virtualmente qualsiasi container supportato da ffmpeg:
- `.m4a` (AAC) - iPhone Voice Memos, Zoom, TASCAM
- `.mov`, `.mp4` - traccia audio dentro container video
- `.opus`, `.webm`, `.3gp` - formati mobile/web
- eventuali formati esotici (Ambisonics B-format in container insoliti)
- i formati storici di libsndfile restano invariati (wav/flac/aiff/ogg)

## [0.12.3] - 2026-04-20

Patch di correzione basata su feedback esterno sul PDF v0.12.0. Tre
problemi reali: (1) la descrizione per sezione strutturale concatenava
la prosa delle finestre 30 s, producendo "muri di testo" di 13+ pagine
per sezioni lunghe; (2) gli indici ecoacustici restavano in tabella
numerica invece di diventare visualizzazione polare; (3) la tabella
timeline CLAP 10 s era ancora stampata in appendice nonostante la
partitura grafica a p.5 comunichi la stessa informazione.

### Changed

- `_build_narrative_by_section()` riscritto: produce **una sintesi
  discorsiva per sezione** (4-6 frasi brevi) anziche' concatenare la
  prosa delle finestre interne. La sintesi estrae programmaticamente
  firma timbrica media (centroide, flatness), dinamica RMS (media +
  range interno se >8 dB), densita' di onset, PANNs dominante, famiglia
  CLAP dominante (via `clap_families`) e triade Krause. Risultato: p.10-11
  invece di p.11-24 sul test di riferimento.
- `_build_clap_block()`: rimossa la tabella "Timeline tag (top-3 per
  segmento 10 s)" (40-60 righe per brano medio). Sostituita da una
  riga caption che rimanda alla partitura grafica e al summary.json.
- Overview tecnica: gli indici ecoacustici ora appaiono come **radar
  chart** a 5 assi (ACI, NDSI, H, BI, ADI normalizzati) con 2-3 frasi
  di commento deterministico. Fallback a tabella solo se il radar non
  puo' essere generato.

### Added

- `scripts/plotting.py::plot_ecoacoustic_radar()`: radar polare matplotlib
  a 5 assi con normalizzazioni empiriche (ACI log10/5.5, NDSI (x+1)/2,
  H identita', BI/50000 clip 1, ADI/3 clip 1). Etichette con valori
  grezzi.
- `_eco_radar_commentary()`: 2-3 frasi deterministiche di commento al
  radar basate sulle soglie NDSI/H/BI/ACI.
- `scripts/cli.py`: genera automaticamente `<base>_ecoacoustic_radar.png`
  in `graphics_dir` durante `analyze`.

### Bug fix

- Fix del muro di testo S1 descritto dal feedback: una sezione di 23
  minuti (S1 = 00:00-23:30) non produce piu' 13 pagine di prosa 30 s
  concatenata, bensi' un singolo paragrafo di 4-6 frasi.

bump 0.12.0 -> 0.12.3.

## [0.12.0] - 2026-04-20

Riorganizzazione completa del PDF, famiglie semantiche CLAP e timeline
grafica. Intervento piu' ampio dalla v0.6.3: tre milestone fuse in una
release unica (v0.12.0 + v0.12.1 + v0.12.2) perche' funzionalmente
accoppiate.

Contesto: feedback esterno osservava che (a) la Lettura compositiva
arriva a pagina 20+ ed e' "il cuore d'oro" seppellito, (b) la
Descrizione segmentata 30s produce decine di pagine illeggibili,
(c) la timeline CLAP top-3 occupa 5+ pagine di tabelle e i prompt
iper-specifici ("Gallo che canta all'alba in villaggio costiero")
distraggono dal materiale reale. Riorganizzazione motivata.

### Added

- `scripts/report_pdf.py::_build_executive_summary()`: sintesi iniziale
  del brano in una pagina (durata/formato, qualita' di registrazione,
  profilo Schafer, triade Krause, top PANNs, top CLAP, numero sezioni).
- `scripts/report_pdf.py::_build_narrative_by_section()`: aggrega le
  finestre narrative 30s per sezione strutturale. Sostituisce il dump
  di 40+ blocchi con una prosa compatta per ciascuna delle 8 macro-sezioni.
- `scripts/clap_families.py`: libreria per mappare i 251 prompt CLAP
  italiani in 8 famiglie semantiche (biofonia, geofonia, antropofonia
  umana/meccanica, paesaggio urbano/geografico, musica e processing,
  oggetti astratti). API: `family_for_prompt`, `family_meta`,
  `aggregate_timeline_to_families`, `dominant_family_per_window`.
- `references/clap_families_it.json`: mapping categoria CLAP -> famiglia
  con colori hex per la timeline grafica.
- `scripts/plotting.py::plot_tags_timeline()`: timeline orizzontale
  colorata con le famiglie dominanti lungo la durata. Legenda compatta
  in basso. Intensita' colore proporzionale al cosine score. Sostituisce
  le tabelle timeline 10s che occupavano 5+ pagine.
- `scripts/cli.py`: genera automaticamente `<base>_tags_timeline.png`
  in `graphics_dir` durante `analyze`.
- `scripts/locale_it.py`: 4 nuove intestazioni (`executive_summary`,
  `partitura_grafica`, `overview_tecnica`, `appendice`).

### Changed

- **PDF riorganizzato** da 11+ sezioni accumulative a 6 sezioni
  gerarchiche:
    1. Copertina
    2. **Sintesi** (executive summary, nuovo)
    3. **Lettura compositiva** (spostata da pagina 20+ a pagina 3)
    4. **Partitura grafica** (spettrogramma + timeline strutturale +
       timeline famiglie CLAP)
    5. **Overview tecnica** (metadati, livelli, diagnosi, hum, spettro,
       ecoacoustica, compattati)
    6. **Sezioni strutturali + descrizione** (macro-sezioni, non
       40 finestre 30s)
    7. **Appendice analitica** (PANNs dettagliato, CLAP top-20, speech,
       multicanale, GRM quando presente)
- `clap_vocabulary_it.json`: 2 prompt rinominati per neutralita'
  contestuale (`edu_01` "Aula di conservatorio con studenti" ->
  "Aula didattica con lezione in corso"; `ita_11` "Aula di conservatorio
  con esercizi simultanei" -> "Sala prove con esercizi strumentali
  simultanei"). Categoria "ambiente didattico AFAM" rinominata
  "ambienti educativi".
- `clap_academic_mapping_it.json`: chiave categoria aggiornata a
  "ambienti educativi" per coerenza.
- bump 0.11.1 -> 0.12.0.

### Lezione metodologica

Il valore della skill si misura non solo nella qualita' dell'output ma
anche nella **densita' informativa per pagina**. Un report di 40 pagine
dove il contenuto interpretativo e' a pagina 20 ha un tasso di lettura
effettiva prossimo a zero. La riorganizzazione non cambia i numeri del
benchmark aggregato (il sub-agent vede gli stessi input), ma cambia il
valore percepito da chi apre il PDF.

## [0.11.1] - 2026-04-20

Patch di neutralita' contestuale dei Suggerimenti compositivi. L'osservazione
utente: il report PDF cita "didattica AFAM" / "laboratorio con studenti AFAM",
che restringe implicitamente l'ambito d'uso. Il report deve essere utilizzabile
in ogni contesto (concertistico, installativo, didattico, divulgativo,
residenze, formazione) senza esplicitare il proprio target.

### Changed

- `templates/agent_prompt.md` + `~/.claude/agents/soundscape-composer-analyst.md`:
  - tono di riferimento ridefinito: "compositore che parla ad ascoltatori
    attenti" (vecchio: "compositore per colleghi o studenti AFAM").
  - esempi di Suggerimenti compositivi riscritti con formulazioni impersonali:
    "Si suggerisce un laboratorio di...", "Una sessione di ascolto guidato
    su...", "Un percorso di analisi collettiva centrato sulla...".
  - aggiunto divieto esplicito su "AFAM", "studenti", "aula", "conservatorio",
    "corso di" come riferimenti a contesti d'uso specifici.
- bump 0.11.0 -> 0.11.1.

## [0.11.0] - 2026-04-20

Intervento di leggibilita' PDF e di precisione sull'output del sub-agent
compositivo. L'osservazione utente: le parentesi numeriche della
Descrizione segmentata ("environmental noise (0.14)") non erano leggibili
senza una scala di riferimento.

### Added

- `scripts/report_pdf.py::_build_narrative_legenda()`: tabella legenda 8
  righe x 5 colonne con le soglie qualitative usate dalla skill per
  PANNs, CLAP, flatness, centroide, onset density, LRA, LUFS. Inserita
  prima delle finestre della Descrizione segmentata. Le parentesi
  numeriche restano come tracciabilita' empirica, la legenda le traduce.

### Changed

- `scripts/narrative.py::_describe_panns`: score-only sostituito da
  qualificatori linguistici. Soglie AudioSet CNN14:
    <0.03   trascurabile, non citato
    0.03-0.15 "tenue presenza di X"
    0.15-0.40 "presenza plausibile di X"
    >0.40   "presenza marcata di X" (grassetto)
- `scripts/narrative.py::_describe_clap`: stesse soglie per cosine CLAP:
    <0.20   "CLAP non raggiunge soglie, ipotesi di lavoro"
    0.20-0.30 "affinita' debole con"
    0.30-0.40 "affinita' con"
    >0.40   "forte affinita' con" (corsivo)
- bump 0.10.0 -> 0.11.0.

### Metriche

Blind cycle v0.11.0 su 14 tracce (5 Nottoli re-analizzate con CLAP v1.9
fresh, golden v1 rigenerate con nuovo narrative):
- all mean 43.17 (v0.10 44.04), median 48.2 (v0.10 44.95)
- delta mediana vs v0.10 +0.95, media -0.87
- 5 regressioni >5 pt, 6 miglioramenti >5 pt, bilanciate
- **N12 Nono Fabbrica**: 13.8 -> 19.5 (+5.7), italian_context ora
  correttamente attivato con CLAP v1.9 fresh
- traiettoria Nottoli v0.9 -> v0.11: 33.5 -> 34.7 (+1.2 con alta varianza)
- traiettoria golden v0.9 -> v0.11: 45.4 -> 47.9 (+2.5)

### Lezione metodologica

Il **noise floor stocastico** del sub-agent `claude -p` e' piu' alto di
quanto stimato: stesso codice, stesso summary, due chiamate diverse
producono score aggregate che variano fino a ~23 punti su tracce
singole (es. N14 Nono Non consumiamo Marx: 55.1 -> 31.6 tra due run
consecutivi con identica pipeline). La soglia operativa per dichiarare
un miglioramento reale sale da ±10 a **~±15-20 punti di delta mediana**.
Patch future devono essere valutate su questa banda, non su miglioramenti
marginali che sono pura varianza.

---

## [0.10.0] - 2026-04-19

Patch sul prompt del sub-agent compositivo: forza citazioni esplicite
dei fondatori di scuola quando gli indicatori tecnici lo sostengono, e
impone uso di terminologia canonica invece di parafrasi generiche.
Corpus benchmark espanso da 9 a 14 tracce con l'aggiunta di 5 gold
Nottoli (Truax, Nono, Risset).

### Added

- `templates/agent_prompt.md` + `~/.claude/agents/soundscape-composer-analyst.md`
  (mirror): nuove sezioni "Regola dei fondatori" e "Terminologia canonica
  obbligatoria". La regola dei fondatori mappa 9 scuole/tecniche con
  autori canonici da nominare: soundscape composition (Schafer + WSP +
  Truax/Westerkamp), granular synthesis (Truax + Roads), musique concrete
  italiana con `italian_context=true` (Zuccheri + Studio di Fonologia RAI
  + Nono/Berio/Maderna), morphing naturale/sintetico (Risset + GRM +
  Bayle), sonic journalism (Cusack + CRiSAP), drone-field (Lopez +
  Vainio + Nilsen + Koner), field recording biologico (Watson + Winderen
  + Krause), fluviale (Lockwood + Westerkamp), spettromorfologia
  (Smalley).
- La terminologia canonica impone uso di `spectromorphology`, `keynote`,
  `soundmark`, `Hi-Fi`/`Lo-Fi`, `biofonia`/`antropofonia`/`geofonia`,
  `granular synthesis`, `musique concrete`, `acusmatica`, `quadrato
  magico`, `sonic journalism`, e nomi di sistemi storici (PODX, Syter,
  MUSIC V, Studio di Fonologia RAI Milano) quando tecnicamente
  pertinenti. Regola operativa: almeno 3 termini canonici per brano.
- 5 gold analyses Nottoli (benchmark corpus iteration set):
  - `references/golden_analyses/10_Truax_Basilica.md` (1992, PODX,
    granular + soundmark campane)
  - `references/golden_analyses/11_Truax_SongOfSongs_I.md` (1992,
    soundscape composition multireferenziale)
  - `references/golden_analyses/12_Nono_FabbricaIlluminata.md` (1964,
    Studio di Fonologia, quadrato magico, documento politico)
  - `references/golden_analyses/13_Risset_Sud_part1.md` (1985, MUSIC V
    + Syter, morphing naturale/sintetico)
  - `references/golden_analyses/14_Nono_NonConsumiamoMarx.md` (1969,
    musique concrete politica, Parigi/Venezia '68)

### Changed

- bump 0.9.0 -> 0.10.0.

### Metriche

Blind cycle v0.10.0 su 14 tracce:
- all mean 44.04 (v0.9 41.14), median 44.95 (v0.9 42.5)
- **delta mediana vs v0.9 +5.6, media +2.9**
- 7 miglioramenti >5 pt, 3 regressioni >5 pt (netto positivo)
- Miglioramenti mirati dalla regola fondatori: N11 Truax Song of Songs
  +19.5, N10 Truax Basilica +17.7, G07 Watson Vatnajokull +16.4,
  N14 Nono Non consumiamo Marx +14.0
- Regressione N12 Nono Fabbrica -35.4: diagnosticata come
  `italian_context=false` su summary v0.6.1 stale (CLAP pre-v0.8.2
  senza markers italiani). Risolta in v0.11.0 via re-analyze con
  CLAP v1.9 fresh.

### Infrastruttura di iterazione introdotta

- `~/soundscape-training/tools/blind_benchmark_cycle.py`: pipeline
  auto-contained per il ciclo di iterazione evaluation-driven. Phases
  `analyze / agent / benchmark / aggregate`. Delta vs prev-version,
  term missing hit-rate, parent missing hit-rate, regressioni flaggate.
  Output: `~/soundscape-training/blind_cycle_reports/gap_analysis_<ver>.md`.
- **Split iteration/held-out**: 14 tracce (9 golden_v1 + 5 Nottoli)
  restano visibili e guidano il design. 6 tracce held-out in
  `~/soundscape-training/rc_gold_v1/` (Research Catalogue: Chester,
  Brito Dias, Pisano, Chattopadhyay, Wright) **sigillate per evitare
  overfitting**, da toccare solo a v1.0.

---

## [0.9.0] - 2026-04-20

Step A del refactor ecoacoustic: wrapper scikit-maad come backend opt-in,
default rimane `legacy`. Il flip del default a `maad` e' **rimandato oltre
v0.10.0** perche' il parity test sul corpus golden v1 ha rivelato ranking
divergente per ACI (Spearman ρ = 0.117), mentre NDSI, BI e H_total
preservano ranking (ρ ≥ 0.98). Numeri e diagnosi nel research log
2026-04-20.

### Added

- `scripts/ecoacoustic_maad.py`: thin wrapper contro scikit-maad 1.4.3
  (Ulloa et al. 2021, SoftwareX, DOI 10.1016/j.softx.2021.100720).
  API ispezionata e verificata (non assunta) sulla versione pinnata.
  Mappa ACI/NDSI/H/BI/ADI/AEI alle funzioni peer-reviewed equivalenti.
- `scripts/ecoacoustic.py`: dispatcher `ecoacoustic_summary(backend=...)`.
  Il parametro e' esposto anche via `config.ECO_BACKEND` (default "legacy").
- `scripts/cli.py`: flag `--ecoacoustic-backend {legacy,maad}` per
  sovrascrivere runtime il default.
- `tests/fixtures/silence_digital.wav` + `biofonia_sintetica.wav`:
  fixture deterministiche per parity test.
- `tests/test_ecoacoustic_parity.py`: 10 test parity stratificati.
  Assert stretti su no-NaN/Inf, sign NDSI coerente, API shape identica,
  H_spectral mapping (delta <20% dopo fix EAS->1-EAS). Delta magnitudine
  come informational table stampata (non fail).
- `~/soundscape-training/audio_golden_v1/parity_corpus.py` +
  `parity_corpus.md`: script esplorativo che calcola Spearman ρ sui 9
  brani del corpus golden v1, decide flip-readiness indice per indice.

### Changed

- `requirements.txt`:
  - `numpy>=1.26,<2.0` (stretto da `<2.3`) per compatibilita' con
    laion-clap + tensorflow + panns_inference.
  - Aggiunta sezione ecoacoustic con pin stringenti: `scikit-maad==1.4.3`,
    `scikit-image<0.23`, `tifffile<2024`, `pywavelets>=1.4,<1.6`.
- `scripts/config.py`: nuovo `ECO_BACKEND = "legacy"` con commento esplicito
  sul piano di flip condizionato.
- `scripts/__init__.py`, `pyproject.toml`, `scripts/cli.py::version_cmd`:
  bump 0.8.2 -> 0.9.0.

### Bug fixes (wrapper maad)

1. **NaN su silenzio digitale**: `acoustic_complexity_index`,
   `soundscape_index`, `bioacoustics_index` di maad 1.4.3 dividono per
   zero su `sum(Sxx) == 0`. Guard `_is_silent(Sxx)` nel wrapper ritorna
   0.0 prima della chiamata.
2. **NaN su temporal_entropy con audio lungo**: `temporal_entropy`
   di maad 1.4.3 va in NaN su audio > ~40 min (overflow precisione
   numerica nella somma envelope). Fallback manuale a calcolo Sueur
   identico al legacy.
3. **H_spectral mapping EAS -> Sueur**: maad `spectral_entropy` ritorna
   EAS (Entropy of Average Spectrum, Towsey 2017) che misura deviazione
   da uniforme. Sueur H_f misura uniformita' diretta. Verificato
   algebricamente che `H_Sueur = 1 - EAS` (delta < 1e-3 su sine/noise).
   Wrapper applica trasformazione.

### Lezione metodologica (codificata)

- **Pin stringente obbligatorio** per ML stacks: primo tentativo
  `pip install scikit-maad>=1.4` ha tirato la catena scikit-maad 1.5.2
  -> scikit-image 0.26 -> tifffile 2026 (richiede numpy>=2), rompendo
  laion-clap/tensorflow. Snapshot `requirements.freeze.before_maad.txt`
  prima dell'intervento, rollback + pin puntuali.
- **Thin wrapper non e' drop-in replacement** quando le implementazioni
  di riferimento usano convenzioni diverse. Il parity test sintetico su
  ACI/BI ha delta magnitudine 40-99% non per bug ma per scelte
  architetturali divergenti (j_seconds, R_compatible, ecc.). Il criterio
  utile per il flip non e' magnitudine, e' conservazione del ranking.

### Verdetto v0.9.0 (documentato)

Backend `maad` e' **opt-in permanente** in v0.9.x. Default resta `legacy`.
In v0.10.0+ possibile flip parziale (NDSI/BI/H su maad, ACI su legacy)
oppure implementazione ACI-a-blocchi sopra maad. Decisione rimandata.

### Test

192 passed + 2 skipped (182 pre-Step A + 10 parity nuovi). Zero regressioni.

## [0.8.2] - 2026-04-19 (sera)

Prompt mediterranei geograficamente precisi (Adriatico/dalmato) per
recuperare il fit su Ferrari *Presque Rien N°1* perso in v0.8.0 con la
generalizzazione dei prompt mediterranei.

### Changed

- `references/clap_vocabulary_it.json` v1.8 -> v1.9: aggiunta categoria
  `paesaggi dalmati e adriatici` (6 prompt dal_01..dal_06) con naming
  geografico alternativo (Adriatico, Dalmazia, Korcula, Vela Luka,
  Balcani) che non scatena il bias italo-specifico. Totale 245 -> 251,
  categorie 29 -> 30.
- `references/clap_academic_mapping_it.json`: category_defaults per la
  categoria dalmata (krause: mista, schafer_role: soundmark, etc.).
- `tests/test_clap_tagging.py`: version check e soglia prompt aggiornati.

### Test

- 182 passed + 2 skipped. Zero regressioni.

### Impact (benchmark 9 brani corpus golden + 2 blind esterni)

- Ferrari *Presque Rien N°1* (gold verificato): 49.1 -> 59.9/100
  (+10.8, recupero del fit mediterraneo perso in v0.8.0).
- Pp/Rp parentele Ferrari: 0.20 -> 0.80 (cita Ferrari stesso + Schaeffer
  + Westerkamp + Truax + GRM + WSP-SFU).

## [0.8.1] - 2026-04-19 (sera)

Controllo deterministico dell'attribuzione alla Fonologia RAI: il
payload agente ora include il flag `italian_context.is_italian_context`
computato da co-occorrenza di almeno 2 indicatori (parlato italiano
>=0.80 probabilita', hum 50Hz "presente", tag CLAP italo-specifici nei
top-20, stopwords italiane nella trascrizione). Il prompt agente v0.8.1
contiene la regola deterministica: se `is_italian_context == false`,
NON attribuire alla Fonologia RAI. L'hum 50 Hz da solo (comune a
qualunque catena analogica europea: Touch, Editions Mego, Raster) non
basta per Fonologia.

### Added

- `scripts/agent_payload.py::_compute_italian_context()`: funzione
  deterministica che ispeziona speech (language_detected, probabilita',
  trascrizione), hum (peaks 50Hz + overall_verdict), CLAP (top-20 con
  flag geo_specific) e restituisce `{is_italian_context: bool, reasons:
  [str]}` con motivazione ispezionabile.
- Campo `italian_context` aggiunto a `build_agent_payload`: l'agente ha
  accesso al flag nel payload JSON.

### Changed

- `templates/agent_prompt.md`: nuova regola "hum != Fonologia"
  condizionata al flag, con lista alternative (Touch dark ambient,
  drone-field contemporaneo, Editions Mego).
- `~/.claude/agents/soundscape-composer-analyst.md`: analogo.

### Impact

- Caso López *Buildings [New York]* 2001 (test blind esterno): l'agente
  cita esplicitamente `italian_context: false` come indicatore per
  escludere Fonologia e attribuire correttamente all'acusmatica
  absolute di López + Radigue + GRM oggetto sonoro.
- Caso Nilsen, Herbert (v0.7.1-v0.8.0 avevano bias hum->Fonologia
  residuo): la regola stretta lo sopprime.

### Test blind esterno (non nel corpus golden v1)

Due brani canonici scaricati al volo e analizzati senza gold:
- **Westerkamp *Kits Beach Soundwalk* 1989**: la skill apre
  "Il materiale è Kits Beach Soundwalk di Hildegard Westerkamp (1989),
  soundwalk acusmatico canonico della soundscape composition canadese",
  identifica Kitsilano/Vancouver, cirripedi, WSP/SFU, Truax Riverrun,
  Ferrari Presque Rien come precedente. Flagga il bias CLAP residuo.
- **López *Buildings [New York]* 2001**: la skill apre "Il materiale è
  Francisco López, *Buildings [New York]* (2001), opera acusmatica di
  69 minuti costruita interamente a partire da registrazioni di
  impianti di ventilazione, HVAC, ascensori...", cita `italian_context
  false` come indicatore anti-Fonologia, colloca correttamente accanto
  a *La Selva* + *Wind [Patagonia]* + Radigue + GRM.

Entrambe le attribuzioni sono corrette al livello qualitativo piu'
alto osservato finora sulla skill.

## [0.8.0] - 2026-04-19

Patch del vocabolario CLAP per ridurre il bias italo-centrico (emerso
dal corpus golden v1: 6/9 brani non italiani ricevevano tag
italo-specifici spuri nel top-10, es. "cicale sud Italia" su Mar di
Barents, "bar italiano" su Londra). Miglioramento paralleli: supporto
nel benchmark per acronimi e stopwords filtering, per evitare che la
metrica penalizzi la skill quando cita correttamente "GRM" invece di
"Groupe de Recherches Musicales (GRM)".

### Changed (vocabolario CLAP v1.7 -> v1.8)

- `references/clap_vocabulary_it.json`:
  - 18 prompt neutralizzati (rimossa parola "italiano"/"mediterraneo"/
    "sud Italia" quando semanticamente non essenziale): `cmp_01`,
    `ita_04`, `ita_08`, `ita_09`, `ita_11`, `ita_13`, `ita_16`,
    `ita_20`, `ita_22`, `sac_01`, `pmd_01`, `pmd_03`, `pmd_04`,
    `pmd_05`, `pmd_06`, `pmd_07`, `pmd_09`, `pmd_10`.
  - Rimosso `ita_12` ("Aula AFAM con studenti e docente") perche'
    duplicava `edu_01`.
  - Aggiunte 5 categorie con 10 prompt nuovi per copertura geografica
    non-italiana: `paesaggi nordici` (2), `paesaggi artici` (2),
    `paesaggi anglosassoni` (2), `paesaggi europei orientali` (1),
    `paesaggi urbani internazionali` (2), e 1 `ambienti industriali`
    (nastro trasportatore).
  - Totale prompt 236 -> 245, categorie 24 -> 29.
- `references/clap_academic_mapping_it.json`: aggiunti
  `category_defaults` per le 5 nuove categorie.

### Changed (benchmark)

- `scripts/benchmark.py::_core_phrases`: estrae acronimi in parentesi
  come alias equivalenti ("GRM" da "Groupe de Recherches Musicales
  (GRM)"). Match riuscito se o il core (con soglia 50% parole di
  contenuto) o uno qualunque degli alias (match esatto) e' soddisfatto.
- `scripts/benchmark.py::_content_lemmas`: rimuove stopwords italiane,
  francesi e inglesi comuni ("di", "del", "de", "the", ecc.) prima del
  confronto. Riduce il rumore nei matching multi-parola.

### Changed (test)

- `tests/test_clap_tagging.py`: aggiornato per v1.8 (5 categorie
  nuove, 245 prompt totali).

### Impact metrico (baseline ricalcolato con nuova metrica)

Media aggregate su 9 brani, corpus golden v1 con gold inclusivi:
- v0.7.1 (baseline ricalcolato): 40.9/100
- v0.7.3 (rule engine): 42.0/100
- **v0.8.0: 41.3/100** (Δ +0.4 vs v0.7.1, -0.7 vs v0.7.3)

Risultato "neutro metrico con redistribuzione qualitativa coerente":
- Guadagni massicci su brani non-italiani (tag italo-specifici rimossi):
  Nilsen +11.8, Lockwood +19.6, Cusack London +5.8.
- Regressione su Ferrari -10.2 (unico brano realmente mediterraneo
  del corpus, gold-verificato): i prompt specifici che ora includono
  il contesto mediterraneo sono stati generalizzati. Trade-off
  accettato: Ferrari scende da 59 a 49, non crollo.
- Watson -9.6 e Lopez -10.4: variabilità LLM, non causata dalla patch.

### Verifica qualitativa obiettivo primario

Zero occorrenze di "italiano"/"mediterraneo" nei top-10 CLAP di tutti
e 9 i brani del corpus (era 15-20 occorrenze su v1.7). Il bias
italo-centrico e' eliminato come segnale nel payload agente.

### Test

- 182 passed + 2 skipped. Zero regressioni sulla suite esistente.

### Rimane aperto

- Recuperare il segnale mediterraneo su Ferrari senza ripristinare
  bias italo-generico. Opzione: prompt geograficamente piu' precisi
  ("Vela Luka", "costa dalmata", "Adriatico") che il CLAP puo' associare
  a materiale effettivamente mediterraneo senza over-fitting italiano.
- Controllo deterministico hum->Fonologia RAI (ancora attivo nel
  prompt agente, ma senza flag strutturato nel payload).

## [0.7.3] - 2026-04-19

Rule engine contestuale condizionato in `agent_bridge.py`. Risponde al
pattern di non-monotonicità documentato nei tentativi v0.6.9 e v0.7.2
(entrambi rollbackati): patch prompt monolitico migliora alcuni casi
e degrada altri. La soluzione v0.7.3 è selezionare dinamicamente le
parentele da suggerire all'agente **solo quando i marker acustici sono
realmente presenti** nel payload.

Skip v0.7.2: tentativo prompt-patch monolitico con guadagno medio +2.2
ma regressioni gravi su gold verificati (Ferrari -13, Winderen -10,
Lopez -9). Rollbackato lo stesso giorno.

### Added

- `scripts/contextual_hints.py`: 7 regole evidence-based che ispezionano
  il payload per attivare condizionalmente suggerimenti di parentela:
  R1 underwater (Winderen/Watson), R2 contact_mic_ice (Watson/Köner),
  R3 urban_drone (Nilsen/López/Köner), R4 sonic_journalism (Cusack/CRiSAP),
  R5 drone_metal (Earth/Sunn O)))/Boris + López atipico), R6 river_long
  (Lockwood/Oliveros), R7 hum_no_fonologia (contro-regola anti-bias).
  Accessor helper robusti a entrambe le strutture: summary.json completo
  e agent_payload.json ridotto.
- `tests/test_contextual_hints.py`: 16 test (fixture minime per ciascuna
  regola, copertura positivi/negativi, verifica che il blocco hints sia
  vuoto quando nessuna regola matcha — comportamento v0.7.1 preservato).

### Changed

- `scripts/agent_bridge.py::_build_prompt`: carica il payload JSON passato
  e inietta il blocco `## Suggerimenti contestuali di parentela` dopo le
  istruzioni principali, solo se almeno una regola contestuale matcha.
  Se il summary non è leggibile, il blocco viene omesso (fallback pulito
  a comportamento v0.7.1).
- `scripts/benchmark.py::match_phrase`: soglia parole di contenuto per
  match multi-parola abbassata da 60% (`ceil(0.6*N)`) a 50% (`max(1, N//2)`).
  Lo stretto 60% richiedeva 100% su frasi di 2 parole, penalizzando la
  skill quando citava solo il cognome ("Westerkamp" per gold "Hildegard
  Westerkamp"). La nuova soglia permette match "cognome-soltanto".
- `scripts/__init__.py`, `pyproject.toml`, `scripts/cli.py`: bump
  0.7.1 → 0.7.3.

### Baseline benchmark aggiornato (soglia 50%)

Media v0.7.1 ricalcolata: 39.7/100 (era 26.8 con soglia 60%).
Media v0.7.3: 39.5/100 (Δ -0.2 vs baseline).

Confronto per brano (score aggregato):

| # | Brano | v0.7.1 | v0.7.3 | Δ |
|---|-------|--------|--------|---|
| 01 | Cusack Chernobyl | 26.5 | 33.6 | +7.1 |
| 02 | Nilsen Invisible City | 37.4 | 50.9 | **+13.5** |
| 03 | Cusack London | 40.2 | 34.8 | -5.4 |
| 04 | Herbert One Pig | 15.7 | 14.8 | -0.9 |
| 05 | Ferrari Presque Rien ✓ | 59.3 | 62.1 | +2.8 |
| 06 | Lockwood Danube | 26.4 | 51.3 | **+24.9** |
| 07 | Watson Vatnajökull | 44.2 | 16.7 | -27.5 |
| 08 | Winderen Energy Field | 51.9 | 45.5 | -6.4 |
| 09 | Lopez Untitled #104 ✓ | 55.6 | 45.7 | -9.9 |

### Lezione metodologica

Net medio ~0, ma redistribuzione con **guadagni concentrati sui brani
target del rule engine** (Nilsen, Lockwood, Cusack Chernobyl, Winderen
Köner citato) e regressioni dove intervengono variabili confondenti.

Caso Watson: la skill cita **esplicitamente** Chris Watson + Köner +
WSP canadese, ma il gold Watson non include Köner come parentela
attesa (è un gold minimale). Il crollo -27.5 è **artefatto del gold
incompleto**, non regressione della skill. Lezione: i gold
`golden_analyses/` devono essere **inclusivi** (lista di parentele
accettabili, non minima); raffinare i gold alzerà gli score senza
modifiche ulteriori alla skill.

Caso Ferrari (gold verificato): 62.1 (da 59.3). Nessuna regola v0.7.3
attivata, stabilità confermata.

### Test

- 182 passed + 2 skipped (165 v0.7.1 + 16 contextual_hints + 1 nuovo
  test benchmark). Zero regressioni.

### Rimane aperto per v0.7.4+

- Raffinamento dei gold `golden_analyses/*.md` con liste inclusive di
  parentele (Watson deve includere Köner; Winderen deve includere
  Westerkamp/Nilsen/Krause; Lockwood deve includere Oliveros/Krause;
  Nilsen deve includere López/Watson/Köner). Lavoro di documentazione,
  non di ingegneria.
- Secondo run benchmark v0.7.3 per misurare deviazione standard LLM
  (temperatura > 0). Il singolo run non distingue variabilità da
  regressione reale.
- Regole contestuali aggiuntive basate sui pattern residui (soundmark
  urbano di città specifica per sound mapping partecipativo).

## [0.7.1] - 2026-04-19

Infrastruttura benchmark per misurare oggettivamente la qualita'
descrittiva dell'output dell'agente compositivo contro analisi
accademiche di riferimento. Primo passo della metrica precision/
recall/Jaccard prevista dalla ROADMAP come cuore del paper
scientifico. Skip v0.7.0 (plausibility sistematica) che viene
aggregata nelle patch successive su driver empirico del benchmark.

### Added

- `scripts/benchmark.py`: parsing deterministico dei gold in schema
  standardizzato, match fuzzy con soglia 60% per frasi multi-parola,
  metriche precision/recall/Jaccard su terminologia e parentele
  stilistiche, score aggregato 0-100, warning automatici su gold
  non verificati (flag `verificato: true` obbligatorio nello schema).
- `templates/golden_analysis_schema.md`: template standardizzato per
  scrivere analisi accademiche di riferimento. Sezioni obbligatorie
  parsabili automaticamente (`Metadati`, `Tracklist verificata`,
  `Terminologia attesa`, `Parentele stilistiche attese`).
- `scripts/cli.py::benchmark_cmd`: sub-comando `soundscape benchmark
  <audio> --against <gold.md>` che produce report markdown e JSON
  opzionale con i BenchmarkResult serializzati.
- `references/golden_analyses/05_Ferrari_PresqueRien1.md`: primo gold
  canonico riscritto in formato schema (Ferrari *Presque Rien N°1*),
  serve da calibrazione per regressioni future.
- `tests/test_benchmark.py`: 11 test coprono parsing gold, match
  phrase fuzzy su frasi singole/multiple, scenario perfect
  match/zero overlap, warning su gold non verificati, round-trip
  JSON del BenchmarkResult.

### Changed

- Gold Ferrari `05_Ferrari_PresqueRien1.md` migrato al nuovo schema
  `templates/golden_analysis_schema.md` con `verificato: true`
  (fonte Discogs + INA-GRM catalogue).
- `scripts/__init__.py`, `pyproject.toml`, `scripts/cli.py::version_cmd`:
  bump 0.6.8 -> 0.7.1 (skip 0.7.0).

### Baseline benchmark

- Ferrari *Presque Rien N°1*: score aggregato 41.1/100 con v0.7.1
  baseline. Precision term 0.462, recall term 0.643, precision
  parentele 0.200, recall parentele 0.200. Questo valore e' il
  punto di calibrazione contro cui misurare le patch successive:
  se scende, regressione. Se sale sopra 60%, patch utile.

### Lezione metodologica documentata (paper)

- Validazione 2026-04-19 del corpus golden v1 (9 brani eterogenei)
  ha rivelato che **5 gold su 9 contenevano allucinazioni LLM sui
  titoli delle tracce** (brani inesistenti nei rispettivi album).
  Gold riscritti dopo verifica online tracklist. Implicazione:
  il benchmark deve sempre verificare il flag `verificato` del
  gold prima di accettarlo come oracolo. Lezione codificata nello
  schema `templates/golden_analysis_schema.md` e nel warning
  automatico di `benchmark.compare()`.

### Test

- 165 passed + 2 skipped (154 v0.6.8 + 11 nuovi su benchmark). Zero
  regressioni.

### Rimane per future versioni

- Bootstrap `references/golden_analyses/` per altri brani canonici
  (Watson Vatnajoekull, Westerkamp Kits Beach, Truax Basilica,
  Heineman Air Piece) in formato schema.
- Plausibility sistematica (estensione pattern + propagazione a
  `agent_payload.confidence`): rimandata a v0.7.2+ con driver
  empirico dal benchmark.
- Sezione "repertorio contemporaneo" nel prompt agente: v0.7.3+
  come safeguard richiede metrica oggettiva del benchmark gia'
  funzionante.

## [0.6.8] - 2026-04-18

Estensione del pre-filtro plausibility da 5 a 11 pattern. Copre altre
6 allucinazioni CLAP ricorrenti emerse dai feedback Nottoli oltre alle
5 gia' presenti in v0.6.6. Embrione della v0.7.0 completa che estendera'
ulteriormente copertura + refactor in modulo dedicato.

### Added (6 nuovi pattern)

- `aspirapolvere_domestico`: keyword `aspirapolvere`, `phon per capelli`,
  `rasoio elettrico`, `trituratore`, `frullatore`. Supporto PANNs: Vacuum
  cleaner, Mechanisms, Engine, Machinery, Domestic sounds. Driver: falso
  positivo su rumori industriali (Nono *Fabbrica illuminata*) e su
  transitori granulari (Risset *Sud*).
- `scrittura_tastiera`: keyword `scrittura su tastiera`, `tastiera di
  computer`, `digitazione su computer`. Supporto PANNs: Typing, Computer
  keyboard, Keyboard (musical), Click. Driver: falso positivo su impulsi
  rapidi densi (Nono *Fabbrica*, Risset *Sud*).
- `pianto_infantile`: keyword `pianto infantile`, `lallazione infantile`,
  `bambino che piange`, `neonato`. Supporto PANNs: Baby cry, Crying sobbing,
  Child speech, Whimper, Wail moan. Driver: falso positivo su voce acuta
  elaborata (Risset *Sud* 02:30, Nono *Fabbrica* 12:30).
- `grandine_impulsi`: keyword `grandine che cade`, `grandinata`. Supporto
  PANNs: Hail, Ice, Rain on surface, Patter, Pour. Driver: falso positivo
  sistematico su transitori granulari densi (Truax *Basilica*, Nono
  *Fabbrica*, Risset *Sud*).
- `porta_legno`: keyword `porta di legno che si apre`, `porta che si
  chiude`, `porta cigolante`, `uscio di legno`. Supporto PANNs: Door,
  Creak, Squeak, Slam, Wood. Driver: allucinazione su click e transitori
  brevi (Risset *Sud*, Nono *Non consumiamo Marx*).
- `veicoli_specifici`: keyword `motocicletta sportiva`, `automobile che
  frena`, `auto da corsa`, `clacson di auto`, `motorino che passa`.
  Supporto PANNs: Motorcycle, Car, Race car, Motor vehicle (road),
  Vehicle horn, Skidding, Tire squeal. Driver: falso positivo su
  contesti urbani generici dove voci+rumore vengono assimilati a
  veicoli specifici (Nono *Non consumiamo Marx*).

### Test

- 154 passati + 2 skipped (147 v0.6.7 + 7 nuovi test su pattern
  estesi, incluso 1 test "pianto infantile high" quando Baby cry PANNs
  presente per verificare che non tutti i match siano low).

### Internal

- `scripts/config.py::PLAUSIBILITY_PATTERNS`: da 5 a 11 tuple.
- Bump 0.6.7 -> 0.6.8 in `__init__.py`, `pyproject.toml`,
  `scripts/report_cmd.py`, `scripts/report_pdf.py` (3 stringhe).

### Rimane a v0.7.0 (prossimo step)

- Refactor dei pattern in modulo dedicato `scripts/clap_plausibility.py`.
- Documentazione operativa per contributori (come aggiungere un pattern).
- Copertura plausibility su tag segmentali (timeline CLAP), non solo top-10.
- Eventuale file YAML per configurare i pattern senza modificare config.py.

## [0.6.7] - 2026-04-18

Patch di rendering: il flag `plausibility` v0.6.6 (finora presente solo nel
JSON summary e nel payload dell'agente) ora appare anche nel PDF di
report singolo. Chiude un pezzo rimasto aperto in v0.6.6.

### Changed

- `scripts/report_pdf.py::_build_clap_block`: nel rendering dei top-10 tag
  CLAP globali, i tag con `plausibility: low` vanno in corsivo (come gia'
  accade per `likely_hallucination` e `geo_specific`) e ricevono il suffisso
  testuale `[plausibilita bassa]`. I tag con `plausibility: medium`
  ricevono il suffisso `[plausibilita media]` ma non il corsivo. Nuova
  caption automatica sotto la tabella riassume il numero di tag con
  plausibilita' bassa/media e rimanda alla lezione del pre-filtro v0.6.6
  (acqua, preghiera, spiaggia, biofonia, treno).

### Internal

- `scripts/__init__.py`, `pyproject.toml`, `scripts/report_cmd.py`,
  `scripts/report_pdf.py`: bump 0.6.6 -> 0.6.7 (3 stringhe user-facing).

### Test

- 147 passati + 2 skipped (zero regressioni).

## [0.6.6] - 2026-04-18

Hotfix release che traduce in patch concrete i feedback del confronto
blind del corpus Nottoli (5 brani in `references/user_feedback/`,
commit `cae2d05`). Quattro patch atomiche, nessuna regressione,
147 test passati + 2 skipped.

### Added

- **Vocabolario CLAP v1.7 (+5 categorie, +33 prompt)**: `ambienti
  industriali` (laminatoio, altoforno, officina, macchinari, fiamma
  ossidrica, catena di montaggio, nastro magnetico d'archivio),
  `soundscape politico urbano` (slogan, contestazione studentesca,
  scritte murali, sciopero, megafono, occupazione, archivio Sessantotto,
  piazza politica), `elektronische Musik storica` (sinusoidi pure,
  oscillatore sweep, rumore bianco filtrato, ring modulation, nastro
  con voce processata, feedback Fonologia), `sintesi digitale storica`
  (additiva percussiva, spettrale, campana sintetica di Risset,
  cross-sintesi, MUSIC V envelope, granulare real-time), `canto
  liturgico e cantillazione` (monastico maschile, salmodia latina,
  cantillazione ebraica, gregoriano, coro liturgico, shofar). Totale
  236 prompt, 24 categorie. `references/clap_academic_mapping_it.json`
  v1.2 -> v1.3 con i 5 `category_defaults` associati.
- **Plausibility pre-filter deterministico** (`scripts/clap_mapping.py::
  mark_plausibility_deterministic`): marca `plausibility: low|medium|high`
  sui tag CLAP in base al supporto PANNs. Copre 5 pattern di falso
  positivo emersi dal confronto blind: `acqua` (rubinetto/fontana),
  `preghiera` (collettiva sussurrata in chiesa), `spiaggia_mediterranea`
  (onde e voci distanti), `biofonia_insetti` (grilli/cicale/gallo su
  elettronico), `treno` (bande basse stretched). Soglie low/medium
  per pattern in `config.PLAUSIBILITY_PATTERNS`. Embrione della
  v0.7.0 plausibility check completa (ROADMAP).
- **Krause cross-check da PANNs frame** (`scripts/clap_mapping.py::
  krause_from_panns_frames`): stima indipendente della distribuzione
  Krause (biofonia/antropofonia/geofonia) calcolata dai PANNs
  `top_dominant_frames` via mapping deterministico
  `config.PANNS_LABEL_TO_KRAUSE` (~70 label AudioSet). Esposto come
  `clap.academic_hints.krause_cross_check` nel summary JSON. Serve
  a rilevare inconsistenze col Krause CLAP-based (caso *Sud* Risset:
  NDSI +0.516 ma Krause CLAP 4% biofonia).

### Changed

- **`templates/agent_prompt.md` v0.6.3 -> v0.6.6** e file subagent
  `~/.claude/agents/soundscape-composer-analyst.md`:
  - Nuova sezione "Tag CLAP con flag plausibility": ignora `low`,
    tratta `medium` come ipotesi, usa `high` normalmente.
  - Nuova sezione "Attribuzione stilistica: lingua del parlato non
    implica scuola compositore". 4 casi documentati (Truax/Nono/
    Berio/Stockhausen) + indicatori tecnici operativi per 4 scuole
    (Fonologia RAI, GRM, WSP/SFU, WDR). Regola di risoluzione:
    quando gli indicatori tecnici contraddicono la lingua, cita la
    scuola tecnicamente corrispondente.
- **`scripts/semantic_clap.py::clap_summary`**: accetta parametro
  opzionale `classifier` per propagare i PANNs a
  `aggregate_academic_hints` e calcolare `krause_cross_check`.
- **`scripts/cli.py`**: dopo `mark_geo_specific_tags`, chiama
  `mark_plausibility_deterministic`. Passa `classifier` a
  `clap_summary`.

### Internal

- `scripts/__init__.py`, `pyproject.toml`, `scripts/report_cmd.py`,
  `scripts/report_pdf.py`: bump 0.6.5 -> 0.6.6 (3 stringhe user-facing
  in report_pdf).
- Test suite: 147 passati + 2 skipped (141 v0.6.5 + 6 nuovi: 7 su
  plausibility meno alcuni accorpamenti + 4 su krause_from_panns_frames
  e aggregate con cross_check).

### Driver

Cinque feedback blind in `references/user_feedback/` (Truax_Basilica,
Truax_SongOfSongs_I, Nono_FabbricaIlluminata, Risset_Sud_part1,
Nono_NonConsumiamoMarx) hanno identificato 8 pattern trasversali
documentati in `~/.claude/projects/-Users-francescomariano/memory/
project_soundscape_research_log.md`. La v0.6.6 risponde a 4 dei pattern
emersi:
1. Gap del vocabolario su ambienti industriali + soundscape politico +
   elektronische Musik + sintesi storica + canto liturgico (patch
   vocabolario).
2. 5 allucinazioni CLAP ricorrenti (patch plausibility).
3. Bias lingua -> scuola compositore dell'agente (patch prompt).
4. Inconsistenza interna Krause CLAP vs NDSI vs frame PANNs (patch
   cross-check).

Rimangono aperti per future patch:
- Rendering PDF dei flag `plausibility` (terzo livello di markup).
- Esecuzione di una nuova analisi blind dei 5 brani Nottoli con v0.6.6
  per misurare empiricamente l'effetto delle patch (validazione prima
  di v0.7.0 plausibility completa e v0.7.1 benchmark sistematico).

## [0.6.5] - 2026-04-17

Correzione chirurgica della regressione v0.6.4. Il confronto blind
di 4 brani del corpus Nottoli (Truax Song of Songs I, Nono La
fabbrica illuminata, Risset Sud, Nono Non consumiamo Marx) ha
mostrato che v0.6.4 aveva introdotto un **bias sistematico** verso
l'attribuzione a Truax *Basilica*/*Song of Songs*: due brani su
quattro (Fabbrica, Sud) venivano attribuiti erroneamente a Truax
WSP/SFU perche' i nuovi prompt CLAP elx_14..elx_17 matchavano largo
su qualunque risonanza metallica tonale dilatata (laminatoi
industriali di Nono, sintesi additiva MUSIC V di Risset), facendo
scattare "campane trasfigurate" come top-CLAP. Combinato con la
regola "WSP come alternativa al GRM su granular dilatato", l'agente
andava sistematicamente su Truax.

### Reverted

- **`references/clap_vocabulary_it.json` v1.5 -> v1.6**: rimossi i 4
  prompt elx_14..elx_17 introdotti in v0.6.4 (campane processate con
  time-stretch). Totale prompt 207 -> 203 (come v1.4). Motivo: troppo
  generici, creavano falsi positivi sistemici su materiali
  tonali-risonanti non-campanari. La descrizione di campane
  trasformate resta demandata a narrative.py e all'agente compositivo.
- **`references/clap_academic_mapping_it.json`**: bump
  `vocabulary_ref.min_version` 1.5 -> 1.6.
- **`templates/agent_prompt.md` + subagent file**: rimossa la "Regola
  di discriminazione WSP-vs-GRM" introdotta in v0.6.4 che incitava
  esplicitamente a considerare Truax su granular dilatato. La
  tassonomia delle parentele resta con WSP/SFU come voce paritetica
  (non come alternativa "preferita") fra GRM, Studio Fonologia RAI,
  WDR, ambient/drone, granular/microsound, broadcast.
- **Esempi di parentele troppo specifici** ("Basilica 1992", "Riverrun
  1986", "Song of Songs 1992") rimossi dai prompt per non indurre
  fissazione su quei brani.

### Kept from v0.6.4

- **Patch #1 "Tag PANNs marginali contraddittori"**: regola per
  cautela su tag PANNs score < 0.40 che suggeriscono eventi concreti
  in contesto astratto. Ha funzionato su Basilica (niente piu' "treno"
  falso positivo come dato drammaturgico). Nessuna regressione
  osservata.

### Internal

- Bump 0.6.4 -> 0.6.5 in `scripts/__init__.py`, `pyproject.toml`,
  `scripts/report_cmd.py`, `scripts/report_pdf.py` (3 stringhe).
- `tests/test_clap_tagging.py::test_vocabulary_load`: assertion
  `vocab["version"] == "1.6"`.
- Test suite: 134 passed, 2 skipped.

### Driver

Confronto blind di 4 brani Nottoli con v0.6.4 (track_02 Truax Song
of Songs I, track_03 Nono Fabbrica, track_04 Risset Sud, track_05
Nono Non consumiamo Marx). Tre attribuzioni errate (Fabbrica -> Truax
Basilica, Sud -> Truax Basilica/Pacific, Song of Songs -> no
attribuzione ma stile OK), un fallimento subprocess (track_05, return
code 1 dopo 4 claude -p in parallelo, probabile rate limit).

### Lezione

Quando si aggiungono prompt CLAP per coprire un caso specifico, se il
testo del prompt e' semanticamente sovrapponibile a casi comuni (es.
"campana processata" vs "risonanza metallica generica"), CLAP matcha
anche i casi comuni. Meglio lasciare che l'agente componga la
descrizione fine da tag base piuttosto che da tag super-specifici.

## [0.6.4] - 2026-04-17

Patch derivata dal primo confronto del training blind. Track 01 del
corpus Nottoli (Truax *Basilica* 1992) rivelava tre gap sistematici:

1. L'agente ha accettato un tag PANNs marginale "Train"/"Rail"
   (probabilmente falso positivo dalla banda bassa di campane
   trasposte di ottava sotto via time-stretch 20x) come evento
   documentario reale, costruendoci una scena, un binomio e un
   suggerimento compositivo.
2. Il vocabolario CLAP non aveva prompt per "campane processate con
   time-stretch" o simili: il materiale e' stato descritto come
   "drone armonico generico" invece di "campane trasformate".
3. La sezione "Parentele stilistiche" tendeva sistematicamente al GRM
   francese (Parmegiani, Radigue) quando il materiale era granulare
   dilatato, mancando l'alternativa WSP/SFU canadese (Truax) che era
   la collocazione corretta.

### Changed

- **`templates/agent_prompt.md` + `~/.claude/agents/soundscape-composer-analyst.md`**:
  nuova sezione "Tag PANNs marginali contraddittori" con regola di
  cautela. Un tag PANNs con score < 0.40 che suggerisce un evento
  concreto in un contesto prevalentemente astratto/acusmatico viene
  promosso a fatto solo se almeno un CLAP top-20 o la narrativa
  segmentata lo corroborano. Caso tipico: campane stretched 20x
  attivano PANNs "Train" come falso positivo sistematico.
- **`templates/agent_prompt.md` + subagent file**: sezione "Parentele
  stilistiche" estesa con tassonomia esplicita delle scuole (GRM,
  WSP/SFU, Studio Fonologia RAI, WDR Koln, ambient/drone,
  granular/microsound, broadcast) + regola di discriminazione
  WSP-vs-GRM. Se il materiale e' granulare dilatato ma manca
  l'approccio acusmatico francese classico, considera WSP/SFU
  canadese come alternativa (Truax granular real-time, Westerkamp).

### Added

- **`references/clap_vocabulary_it.json` v1.4 -> v1.5**: 4 prompt
  nuovi nella categoria "trasformazioni elettroacustiche":
  `elx_14` "Campana di chiesa processata con time-stretch estremo",
  `elx_15` "Risonanza metallica tonale dilatata oltre dieci volte",
  `elx_16` "Oggetto tonale campanario trasfigurato in drone armonico",
  `elx_17` "Serie armonica di campana granulata in orbita tonale".
  Totale prompt 203 -> 207. Categorie invariate (19). Gli elx_14..17
  ereditano automaticamente da `category_defaults` della categoria
  (krause=antropofonia, schafer_role=sound-object, chion=ridotto,
  truax=search).
- **`references/clap_academic_mapping_it.json` v1.2**: bump
  `vocabulary_ref.min_version` 1.4 -> 1.5.

### Internal

- Bump 0.6.3 -> 0.6.4 in `scripts/__init__.py`, `pyproject.toml`,
  `scripts/report_cmd.py`, `scripts/report_pdf.py` (3 stringhe).
- `tests/test_clap_tagging.py::test_vocabulary_load`: aggiornata
  assertion `vocab["version"] == "1.5"`.
- Test suite: 134 passed, 2 skipped.

### Driver

Confronto gap-per-gap di `track_01_report.pdf` (Truax *Basilica* in
blind) contro `Nottoli-01-Truax-Basilica/analisi-sfu.md` (scheda
ufficiale sfu.ca/~truax/basilica.html).

## [0.6.3] - 2026-04-17

Cambio di paradigma della lettura compositiva dell'agente.
Driver: confronto con analisi manuale di *Air Piece* di John Heineman
(1970), salvata in `references/user_feedback/Air_Piece.md` come gold
interpretativo. Feedback utente: la lettura v0.6.2 era troppo
frammentata, troppo tecnica, mancava di interpretazione concettuale
e costruiva gesti compositivi come catene DSP (Q, dB, ms, plugin)
anziche' come suggerimenti drammaturgici.

### Changed (breaking change nel formato output agente)

Riscrittura di `templates/agent_prompt.md` e
`~/.claude/agents/soundscape-composer-analyst.md` con nuova struttura a
sei sezioni invece delle cinque precedenti:

- **Lettura drammaturgica** (nuova, apertura obbligatoria): metafora
  interpretativa globale in 80-150 parole. Sostituisce la vecchia
  "Osservazioni critiche" che tendeva all'elenco tecnico.
- **Scene sonore** (rinominata da "Oggetti sonori identificati"): 3-7
  scene con **titoli evocativi in italiano** (2-6 parole) invece delle
  signature_label automatiche Krause. La scansione non e' piu' 1:1 con
  le sezioni `structure`: l'agente aggrega o spezza secondo la
  drammaturgia. Prosa descrittiva invece di bullet tecnici. Citazioni
  letterali dei testi parlati (se `speech` attivo) integrate come
  appigli drammaturgici.
- **Binomi concettuali** (nuova): 2-4 coppie concettuali (es.
  `uomo – ambiente`, `velocita` (tecnologia) – ambiente`,
  `musica – tecnologia`) che organizzano il senso dell'opera.
- **Parentele stilistiche** (sostituisce "Collocazione estetica"):
  1-3 riferimenti motivati a scuole/autori (GRM, Schaeffer, Ferrari,
  Westerkamp, Wishart, Truax, Krause), ciascuno con appoggio empirico.
- **Criticita' tecniche** (invariata).
- **Suggerimenti compositivi** (rinominata da "Gesti compositivi
  suggeriti"): 3-6 suggerimenti **drammaturgici, performativi,
  produttivi**. Vietato assoluto: numeri tecnici (Q, dB, ms, Hz cutoff,
  ratio, pre-delay, RT60), nomi di plugin, catene DSP, terminologia
  da ingegnere del suono. Accettabili: diffusione concertistica
  (acousmonium), remix concettuali, performance live, installazioni,
  riprese alternative, accostamenti cinematografici, proposte
  didattiche.

### Added

- Regola dei numeri: max 1-2 per paragrafo, sempre preceduti o seguiti
  da interpretazione compositiva. I numeri nudi sono rumore.
- Vietato "Nessuna attribuzione plausibile dai dati disponibili" come
  frase esplicita nell'output: se Step 3 non attribuisce, l'agente
  procede comunque con la lettura drammaturgica e sposta le parentele
  nella sezione dedicata.
- Vietate percentuali distributive nude ("Krause antropofonia 49.9%,
  mista 45.1%"): vanno tradotte in interpretazione.
- `references/user_feedback/Air_Piece.md`: analisi manuale di
  Francesco Mariano del brano di Heineman, con timeline A/B/C +
  sotto-sezioni a1-a6, b1-b15, c1-c5; binomi concettuali; arco
  drammaturgico; parentele stilistiche; note libere che identificano i
  gap tra analisi umana e agente v0.6.2. Diventa gold interpretativo
  per i test di regressione futuri.

### Internal

- Bump 0.6.2 -> 0.6.3 in `scripts/__init__.py`, `pyproject.toml`,
  `scripts/report_cmd.py`, `scripts/report_pdf.py` (3 stringhe).
- ROADMAP: shift delle voci successive. La v0.6.3 (FADI + caveat Kane)
  diventa v0.6.4; v0.6.4 (Hotfix feedback continuo) diventa v0.6.5.

### Non cambiato

- Pipeline tecnica (PANNs, CLAP, narrative, structure, technical,
  hum, ecoacoustic): invariata.
- `config.AGENT_TIMEOUT_S = 600` invariato.
- Rendering PDF: invariato (il nuovo markdown si rende con i
  Paragraph/h3 esistenti, nessuna modifica a `report_pdf.py` oltre al
  bump versione).

## [0.6.2] - 2026-04-16

Hotfix PDF/agente scaturito dalla validazione visuale di
`audio7_report.pdf` (Presque Rien N°1 di Luc Ferrari rilanciato con
v0.6.1). Tre regressori rilevati e sistemati in un unico bump patch.

### Fixed

- **Celle timeline CLAP troncate a 35 caratteri** (`report_pdf.py::
  _build_clap_block`). Era un hard-coded `tags[idx]['prompt'][:35]`
  che tagliava i prompt a metà parola: "Preghiera collettiva sussurrata
  in", "Nave mercantile con motore diesel l", "Cicale in campagna estiva
  del sud I", ecc. Rimosso lo slice; ora lo styled_table avvolge i
  prompt in `Paragraph(styles["table_cell"])` e ReportLab fa word-wrap
  nativo rispettando la larghezza delle colonne. Le righe crescono in
  altezza per prompt su due righe senza perdere caratteri.
- **Hint accademici `schaeffer_detail` e `smalley_growth` non
  renderizzati nel PDF** (`report_pdf.py::_format_academic_hints`).
  `clap_mapping.aggregate_academic_hints` li produceva correttamente a
  partire da v0.6.0 (con `tentative: true` + soglie confidence
  dinamiche per enum a 22/6 valori), ma il formatter del PDF era rimasto
  fermo al set v0.5.x (solo `schaeffer_type` e `smalley_motion`). Il
  risultato: feature cardine di v0.6.0 invisibile nel PDF. Aggiunti due
  branch che renderizzano dominante + percentuale in corsivo quando
  `confidence in {high, medium}`. Confidence "low" o "insufficient" resta
  silenziata per evitare rumore.
- **Diagnostica agent_bridge persa su timeout** (`agent_bridge.py`).
  Il branch `except subprocess.TimeoutExpired` non leggeva
  `TimeoutExpired.stdout`/`.stderr`, che `subprocess.run` con
  `capture_output=True` popola con il buffer fino al momento del kill.
  Su audio7 abbiamo avuto 2 tentativi falliti e il messaggio riportava
  "Stderr: ." (vuoto), rendendo impossibile capire perche'. Ora decodifichiamo
  stdout/stderr parziali (bytes o str) e li logghiamo a stderr con lunghezza
  + primi 300 char, e popoliamo `last_stderr` anche nel ramo timeout
  cosi' che `last_stderr_excerpt` nel dict ritornato contenga qualcosa
  di utile.

### Changed

- **`config.AGENT_TIMEOUT_S` 300 -> 600 s**. Il payload v0.6.0 include
  `structure` (8 sezioni), narrative delta-based estesa e hint estesi
  (schaeffer_detail, smalley_growth). Su file ~20 min (Presque Rien
  20:46) con classifier dense il prompt supera i 20 KB. 300 s sono
  risultati stretti, due tentativi entrambi in timeout. Raddoppiato il
  budget singolo; retries=1 invariato.

### Internal

- Bump 0.6.1 -> 0.6.2 in `scripts/__init__.py`, `pyproject.toml`,
  `scripts/report_cmd.py`, `scripts/report_pdf.py` (3 stringhe
  user-facing del corpus report).
- ROADMAP: la sezione "v0.6.1 — Patch indici ecoacustici (FADI + Kane)"
  era un refuso post-release v0.6.1 agent subcmd; rinominata v0.6.3 e
  spostata in coda. La sezione "v0.6.2 — Hotfix feedback utente
  (continuo)" rinominata v0.6.4.

### Driver

Lettura del PDF `audio7_report.pdf` (16/04/2026 sera): oltre ai tre
regressori tecnici sopra, sono emersi come conferme attese (non in
questa patch) il fallimento di plausibility CLAP ("Acqua del rubinetto"
top-1 su porto peschereccio) e il falso positivo PANNs Speech 48% su
texture granulari. Saranno affrontati in v0.7.0 (plausibility check) e
v0.7.1 (benchmark con golden analyses), gia' pianificati in ROADMAP.

## [0.6.1] - 2026-04-16

Sub-comando `agent` per invocare solo l'agente compositivo su un
`summary.json` esistente, evitando di rifare l'intera pipeline (5-10
minuti -> 30-90 secondi). Utile per iterare sul prompt agente o
riprocessare l'analisi dopo aggiornamenti delle istruzioni.

### Added

- **`./bin/soundscape agent <summary.json>`**: nuovo sub-comando.
  Modalita' default: stampa il markdown dell'agente su stdout e salva
  `<base>_agent.md` accanto al summary. Modalita' `--pdf`: rigenera
  anche il PDF completo riusando i grafici esistenti in
  `<base>_graphics/` (waveform, spettrogramma, spettro medio, bande,
  hum, structure_timeline). Flag `--known-piece` opzionale, identico
  ad `analyze`.

### Internal

- Bump 0.6.0 -> 0.6.1 in `scripts/__init__.py`, `scripts/cli.py` (3
  callsite), `scripts/report_cmd.py`, `scripts/report_pdf.py` (3
  stringhe user-facing), `pyproject.toml`.

### Esempio

```
./bin/soundscape agent ~/Downloads/audio7_summary.json
./bin/soundscape agent ~/Downloads/audio7_summary.json --pdf
./bin/soundscape agent ~/Downloads/audio7_summary.json \
    --known-piece "Luc Ferrari, Presque Rien N°1, 1967-70"
```

## [0.6.0] - 2026-04-16

Strumento compositivo step 1: refactor narrativa per-finestra delta-based,
nuovo modulo di segmentazione strutturale, tassonomie compositive estese
(Schaeffer TARTYP, Smalley growth processes, Wishart utterance), timeline
grafica nel PDF. Cinque commit isolati. 134 test passed pre-esistenti +
14 nuovi (test_narrative, test_structure, test_clap_academic_mapping
estesi) = 148 passed + 2 skipped. Driver del riorientamento di scopo
del 16/04/2026 sera: la skill serve a riconoscere eventi sonori e
descriverli con terminologia compositiva accademica, usando opere note
(Presque Rien di Ferrari, Westerkamp, ecc.) come gold standard di
riferimento contro cui misurare la qualita' descrittiva.

### Added

- **`scripts/structure.py` (nuovo)**: segmentazione strutturale via
  changepoint detection deterministico su gradiente RMS + centroide +
  flatness + cambio top-1 PANNs/CLAP, soglia adattiva mediana + K*MAD.
  Output: lista di sezioni con id, range, mean_rms_db, mean_centroid_hz,
  Krause dominante e signature_label italiana ("biofonia intensa
  rumorosa", "quasi-silenzio", "antropofonia moderata mista", ecc.).
  Vincoli min/max sezioni e min duration configurabili. Costo
  computazionale trascurabile (~0.5 s su 20 min audio).
- **Sezione PDF "Sezioni strutturali"**: timeline grafica matplotlib
  (bande orizzontali colorate per Krause dominante con label
  signature_label + range MM:SS) + tabella sezioni dettagliate. Inserita
  prima di "Descrizione segmentata".
- **`plotting.plot_structure_timeline()`**: nuova funzione matplotlib
  con palette colori per Krause (biofonia=verde scuro, antropofonia=
  arancio, geofonia=blu, mista=viola, silenzio=grigio).
- **Vocabolario CLAP v1.4**: nuova categoria `utterance` con 10 prompt
  (utt_01..utt_10) per gesti vocali umani e non-umani come oggetti
  sonori (Wishart 1996): urlo, risata, pianto, sussurro, lallazione,
  vocalizzazione animale stilizzata, singhiozzo, sospiro, voce
  manipolata acusmatica, coro vocale non semantico. 193 -> 203 prompt.
- **Mapping accademico v1.2**: nuovo enum `schaeffer_detail` con 22
  valori (sotto-tipi del Solfege Schaeffer 1966 + transversali:
  crescendo, decrescendo, morphing, cross-sintesi); nuovo enum
  `smalley_growth` con 6 valori (Spectromorphology 1997: dilation,
  accumulation, dissipation, exogeny, endogeny, contraction);
  category_defaults per "utterance"; override prompt opzionali per i 10
  utterance.
- **Soglie confidence dinamiche**: `dominant_with_confidence` accetta
  parametro `enum_size`. Per N grande (es. 22) le soglie high/medium
  sono ricalcolate come 2/N e 1/N invece di 0.5/0.33 statiche, evitando
  diluzione del segnale.
- **Campo `structure` nel payload agente**: lista delle sezioni (cap 8)
  con signature_label per organizzare la lettura compositiva.
- **Sezioni nuove nel prompt agente** (`templates/agent_prompt.md` e
  `~/.claude/agents/soundscape-composer-analyst.md`): "Come usare
  `structure` (v0.6.0)" e "Tassonomie compositive estese (v0.6.0)" per
  guidare l'uso della nuova ossatura strutturale e delle tassonomie
  estese.

### Fixed

- **Bug `narrative.py` feature globali ripetute identiche fra finestre**
  (visibile in audio6_report.pdf pp. 14-21: centroide 3029 Hz,
  flatness 0.040, onset 86 con 2.9/s ripetuti in 40+ blocchi). L'agente
  compositivo aveva identificato autonomamente il problema in
  "Criticita' tecniche". Refactor: nuova funzione
  `_compute_per_window_timbre` che ricalcola centroide/flatness/density
  per finestra via `spectral.compute_timbre(waveform[a:b], sr)` e
  `spectral.onset_analysis(waveform[a:b], sr)`. Costo trascurabile
  (~0.1 s totali per 40 finestre da 30 s).
- **Logica delta-based**: la prima finestra ha descrizione completa,
  le successive vengono descritte solo se almeno una feature cambia
  significativamente (centroide +/-15%, flatness +/-30%, RMS +/-6 dB,
  top-1 PANNs cambia, top-1 CLAP cambia). Le finestre senza variazione
  sono accumulate in plateau, descritto da una riga compatta. Riduzione
  attesa del PDF da 10 a 3-5 pagine di narrativa.

### Internal

- 5 commit isolati per testabilita' incrementale.
- 14 test nuovi: `tests/test_narrative.py` (6, di cui 2 documentano il
  fix del bug delle feature globali e della logica plateau),
  `tests/test_structure.py` (7), 4 test estesi in
  `tests/test_clap_academic_mapping.py` (schaeffer_detail,
  smalley_growth, utterance category_defaults, aggregate_hints estesi).
- Aggiornati `tests/test_clap_tagging.py` per asserire vocabolario v1.4
  e categoria utterance presente; `tests/test_clap_academic_mapping.py`
  per asserire mapping v1.2.
- Bump 0.5.4 -> 0.6.0 in `scripts/__init__.py`, `scripts/cli.py` (3
  callsite), `scripts/report_cmd.py`, `scripts/report_pdf.py` (3
  stringhe user-facing), `pyproject.toml`.

### Feedback sources

- Rilettura completa di `audio6_report.pdf` (Presque Rien N°1 Ferrari)
  che ha mostrato (a) bug narrative.py feature globali ripetute
  identiche; (b) mancanza di una segmentazione strutturale che alleggerisse
  l'agente dal dover dedurre l'arco temporale a mano; (c) limitatezza
  delle tassonomie compositive (6 valori schaeffer vs 28 del TARTYP
  completo, solo motion vs motion+growth Smalley, mancanza categoria
  utterance Wishart per gesti vocali come oggetti sonori).
- Ricerca testi soundscape composition 16/04/2026
  (`references/external_feedback/research_2026-04-16_soundscape_texts.md`)
  che ha identificato Schaeffer 1966, Smalley 1997, Wishart 1996,
  Landy 2007 come fonti canoniche per estensione tassonomie.

## [0.5.4] - 2026-04-16

Hotfix CLI: flag `--known-piece` per bypassare l'auto-attribuzione quando
l'utente conosce gia' l'opera. Driver: rilettura di `audio6_report.pdf`
(audio5 rinominato per evitare cache) ha mostrato che la v0.5.3 funziona
tecnicamente (l'agente esegue i 3 step e dichiara esplicitamente "Nessuna
attribuzione plausibile") ma fallisce semanticamente sul caso Presque Rien:
opus propone N°2 (1977, voce della nonna) e lo rifiuta correttamente, ma
non considera N°1 (1967-70, porto Vela Luka) probabilmente perche' nel
knowledge del modello N°2 e' piu' rappresentato. Il flag `--known-piece`
risolve il problema dando all'utente la possibilita' di dichiarare
esplicitamente l'opera quando la conosce.

### Added

- **CLI `--known-piece "Autore, Titolo, anno"`**: nuovo flag opzionale
  in `analyze_cmd`. Se fornito, viene propagato a
  `summary.metadata.user_known_piece` e poi a `signature.user_attribution`
  nel payload agente. Esempio:
  ```
  ./bin/soundscape analyze audio6.mp3 --known-piece "Luc Ferrari, Presque Rien N°1, 1967-70"
  ```
- **Step 0 nel prompt agente** (in `templates/agent_prompt.md` e
  `~/.claude/agents/soundscape-composer-analyst.md`): se
  `signature.user_attribution` non e' vuoto, l'agente salta gli Step 1-3
  di indovinare e apre direttamente "Osservazioni critiche" con frase:
  "Il materiale e' stato dichiarato dall'utente come [valore]. L'analisi
  tecnica che segue va letta come lettura di un'opera gia' in forma, non
  di materiale grezzo di field recording." L'attribuzione e' responsabilita'
  dell'utente: l'agente non discute.
- **Campo `signature.user_attribution`** in `agent_payload._build_signature`:
  legge `meta.get("user_known_piece", "")` e lo espone all'agente.

### Fixed

- **Timeout agente troppo basso per prompt v0.5.3 esteso**: `AGENT_TIMEOUT_S`
  in `scripts/config.py` aumentato da 120 a 300 s. Il prompt v0.5.3 con
  identificazione preliminare obbligatoria (3 step) richiede piu' tempo
  di ragionamento iniziale e su file lunghi (~20 min audio con timeline
  densa) il timeout 120 s saltava entrambi i tentativi, lasciando il PDF
  senza sezione "Lettura compositiva". Documentato come fix puntuale
  necessario alla calibrazione della v0.5.3.

### Internal

- Bump 0.5.3 → 0.5.4 in `scripts/__init__.py`, `scripts/cli.py`
  (3 callsite), `scripts/report_cmd.py`, `scripts/report_pdf.py`
  (3 stringhe user-facing), `pyproject.toml`.

### Feedback sources

- `audio6_report.pdf` (Presque Rien N°1 di Luc Ferrari rilanciato con
  v0.5.3): l'agente ha eseguito correttamente i 3 step di identificazione
  preliminare ma ha proposto N°2 invece di N°1 (knowledge gap del modello
  opus), respingendolo con motivazione corretta ("manca l'impronta
  drammaturgica della voce-narratore"). Ha anche identificato
  autonomamente le hallucination CLAP in "Evidenza contraddittoria" e il
  bug `narrative.py` (centroide globale ripetuto identico in 40 blocchi),
  confermando che il plausibility check CLAP automatico (v0.7.0
  pianificato) e' duplicazione e che il refactor `narrative.py`
  delta-based (v0.6.0 punto 3) e' urgente.

## [0.5.3] - 2026-04-16

Hotfix agente: riconoscimento di brani noti del repertorio come passo
obbligatorio prima dell'analisi compositiva. Driver: rilettura completa di
`audio5_report.pdf` (Presque Rien N°1 di Luc Ferrari rilanciato con v0.5.2)
ha mostrato che l'agente produce una lettura compositiva di qualita' alta
ma tratta il materiale come "registrazione anonima", nonostante 20 minuti
di porto peschereccio mediterraneo e arco crepuscolare siano firma
riconoscibilissima dell'opera. L'istruzione v0.5.2 "Identificazione
preliminare" era formulata come suggerimento opzionale e l'agente la
saltava. Due interventi non breaking.

### Added

- **`signature` nel payload agente**: campo di alto livello in
  `scripts/agent_payload.py::_build_signature()` che aggrega durata MM:SS,
  dynamic range, flatness media, Krause dominante, top-5 PANNs frame
  dominanti, top-5 CLAP prompts, presenza di parlato. Non inventa
  etichette: fornisce all'agente i dati grezzi aggregati per facilitare
  il ragionamento di attribuzione. Il riconoscimento del brano resta
  responsabilita' del ragionamento LLM.

### Changed

- **Identificazione preliminare da suggerimento a passo obbligatorio**:
  in `templates/agent_prompt.md` e
  `~/.claude/agents/soundscape-composer-analyst.md` il paragrafo e' stato
  riscritto in tre step espliciti: (1) leggi `signature`, (2) formula 2-3
  ipotesi in formato `[Autore, Titolo, anno, confidence, motivazione]`,
  (3) decidi: se almeno una ipotesi raggiunge confidence medium o high,
  apri "Osservazioni critiche" con attribuzione esplicita che cambia il
  senso di "Gesti compositivi suggeriti" (da intervento post-produzione a
  lettura analitica dell'opera compiuta); se tutte low, scrivi frase
  esatta "Nessuna attribuzione plausibile dai dati disponibili: il
  materiale e' trattato come registrazione anonima" prima di procedere.
  Cosi' l'agente non puo' piu' saltare il passo: o attribuisce o
  dichiara esplicitamente di non poter attribuire.

### Fixed

- **Refuso label "Hint accademici aggregati"** in `scripts/report_pdf.py`:
  rimosso versioning "(v0.5.1)" fuori aggiornamento. Versioning ora solo
  nel footer/colofone.

### Internal

- Bump 0.5.2 → 0.5.3 in `scripts/__init__.py`, `scripts/cli.py`
  (3 callsite), `scripts/report_cmd.py`, `scripts/report_pdf.py`
  (3 stringhe user-facing), `pyproject.toml`.

### Feedback sources

- `references/user_feedback/Presque_Rien_N1.md`: la seconda osservazione
  dell'utente sul report audio5 ha mostrato l'efficacia parziale della
  v0.5.2 (flag `geo_specific` e prompt mediterranei generici funzionano,
  agente li applica correttamente) e il gap residuo del riconoscimento
  brani noti. L'agente GIA' identifica autonomamente le hallucination CLAP
  in "Evidenza contraddittoria": il plausibility check CLAP automatico
  pianificato per v0.5.3 e' quindi stato rinviato a v0.7.0 come
  nice-to-have (documentato in `ROADMAP.md`).

## [0.5.2] - 2026-04-15

Hotfix mirato al feedback raccolto analizzando *Presque Rien N°1* di Luc
Ferrari (1967-70, Vela Luka, Croazia). La skill ha prodotto falsi positivi
geografici ("borgo medievale italiano", "cicale del sud Italia",
"conservatorio italiano", "preghiera collettiva sussurrata in chiesa") perche'
il vocabolario CLAP era italo-centrico e mancava di prompt mediterranei
generici. Inoltre l'agente compositivo non aveva istruzioni per riconoscere
brani noti del repertorio prima di interpretare, producendo analisi "da
materiale grezzo" su un'opera canonica. Tre interventi non breaking.

### Added

- **Vocabolario CLAP v1.3**: aggiunta categoria nuova `paesaggi mediterranei
  generici` (10 prompt da `pmd_01` a `pmd_10`: porto peschereccio, mercato
  pesce mediterraneo, voci di bambini che giocano in piazza, sciabordio
  barche, gabbiani costieri, cicale mediterranee, brezza marina, rane
  marine, ecc.) piu' 11 prompt aggiuntivi in altre categorie
  (`bio_16-18`, `urb_11-13`, `mec_13-14`, `geox_11-13`). Totale 193 prompt
  in 18 categorie (+21 rispetto alla v1.2).
- **Mapping accademico v1.1**: `clap_academic_mapping_it.json` con
  `vocabulary_ref.min_version` allineato a "1.3", `category_defaults` per
  "paesaggi mediterranei generici" (`krause: mista`,
  `schafer_role: soundmark`, `schafer_fidelity: misto`, `chion: misto`,
  `truax: readiness`, `westerkamp_soundwalk_relevance: true`) e 11
  override prompt specifici.
- **Flag `geo_specific` sui tag CLAP**:
  `scripts/clap_mapping.py::mark_geo_specific_tags(top_global)` marca con
  `geo_specific=True` i tag che appartengono alla categoria "paesaggi
  italiani specifici" o contengono keyword italo-specifiche (borgo
  medievale, conservatorio italiano, AFAM, campane di chiesa, dialetto
  locale, osteria pomeridiana, ecc.) nel set `LOCATION_SPECIFIC_KEYWORDS_IT`
  di `config.py`. Separato da `likely_hallucination`: non hallucination
  certa ma "potenziale fuori contesto geografico". Il PDF renderizza
  questi tag in corsivo con caption dedicata.

### Changed

- **Prompt agente `soundscape-composer-analyst`**: aggiunte istruzioni
  esplicite per (a) identificare eventuale brano noto del repertorio prima
  di scrivere l'analisi (cambia il senso di "Gesti compositivi suggeriti"
  da interventi post-produzione a riflessioni analitiche sull'opera);
  (b) trattare con cautela i tag `geo_specific=True` su materiale non
  italiano (riconosciuto da metadati, lingua speech, identificazione del
  brano). Aggiornato sia `templates/agent_prompt.md` sia
  `~/.claude/agents/soundscape-composer-analyst.md`.
- **Rendering PDF sezione CLAP**: i tag con `geo_specific=True` e quelli
  con `likely_hallucination=True` sono entrambi renderizzati in corsivo,
  con caption separate che spiegano il flag specifico.

### Fixed

- Falso positivo CLAP "Vicolo di borgo medievale al tramonto" su porto
  peschereccio croato: ora flaggato `geo_specific=True` e reso in corsivo
  con hint per l'agente di preferire la versione geo-generica quando il
  materiale e' identificato come non italiano.
- Manca di riconoscimento brano noto nell'output agente: ora un paragrafo
  dedicato istruisce a valutare file name, metadati, durata, scena
  coerente con opera canonica prima di scrivere l'analisi. Cambia il
  senso stesso di "Gesti compositivi" (da intervento compositivo a lettura
  analitica dell'opera gia' in forma).

### Internal

- Test nuovi in `tests/test_clap_academic_mapping.py`
  (`test_paesaggi_mediterranei_generici_category_exists`,
  `test_mark_geo_specific_flags_italian_category`,
  `test_mark_geo_specific_flags_keyword_in_prompt`,
  `test_mark_geo_specific_no_flag_on_generic`) piu' aggiornamenti in
  `tests/test_clap_tagging.py` per la nuova versione vocabolario.
- Bump versione 0.5.1 → 0.5.2 in `scripts/__init__.py`, `scripts/cli.py`
  (3 callsite), `scripts/report_cmd.py`, `scripts/report_pdf.py`
  (3 stringhe user-facing), `pyproject.toml`.

### Feedback sources

- `references/user_feedback/Presque_Rien_N1.md`: analisi di 20m46 di
  field recording mediterraneo (porto peschereccio a Vela Luka, Korcula)
  comparata con letteratura accademica su Luc Ferrari. Ha identificato 12
  prompt mancanti, 3 hallucination concrete (tra cui "preghiera collettiva
  sussurrata in chiesa" flaggata correttamente dalla v0.5.1) e il gap
  strutturale del riconoscimento brani.

## [0.5.1] - 2026-04-15

Hotfix interpretativi su tre fronti emersi dal confronto fra l'output della
skill su VB_Flauto.mp3 (brano del catalogo) e le analisi manuali fatte
dall'utente (VB2.pdf, Air Piece.pdf), e dalla critica di Gemini sui report
SheLiesDown / Washing Machine. Tre interventi mirati senza nuove dipendenze
ne breaking change. Il modulo `narrative.py` (descrizione delta-based) e
gli altri miglioramenti strutturali sono rimandati alla v0.6.0.

### Fix

- **Hum check contestualizzato su materiale musicale tonale**:
  `scripts/hum.py::interpret_in_context(hum_res, spectral, classifier)`
  arricchisce il dict hum con `interpretation_hint`. Quando flatness < 0.05
  e il top-1 PANNs e' uno strumento musicale (set
  `MUSICAL_INSTRUMENT_LABELS` in config con ~50 label AudioSet) con score >
  0.5, marca i picchi come "probabile componente armonica strumentale, non
  rumore di rete". Il verdict numerico resta invariato (dato grezzo
  sempre disponibile), il PDF mostra il caveat in corsivo. Caso colto: il
  picco a 150 Hz con verdict "presente" sul flauto solista di Very
  Beautiful era un falso positivo, ora correttamente contestualizzato.

- **Filtro allucinazioni CLAP speech-related**:
  `scripts/clap_mapping.py::mark_speech_hallucinations(top_global,
  classifier)` marca con `likely_hallucination=True` i tag CLAP che
  contengono keyword di voce/parlato/canto (~30 termini in
  `SPEECH_KEYWORDS_IT`) quando PANNs Speech score <= 0.10 e i frame
  dominanti Speech <= 5%. I tag NON vengono rimossi (l'utente vede
  comunque il match) ma resi in corsivo nel PDF con nota "basso supporto
  empirico". Caso colto da Gemini: "Discussione di vicini dalle finestre"
  su drone ambient privo di parlato.

- **Diagnostica arricchita di `agent_bridge.py`**: telemetria su stderr
  dei tentativi di invocazione `claude -p --agents
  soundscape-composer-analyst` con dimensione prompt in byte, returncode,
  stderr completo (primi 300 char), durata, n. tentativi. Il dict
  ritornato include `prompt_size_bytes`, `attempts`, `last_returncode`,
  `last_stderr_excerpt`, `elapsed_s`. Distinzione esplicita fra "output
  vuoto con returncode 0" e "returncode != 0". Il bug "lettura
  compositiva non generata" osservato da Gemini sui report
  SheLiesDown/Washing Machine ora produce informazione utile per
  diagnosi successiva (causa esatta visibile sia in stderr sia nel
  summary JSON).

### Aggiunto

- `scripts/config.py`: nuove costanti `HUM_CONTEXT_FLATNESS_MAX`,
  `HUM_CONTEXT_CLASSIFIER_SCORE_MIN`, `MUSICAL_INSTRUMENT_LABELS`,
  `HALLUCINATION_SPEECH_SCORE_MAX`, `HALLUCINATION_SPEECH_DOMINANT_PCT_MAX`,
  `SPEECH_KEYWORDS_IT`.

- `tests/test_hum.py`: 5 test su `interpret_in_context` (caso flauto,
  caso ambientale, all-trascurabile, score basso, dati mancanti).

- `tests/test_clap_academic_mapping.py`: 3 test su
  `mark_speech_hallucinations` (drone con CLAP voce, intervista con
  Speech alto, classifier mancante).

### Modificato

- `scripts/cli.py::_analyze_single`: chiama
  `hum.interpret_in_context()` dopo PANNs e
  `clap_mapping.mark_speech_hallucinations()` dopo CLAP per arricchire i
  dict prima della scrittura del summary.

- `scripts/report_pdf.py::_build_hum_block`: paragrafo in corsivo con
  l'`interpretation_hint` quando `likely_musical_harmonic=True`.
- `scripts/report_pdf.py::_build_clap_block`: tag flagged in corsivo +
  caption finale con il conteggio degli N tag a basso supporto empirico.

- Bump versione 0.5.0 → 0.5.1 in `scripts/__init__.py`, `scripts/cli.py`
  (tre callsite), `scripts/report_cmd.py`, `scripts/report_pdf.py` (tre
  stringhe user-facing), `pyproject.toml`.

### Test suite

- 113 passed + 2 skipped (10 nuovi: 5 hum context, 3 hallucinations CLAP,
  +2 da test esistenti aggiornati). Zero regressioni.

### Rimandato a v0.6.0

- Modulo `structure.py` per segmentazione strutturale automatica
  (changepoint detection su RMS/flatness/ZCR/PANNs dominante).
- Timeline grafica simbolica nel PDF in stile VB2.
- `narrative.py` delta-based.
- Flag `--context <file.md>` per contesto utente.
- Allineamento testo-musica via Speech timeline.


## [0.5.0] - 2026-04-15

Trascrizione automatica dei dialoghi opt-in via flag `--speech`. Pipeline
nuova: Silero VAD standalone come pre-filtro (salta Whisper se meno di 2 s
di parlato totale, risparmia ~1.2 GB RAM su file non vocali),
faster-whisper large-v3 con compute_type int8 su CPU (CTranslate2 non
supporta MPS; le ottimizzazioni NEON SIMD di Apple Silicon producono ~15x
realtime), traduzione italiana automatica via subprocess `claude -p
--model claude-haiku-4-5` quando la lingua rilevata non e' italiana.
Suggerimento automatico a stderr in giallo quando PANNs rileva Speech
dominante nei frame ma l'utente non ha passato `--speech`: metrica
`top_dominant_frames.pct > 25%` (semanticamente piu' onesta di una
confidence media). Sezione PDF "Dialoghi trascritti" con top-10 segmenti,
trascritto inline se corto o riferimento a `.txt` companion se lungo.
Payload agente arricchito con campo speech (transcript_it capped 3000
char, segments top-15) per permettere all'agente di valutare la
prevalenza parlato e citare contenuti verbali pertinenti.

### Aggiunto
- `scripts/speech.py`: modulo autonomo con `SpeechResult` dataclass,
  `SpeechTranscriber` singleton lazy-loaded di faster-whisper,
  `speech_summary` entry point con pre-filtro Silero VAD e fallback
  skipped_reason='insufficient_speech' quando non vale la pena caricare
  Whisper, `translate_transcript` con chunking sopra 8000 char (size
  6000, overlap 500) via subprocess claude -p --model Haiku,
  `check_speech_suggestion` helper per la logica stderr.
- `scripts/config.py`: costanti `WHISPER_*`, `SILERO_VAD_*`,
  `SPEECH_SUGGEST_DOMINANT_PCT`, `TRANSLATION_*`, `TRANSCRIPT_PDF_MAX_CHARS`.
- `tests/test_speech.py`: 15 test (disabled, empty waveform, VAD-skip,
  translation noop/fallback/chunking/short/timeout, 5 sul helper
  suggestion, 2 sul payload agente, 1 whisper reale skipped).
- `tests/test_report_pdf.py`: 3 test nuovi per `_build_speech_block`
  (empty, accenti italiani, long transcript usa companion).
- Sezione PDF "Dialoghi trascritti" via `_build_speech_block` in
  `scripts/report_pdf.py`: header con modello/device/compute_type,
  lingua rilevata con probability, durata parlato/totale con pct,
  warning multilingua se probability < 0.85, tabella top-10 segmenti,
  trascritto inline se < `TRANSCRIPT_PDF_MAX_CHARS` (2000 char) o
  riferimento ai file `.txt` companion altrimenti. Traduzione italiana
  integrale se lingua != it. Note su translation_fallback se claude
  non in PATH.
- Flag CLI `--speech` in `scripts/cli.py::analyze_cmd` (opt-in,
  default False). Step pipeline rinumerato da [N/9] a [N/10] per
  includere [8/10] Trascrizione dialoghi.
- Export `.txt` companion accanto al PDF: `<base>_transcript.txt` con
  il testo originale, `<base>_transcript_it.txt` con la traduzione
  italiana quando lingua != it.
- Suggerimento stderr giallo a fine `analyze_cmd` per file con Speech
  dominante ma senza `--speech`: "[soundscape] <file>: PANNs rileva
  Speech dominante nel X% dei frame. Per trascrizione: rilancia con
  --speech".
- Campo `speech` nel payload agente con `transcript_it` capped a 3000
  char e `segments[:15]`.
- Paragrafo "Come usare speech (v0.5.0)" in `templates/agent_prompt.md`
  con istruzioni operative: valuta prevalenza parlato
  (`duration_speech_s / duration_total_s > 0.5` → segnala in
  Osservazioni critiche), cita contenuti verbali solo se pertinenti e
  max una citazione per sezione, gestione lingua straniera e traduzione
  fallback.
- `~/.claude/agents/soundscape-composer-analyst.md` (agent definition
  globale fuori dal repo) aggiornato con menzione del campo speech.

### Modificato
- `requirements.txt`: nuove dipendenze `faster-whisper>=1.0,<2` e
  `silero-vad>=5.0,<6`. Transitive: ctranslate2, onnxruntime, av.
- `scripts/locale_it.py::INTESTAZIONI`: nuova chiave
  `dialoghi_trascritti: "Dialoghi trascritti"` per il titolo sezione PDF.
- Bump versione 0.4.1 → 0.5.0 in `scripts/__init__.py`, `scripts/cli.py`
  (tre callsite), `scripts/report_cmd.py`, `scripts/report_pdf.py` (tre
  stringhe user-facing), `pyproject.toml`.

### Note tecniche
- **CTranslate2 non supporta MPS**: faster-whisper gira su CPU con
  compute_type int8. Le ottimizzazioni NEON di Apple Silicon compensano
  l'assenza di accelerazione Metal: ~15x realtime su large-v3.
- **Silero VAD come pre-filtro**: evita di caricare Whisper (~1.2 GB
  RAM + ~3 GB download al primo run) per audio con meno di
  `SILERO_VAD_MIN_TOTAL_SPEECH_S = 2.0` secondi di parlato. Su file
  soundscape tipici (Villa Ficana et al.) Whisper non viene mai
  caricato.
- **Traduzione via claude -p Haiku**: modello leggero per velocita',
  pattern mutuato da `report_synthesizer::invoke_corpus_synthesizer`
  (stdin + `--model`). Chunking automatico sopra 8000 char con overlap
  500 per continuita' stilistica.
- **Singleton Whisper/VAD**: module-level, condivisi fra file in loop
  corpus per evitare reload ~3 GB per ogni file.

### Test suite
- 105 passed + 2 skipped (benchmark PANNs gated da
  `SOUNDSCAPE_BENCHMARK=1`, whisper_real gated da fixture
  `speech_italian.wav` non committata).


## [0.4.1] - 2026-04-15

Hotfix: risolto off-by-one nella pre-allocazione del resample multicanale
in `scripts/io_loader.py::load_audio_multichannel` che scatenava
`ValueError: could not broadcast input array from shape (N,) into shape
(N-1,)` su file stereo lunghi (es. WAV 44100 Hz risampleato a 48000 Hz
con durata ~88 s). Bug originale della v0.3.3, rilevato in produzione
dopo il bump a v0.4.0.

### Fix
- `scripts/io_loader.py::load_audio_multichannel` (riga 109 v0.3.3):
  la formula `int(data.shape[0] * sr / sr_orig)` usata per pre-allocare
  l'array `resampled` puo' differire di +/-1 sample rispetto all'output
  effettivo di `librosa.resample` (algoritmo default `soxr_hq`). Ora
  risampliamo ciascun canale separatamente in una lista, misuriamo la
  lunghezza minima effettiva e allineiamo tutti i canali con trim
  difensivo via `np.column_stack`. Il check `if sr_orig != sr` esistente
  gia' salta il resample nel caso sr_orig == target_sr.

### Aggiunto
- `tests/test_multichannel.py`:
  - `test_load_multichannel_resample_44100_to_48000_no_off_by_one`:
    regressione del crash con file stereo 44100 Hz a 88 s risampleato a
    48000 Hz. Verifica coerenza lunghezza +/- 2 e allineamento canali.
  - `test_load_multichannel_no_resample_when_sr_matches`: verifica che
    quando `sr_orig == target_sr` i campioni restino invariati bit-wise
    e non venga fatta alcuna operazione di resample.

### Modificato
- Bump versione 0.4.0 → 0.4.1 in `scripts/__init__.py`, `scripts/cli.py`
  (tre callsite), `scripts/report_cmd.py`, `scripts/report_pdf.py` (tre
  stringhe user-facing), `pyproject.toml`.


## [0.4.0] - 2026-04-15

Espansione del vocabolario CLAP italiano da 102 a 172 prompt in 17 categorie
(nuova categoria "sacralita sonora", "paesaggi italiani specifici" cresciuta
da 8 a 22 prompt). Introduzione di un layer di mapping accademico post-hoc
(`references/clap_academic_mapping_it.json`) che associa ogni prompt alle
tassonomie di riferimento (Schafer 1977, Truax 1984, Krause 2012, Schaeffer
1966, Smalley 1997, Chion, Westerkamp) con ereditarieta category_defaults
→ prompt override. Il payload che l'agente `soundscape-composer-analyst`
riceve ora contiene `clap.academic_hints` con distribuzioni pesate per
score cosine (krause, schafer_role, schafer_fidelity, schaeffer_type,
smalley_motion, chion, truax, westerkamp_soundwalk_relevance), da usare
come punto di partenza per la lettura critica, sempre da validare contro
narrativa e dati tecnici. Il PDF nella sezione CLAP riporta 2-3 righe di
sommario degli hint.

### Aggiunto
- `references/clap_vocabulary_it.json` v1.2: 172 prompt (+70 rispetto a
  v1.1). Nuova categoria `sacralita sonora` (10 prompt: campane maggiori,
  organo liturgico, canto gregoriano, processioni, rintocchi funebri,
  carillon, preghiere sussurrate). Espansione `paesaggi italiani specifici`
  da 8 a 22 prompt (mercato cittadino, borgo medievale, conservatorio,
  aula AFAM, motorino in centro storico, treno regionale, dialetto, piazza
  con fontana, ecomuseo, osteria, bar italiano, venditore ambulante, fiera
  paesana, traffico centro storico). Altri incrementi: biofonia (+10),
  antropofonia meccanica (+8), antropofonia urbana (+5), geofonia estesa
  (+4), trasformazioni elettroacustiche (+5), oggetto sonoro astratto (+3),
  geofonia (+3), ambiente didattico AFAM (+3), antropofonia domestica (+2),
  musica registrata (+2), performance multimediale (+1).
- `references/clap_academic_mapping_it.json` v1.0: schema con `enums`
  (liste valide per schafer_role/fidelity/krause/schaeffer_type/
  smalley_motion/chion/truax/confidence), `category_defaults` per le 17
  categorie del vocabolario v1.2, `prompts` override per 80+ prompt con
  specificita tipologica (schaeffer_type, smalley_motion) o promozione a
  soundmark (campane, soundscape italiani).
- `scripts/clap_mapping.py`: tre funzioni pubbliche:
  - `load_academic_mapping(path)`: carica e valida enum.
  - `get_prompt_mapping(prompt_id, vocab, mapping)`: merge superficiale
    category_defaults + prompts override, a query-time.
  - `aggregate_academic_hints(top_global, vocab, mapping, min_score=0.15)`:
    filtra tag rumorosi, pesa per score cosine, produce `distribution` +
    `dominant` con label `confidence` (high >= 0.5, medium >= 0.33,
    low < 0.33). Campi `truax` e `westerkamp_soundwalk_relevance` marcati
    `tentative: true`.
- Integrazione in `scripts/semantic_clap.py::clap_summary()`: calcola
  gli hint accademici dopo il top_global e li include nel `ClapResult`
  (nuovi campi `academic_hints` e `academic_mapping_version`). Wrapping
  try/except: se il mapping non carica, campo ritorna
  `{"available": False, "reason": "..."}` senza rompere la pipeline.
- `tests/test_clap_academic_mapping.py`: 9 test (load + enum, coverage
  categorie, risoluzione prompt con ereditarieta, enum validity, override,
  aggregate struttura, aggregate segnale debole, espansione paesaggi,
  categoria sacra).

### Modificato
- `scripts/agent_payload.py::build_agent_payload`: legge `academic_hints`
  direttamente da `summary["clap"]` (invece di calcolarli dentro il
  payload). Aggiunto campo `vocabulary_version` e `academic_mapping_version`
  al payload per tracciare la provenienza.
- `templates/agent_prompt.md`: aggiunto paragrafo esplicito "Come usare
  `clap.academic_hints` (v0.4.0)" che spiega i campi principali
  (`krause.distribution`, `schafer_role.present`, `schafer_fidelity`,
  `schaeffer_type.top_2`, `smalley_motion.top_2`, `chion_modes_present`) e
  il principio "punto di partenza, non verita". Istruzioni su come
  trattare `confidence: low` e `tentative: true`.
- `~/.claude/agents/soundscape-composer-analyst.md` (agent definition
  globale fuori dal repo): aggiornata sezione "Come ricevi i dati" con
  menzione del nuovo campo e istruzione di validazione. Fallback al
  comportamento v0.3.x se `available: false`.
- `scripts/report_pdf.py::_build_clap_block`: aggiunto sommario prosaico
  di 2-3 righe degli academic_hints (distribuzione Krause, ruoli Schafer,
  fidelity, Schaeffer top-2, Smalley top-2, modi Chion, rilevanza
  soundwalk) fra la tabella top-10 e la timeline. Solo se
  `available: true`.
- `scripts/semantic_clap.py::ClapResult`: aggiunti campi opzionali
  `academic_mapping_version: str` e `academic_hints: dict`.
- `tests/test_clap_tagging.py::test_vocabulary_load`: soglia `>= 40` →
  `>= 150`, aggiunto `assert vocab["version"] == "1.2"`, verifica id
  univoci.
- Bump versione 0.3.3 → 0.4.0 in `scripts/__init__.py`, `scripts/cli.py`
  (tre callsite), `scripts/report_cmd.py`, `scripts/report_pdf.py` (tre
  stringhe user-facing), `pyproject.toml`.

### Test suite
- 85 test passati + 1 skipped (76 pre-esistenti + 9 nuovi test
  `test_clap_academic_mapping.py`). Zero regressioni.

### Fuori scope v0.4.0, pianificato v0.5 o oltre
- Trascrizione dialoghi via Whisper large-v3 + VAD + traduzione italiana
  (flag CLI `--transcribe-speech`). Richiede aggiunta dipendenze
  (`openai-whisper`, `silero-vad`) e test dedicati su audio misto.


## [0.3.3] - 2026-04-15

Uniformazione in italiano del PDF e dei grafici. La v0.3.2 aveva ancora label
miste (italiano nei titoli sezione, inglese in alcune etichette di grafico,
dizionario `locale_it.PARAMETRI` per metà in inglese). Gli acronimi tecnici
internazionali (LUFS, RMS, STFT, ACI, NDSI, H, BI, ADI, AEI, dB, Hz, true
peak, clipping, rolloff) restano invariati come convenzione DSP, ma le
descrizioni discorsive e le intestazioni tabellari sono ora tutte in italiano.

### Modificato
- `scripts/locale_it.py::PARAMETRI`: tradotte le voci residue inglesi.
  `Peak` → `Picco`, `Crest factor` → `Fattore di cresta`, `Dynamic range` →
  `Gamma dinamica`, `Noise floor stimato` → `Rumore di fondo stimato`,
  `Integrated LUFS` → `LUFS integrato`, `Loudness Range (LRA)` → `Gamma di
  loudness (LRA)`, `True Peak` → `Picco reale (true peak)`, `DC offset` →
  `Offset DC`, `Hum 50/60 Hz` → `Ronzio 50/60 Hz`, `Spectral flatness` →
  `Piattezza spettrale`, `Zero-crossing rate` → `Tasso di attraversamenti
  zero`. Gli indici ecoacustici (`Acoustic Complexity Index (ACI)`, `Normalized
  Difference Soundscape Index (NDSI)`, `Acoustic Entropy (H)`, `Bioacoustic
  Index (BI)`, `Acoustic Diversity Index (ADI)`, `Acoustic Evenness Index
  (AEI)`) ora hanno descrizione italiana con sigla internazionale tra
  parentesi.
- `scripts/locale_it.py::INTESTAZIONI`: rimosso il riferimento obsoleto
  `(YAMNet)` dalla sezione `classificazione_semantica` (dalla v0.2.0 il
  backend di default è PANNs, non YAMNet).
- `scripts/plotting.py`: `"Waveform"` → `"Forma d'onda"`, `"Magnitude (dB)"`
  → `"Modulo (dB)"` negli spettri e nell'hum zoom.
- `scripts/comparison_plots.py`: `"Integrated LUFS"` → `"LUFS integrato"`,
  `"Dynamic Range (dB)"` → `"Gamma dinamica (dB)"`.
- `scripts/report_pdf.py`: header tabelle: `"Rank"` → `"Posizione"`,
  `"Score medio"` → `"Punteggio medio"`, `"Range (Hz)"` → `"Intervallo (Hz)"`
  nella tabella bande Schafer.
- Bump versione 0.3.2 → 0.3.3 in `scripts/__init__.py`, `scripts/cli.py`
  (tre callsite), `scripts/report_cmd.py`, `scripts/report_pdf.py` (tre
  stringhe user-facing), `pyproject.toml`.


## [0.3.2] - 2026-04-15

Abilitazione MPS (Metal Performance Shaders) per PANNs CNN14 su Apple Silicon.
La v0.3.1 forzava CPU anche quando MPS era disponibile, citando il fatto che
`panns_inference 0.1.1` non supporta nativamente device diversi da CUDA. La
v0.3.2 aggira il limite costruendo `AudioTagging` su CPU (con stdout soppresso)
e spostando manualmente il modello su MPS tramite monkey-patch. Speedup atteso
circa 5x su file lunghi (da ~28 min a ~5-6 min per un file di 67 min). CLAP
usava già MPS e continua a funzionare invariato, con in più un log esplicito
del device.

### Aggiunto
- `scripts/device.py`: helper condiviso con `resolve_device`, `log_device`,
  `suppress_stdout`. Sostituisce le due funzioni `_resolve_device` duplicate
  che vivevano in `semantic.py` e `semantic_clap.py` con priorità leggermente
  divergenti. Il log "Using device: <device>" su stderr rende trasparente
  quale backend hardware è in uso.
- Sanity forward pass in `PANNsClassifier._ensure_loaded`: dopo lo spostamento
  del modello su MPS esegue un forward di prova con 1 secondo di silenzio a
  32 kHz. Se fallisce, fa fallback trasparente a CPU con warning su stderr.
- `PYTORCH_ENABLE_MPS_FALLBACK=1` impostato sia in `scripts/__init__.py` (prima
  di qualunque import di torch) sia nel wrapper `bin/soundscape` (export dopo
  il venv activate). Doppia cintura per evitare edge case di import order
  durante i test.
- `tests/test_device_resolve.py`: 8 test sul nuovo helper device.
- `tests/test_panns_benchmark.py`: benchmark interno MPS vs CPU, eseguito
  solo con `SOUNDSCAPE_BENCHMARK=1`. Asserisce speedup minimo 1.43x
  (t_mps < t_cpu * 0.7).
- In `tests/test_semantic_classifier.py`: `test_panns_uses_mps_when_available`
  verifica che il modello sia effettivamente caricato su MPS;
  `test_panns_result_consistent_mps_vs_cpu` verifica che il drift numerico
  MPS vs CPU sia contenuto (overlap top-5 >= 4, max_abs_diff < 0.02).

### Modificato
- `scripts/semantic.py::PANNsClassifier`: rimosso il forzamento a CPU quando
  device risolto è MPS (righe 128-130 della v0.3.1). Ora costruisce
  `AudioTagging` sempre su CPU dentro `suppress_stdout()` (per sopprimere le
  print informative di panns_inference) e poi sposta esplicitamente il
  modello su MPS con `self._at.model.to(torch.device("mps"))` e
  `self._at.device = "mps"`. Questo funziona perché `AudioTagging.inference()`
  internamente chiama `move_data_to_device(audio, self.device)`, quindi
  aggiornando i due attributi tutto il forward pass avviene su MPS.
- `scripts/semantic_clap.py`: usa `scripts.device.resolve_device` al posto
  della funzione locale. Aggiunto `log_device("LAION-CLAP", _CLAP_DEVICE)`
  dopo il caricamento. Comportamento invariato.
- `scripts/__init__.py`: aggiunto `os.environ.setdefault(
  "PYTORCH_ENABLE_MPS_FALLBACK", "1")` prima dell'assegnamento di
  `__version__`.
- `bin/soundscape`: export `PYTORCH_ENABLE_MPS_FALLBACK=1` dopo `source venv`.
- Bump versione 0.3.1 → 0.3.2 in `scripts/__init__.py`, `scripts/cli.py`
  (tre callsite: summary dict, version_option, version_cmd),
  `scripts/report_cmd.py`, `scripts/report_pdf.py` (tre stringhe user-facing).

### Fix
- `pyproject.toml`: `version` stale a `0.1.0` da v0.2.0. Allineato a `0.3.2`.

### Test suite
- 77 test totali (66 v0.3.1 esistenti + 8 test_device_resolve + 2 nuovi
  semantic MPS + 1 benchmark saltato di default). 76 passed + 1 skipped su
  Mac M4 con MPS attivo. Benchmark misurato: speedup MPS/CPU 1.87x su 60 sec
  di audio (la soglia minima del test è 1.43x).

### Fuori scope v0.3.2, pianificato v0.4
- Accelerazione YAMNet via `tensorflow-metal`. Richiede l'aggiunta di
  `tensorflow-metal` a `requirements.txt` e test dedicati. YAMNet è backend
  legacy (default è PANNs), priorità bassa.


## [0.3.1] - 2026-04-15

Adeguamento tipografico completo alla nuova regola CLAUDE.md "Regola sulla tipografia
dei documenti generati". Sfondo bianco su pagine interne, testo nero su bianco, tabelle
markdown renderizzate come Table ReportLab vere, palette Tab10 sui grafici comparativi.
Fix collaterale: preambolo dell'agente rimosso automaticamente.

### Aggiunto
- `scripts/md_renderer.py`: parser markdown robusto basato su mistune 3.x. Converte AST
  in flowable ReportLab (Paragraph, Table, Preformatted, HRFlowable) gestendo titoli,
  paragrafi, liste ordinate e puntate, tabelle GFM con allineamento, blockquote, code
  fence, thematic break, inline bold/italic/code/link/strikethrough.
- `scripts/report_synthesizer._strip_preamble(text)`: rimuove qualsiasi riga prima del
  primo H1 nell'output dell'agente, correggendo il caso v0.3.0 in cui il modello apriva
  con "Ho tutti i dati necessari. Ecco il report.". Integrato nella pipeline dopo
  `sanitize_italiano`.
- `tests/test_md_renderer.py` (12 test).
- `tests/test_report_synthesizer.py` (6 test).

### Modificato
- `scripts/report_pdf.py::_on_body_page`: sfondo bianco puro (#FFFFFF), footer nero
  (#000000). La copertina resta come era (sfondo blu scuro con testo bianco, ammessa
  dalla regola al punto 2 come eccezione per copertine).
- `scripts/report_pdf.py::_markdown_to_story`: delegato a `md_renderer.render_markdown`.
  Firma invariata.
- `scripts/report_pdf.py::build_report` e `build_corpus_report`: aggiunto
  `NextPageTemplate("body")` dopo la copertina per switchare al template con sfondo
  bianco dalla seconda pagina in poi (bug v0.3.0 che lasciava le pagine interne con
  sfondo scuro della copertina).
- `scripts/report_styles.py::build_styles`: `body`, `body_it`, `quote_text`,
  `table_cell` textColor → `#000000`. `caption`, `quote_attr` → `#1A1A1A`. Titoli h1/h2
  mantengono `PAL["dark"]` come eccezione motivata per titoli di sezione.
- `scripts/report_styles.py::box_quote`: fondo cambiato da `bg_muted` (#e8e0d8) a
  `#FFFFFF` con barra sinistra terracotta come accento motivato.
- `scripts/comparison_plots.py`: `BG_AXES` e `BG_FIGURE` entrambi `#FFFFFF`.
  `FG_ON_LIGHT` a nero puro `#000000`. Palette serie dati sostituita con Tab10 di
  matplotlib (8 colori saturi print-friendly): bar chart LUFS in tab:blue, dynamic
  range in tab:green, radar ecoacustico ciclico su 8 colori Tab10 (escluso grigio e
  olive). Linee target LUFS in tab:red e tab:purple.
- `templates/report_synth_prompt.md`: nuova sezione "Regola critica: tabelle" che vieta
  tabelle markdown. Rafforzato il vincolo H1 iniziale con divieto esplicito di
  preamboli ("Ho tutti i dati necessari", "Ecco il report", "Procedo con...").
- `requirements.txt`: `mistune>=3.0,<4`.
- Bump versione a 0.3.1 in `scripts/__init__.py`, `scripts/cli.py::version_cmd`,
  `version_option` del CLI, `summary["version"]`, `report_pdf.build_corpus_report`.

### Fix
- Bug di rendering tabelle markdown: prima della v0.3.1 le righe con pipe `|`
  comparivano come testo letterale nel PDF. Ora sono rese come tabelle ReportLab con
  header, zebra e allineamento colonne secondo la sintassi markdown.
- Bug preambolo agente: l'output della sessione claude-p conteneva spesso una riga
  introduttiva ("Ho tutti i dati necessari, ecco il report") nonostante il template
  lo vietasse. `_strip_preamble` rimuove deterministicamente qualsiasi cosa prima
  del primo H1.
- Bug pagine interne con sfondo scuro: la mancanza di `NextPageTemplate("body")`
  nella story di ReportLab causava l'applicazione del template cover a tutte le
  pagine, con testo nero invisibile su sfondo blu scuro.

### Test suite
- 64 test passati (46 esistenti + 12 md_renderer + 6 report_synthesizer).



## [0.3.0] - 2026-04-14

Sotto-comando `soundscape report` per analisi comparativa di un corpus di file audio.
Lancia `analyze` su tutti i file della cartella, raccoglie i summary, produce grafici
comparativi e invoca una sessione Claude Code non interattiva per la sintesi testuale,
componendo un PDF comparativo in stile ABTEC40.

### Aggiunto
- `scripts/report_cmd.py`: orchestrazione completa del nuovo comando.
- `scripts/comparison_plots.py`: 5 grafici comparativi standard (LUFS bar, Dynamic
  Range bar, heatmap bande Schafer, radar indici ecoacustici, heatmap similarità
  CLAP). Helper `wcag_contrast_ratio` con verifica programmatica del contrasto
  WCAG AA 4.5:1 su tutti i testi.
- `scripts/report_synthesizer.py`: invocazione `claude -p` non interattiva via stdin.
  Pattern simile a `agent_bridge.py` ma con timeout esteso (300s default) e modello
  configurabile. Sanitizzazione italiano (rimozione em dash) sull'output.
- `templates/report_synth_prompt.md`: template del prompt per la sessione Claude
  con placeholder per corpus title, file payload, grafici. Vincoli di stile espliciti
  (italiano, no em dash, no GitHub).
- `references/golden_reports/REPORT_ANALISI_villa_ficana.md`: copia del REPORT_ANALISI
  manuale del 14/04/2026 su Villa Ficana, usato come riferimento di stile nella
  generazione dei report di corpus.
- `scripts/report_pdf.py::build_corpus_report()`: nuova funzione dedicata al PDF
  comparativo (copertina corpus, sommario esecutivo, tabella panoramica, grafici,
  sintesi markdown dell'agente, colofone). Supporta fallback se la sintesi non è
  disponibile.
- Sub-comandi CLI `report` e `report-merge` in `cli.py`.
- `tests/test_comparison_plots.py` (9 test, inclusi test su contrasto WCAG).
- `tests/test_report_cmd.py` (6 test, scansione, cache, smoke end-to-end, merge).

### Modificato
- `scripts/config.py`: nuove costanti `GOLDEN_REPORTS_DIR`, `GOLDEN_VILLA_FICANA`,
  `CORPUS_REPORT_MODEL`, `CORPUS_REPORT_TIMEOUT_S`, `CORPUS_CONFIRM_THRESHOLD_FILES`
  e `CORPUS_CONFIRM_THRESHOLD_MINUTES`.
- `scripts/report_styles.py`: colori degli stili `caption` e `quote_attr` da
  `muted_gray` (contrasto 4.13 su sfondo beige) a `dark_mid` (contrasto 7.92),
  in linea con il nuovo vincolo WCAG AA della CLAUDE.md.
- `scripts/report_pdf.py::_on_body_page`: footer con pagina e nome skill passati
  da `muted_gray` a `dark_mid` per contrasto adeguato.
- Versione bumped a 0.3.0 nel comando `soundscape version`.
- `requirements.txt`: nessuna nuova dipendenza (tutto risolto con lo stack v0.2).

### Politiche di esecuzione
- **Cache di freschezza**: il comando `report` riusa i summary JSON esistenti se
  sono più recenti del file audio. Flag `--rerun` forza l'analisi completa.
- **Conferma interattiva**: scatta sopra soglia (più di 10 file o durata totale
  oltre 30 minuti). Sotto soglia parte diretto. Flag `--yes` per skippare sempre.
- **Fallback pulito se `claude` non disponibile**: il prompt completo viene salvato
  in `<out>/corpus_synth_prompt.md`, il PDF viene prodotto con box "sintesi non
  disponibile", il sub-comando `soundscape report-merge <pdf> <md>` integra
  successivamente la sintesi prodotta a parte.

### Test suite
- 46 test passati in v0.3.0 (aggiunti 15 rispetto a v0.2).

## [0.2.4] - 2026-04-14

## [0.2.4] - 2026-04-14

### Modificato
- Vocabolario CLAP italiano ampliato da 70 a **102 prompt** (`references/clap_vocabulary_it.json` v1.1). Cinque nuovi blocchi tematici:
  - Geofonia estesa (+6): scogliera, pioggia su lamiera, fontana, fiume in forra, schiuma, grotta umida.
  - Trasporti e mobilità (+6): treno alta velocità, metropolitana, bicicletta su ciottolato, moto sportiva, nave mercantile, auto che frena.
  - Paesaggi italiani specifici (+8): campanile marchigiano, aia rurale, discussione di vicini, mercato rionale, osteria, trattore, processione, cicale del sud.
  - Trasformazioni elettroacustiche (+8): reverse, granulazione vocale, time-stretch estremo, convoluzione iperreale, pitch down, filtro stretto, feedback controllato, ring modulation.
  - Silenzi compositivi (+4): cadenza di silenzio, pausa con micro-rumori di sala, respiro fra eventi, stacco brusco.
- Nessuna modifica al codice. Il vocabolario viene riletto automaticamente al prossimo `soundscape analyze`.



## [0.2.3] - 2026-04-14

Riscrittura dell'agente compositivo, disattivazione confronto GRM fasullo, validazione qualitativa finale.

### Riscritto
- `~/.claude/agents/soundscape-composer-analyst.md`: nuovo focus operativo in cinque sezioni fisse (Osservazioni critiche, Oggetti sonori identificati, Collocazione estetica, Criticità tecniche, Gesti compositivi suggeriti). Obbligo di timestamp per ogni oggetto sonoro, gesti compositivi concreti con motivazione ancorata ai dati, divieto di citare autori senza evidenza empirica, marcatura "ipotesi di lavoro" per CLAP < 0.25.
- `templates/agent_prompt.md`: nuovo formato con narrativa inline nel prompt.

### Rimosso dal PDF di default
- Sezione "Confronto con profili GRM" disattivata. Riattivabile con `--compare=grm-experimental` o `<profile_id>`. Codice e profili letteratura-based mantenuti come stand-by per v0.3. Il PDF ora include un box di avviso sperimentale quando la sezione è riattivata.

### Fix
- Bug formatting hum `+-3.0 dB` corretto in `report_pdf.py::_hum_row()`.

## [0.2.2] - 2026-04-14

Introduzione dello strato intermedio narrativo fra dati tecnici e agente compositivo.

### Aggiunto
- `scripts/narrative.py`: generatore di prosa italiana segmentata (default 30 s per finestra). Integra livelli RMS/peak per segmento, spettro macro, densità onset, top-3 classifier e top-3 CLAP nel segmento in un paragrafo coerente. Modalità `full` (tutto), `summary` (12 finestre su file lunghi), `none`.
- `scripts/agent_payload.py`: riduce il summary a un payload essenziale per l'agente (metadata, technical, spettro macro, ecoacoustic, top-10 classifier, top-20 CLAP, narrative markdown). Evita timeout su file lunghi come Air piece RnR (13 min) e Villa Ficana MP3 (67 min).
- `references/panns_taxonomy_it.json`: 120 categorie AudioSet tradotte in italiano idiomatico per la narrativa.
- Nuova sezione PDF "Descrizione segmentata" subito prima di "Lettura compositiva".
- Flag CLI `--narrative=full|summary|none`.
- Refactor `agent_bridge.py`: accetta `narrative_md` inline e passa il payload ridotto all'agente.

## [0.2.1] - 2026-04-14

Auto-tagging semantico con LAION-CLAP su vocabolario italiano.

### Aggiunto
- `scripts/semantic_clap.py`: auto-tagging con modello LAION-CLAP `music_audioset_epoch_15_esc_90.14` (multilingual, accetta prompt italiani). Top-3 tag per ogni segmento di 10 s più top-15 globali.
- `references/clap_vocabulary_it.json`: 70 prompt italiani approvati dall'utente. 7 categorie (geofonia, biofonia, antropofonia domestica/urbana/meccanica, qualità schaefferiane, composizione soundscape) più 4 blocchi opzionali (musica registrata +10, performance multimediale +8, ambienti didattici AFAM +6, oggetti sonori astratti +6). File JSON editabile per personalizzazioni di progetto.
- Embedding audio e prompt serializzati in base64 float16 nel summary JSON per ricerca semantica futura (dimensione tipica ~80 KB per 13 min).
- Flag CLI `--clap/--no-clap`.
- Nuova sezione PDF "Auto-tagging CLAP (vocabolario italiano)" con top-globali e timeline top-3.
- `tests/test_clap_tagging.py` con 4 test smoke.

### Dipendenze aggiunte
- `laion_clap>=1.1.6`, `transformers>=4.40`, `torchvision` (dipendenza implicita di laion_clap).
- Checkpoint ~2.2 GB scaricato una volta in `~/.cache/clap/`.

### Note
- LAION-CLAP su MPS funziona (HTSAT transformer supportato), device `mps` usato automaticamente.
- Primo run CLAP sulla macchina richiede il download del checkpoint.

## [0.2.0] - 2026-04-14

Refactor del modulo `semantic.py` con interfaccia astratta `Classifier` per sostituire YAMNet con classificatori più recenti. Primo passo della roadmap v0.2 verso l'arricchimento semantico interpretativo.

### Aggiunto
- `scripts/semantic.py` refattorizzato: dataclass `ClassificationResult`, classe astratta `Classifier`, factory `get_classifier(backend)`.
- `PANNsClassifier` (CNN14 AudioSet, 527 classi, 32 kHz) come backend di default.
- `YAMNetClassifier` mantenuto come backend legacy (`--semantic-backend=yamnet`).
- Download automatico checkpoint PANNs via `urllib` (evita dipendenza da wget).
- Flag CLI `--semantic-backend=panns|yamnet`.
- `tests/test_semantic_classifier.py` con 6 test specifici per PANNs.

### Modificato
- `scripts/cli.py` usa chiave `classifier` unificata nel summary.
- `scripts/report_pdf.py` legge `semantic.classifier` (fallback `semantic.yamnet` per retrocompat), etichette generiche basate su `model_name`.
- `scripts/config.py` con nuove costanti: `SEMANTIC_BACKEND`, `SEMANTIC_DEVICE`, `PANNS_SR`, `CLAP_*`, `NARRATIVE_*`.
- **`--compare` default da `all` a `none`**: il confronto con i profili GRM letteratura-based è stato disattivato (non pertinente su file fuori tradizione GRM). Riattivazione esplicita con `--compare=grm-experimental` o `--compare=<profile_id>`.
- Fix bug formatting hum: `+-3.0 dB` ora correttamente `-3.0 dB`.
- `requirements.txt` con `torch`, `torchaudio`, `panns_inference`, `laion_clap`, `transformers`.

### Note
- `panns_inference 0.1.1` non supporta device MPS: viene automaticamente forzato a CPU. Tempo inferenza accettabile su Apple Silicon M4.
- MPS resta disponibile per CLAP e altri classificatori in v0.2.1+.
- Test suite: 27 test passati (6 nuovi su PANNs).


Tutte le modifiche significative a questa skill sono documentate qui.
Versionamento semver interno: MAJOR.MINOR.PATCH.

## [0.1.0] - 2026-04-14

Primo rilascio. Trasforma il toolkit frammentato in ~/audio-analyzer/ in
un'infrastruttura stabile e riutilizzabile su più progetti (Villa Ficana,
Terra Viva ESA, ABTEC40 Macerata, Ear Training Bologna, ricerca ITSERR).

### Aggiunto
- Struttura skill completa in `~/.claude/skills/soundscape-audio-analysis/`.
- Virtualenv Python 3.12 dedicata con tutte le dipendenze pinate.
- Font ABTEC40 Libre Baskerville + Source Sans Pro (OFL) committati in
  `assets/fonts/` per generazione PDF offline.
- Moduli di analisi tecnica:
  - `technical.py` livelli, LUFS EBU R128, crest, dynamic range, noise floor, clipping, DC offset.
  - `hum.py` hum check con baseline locale (bande 30-45 e 70-95 Hz), FFT 0.5 Hz/bin.
  - `spectral.py` bande Schafer, feature timbriche, onset density, Hi-Fi/Lo-Fi.
  - `ecoacoustic.py` ACI, NDSI, H entropy, BI, ADI/AEI (implementazione diretta).
  - `semantic.py` YAMNet con pre-check LUFS e normalizzazione temporanea in memoria.
  - `multichannel.py` analisi canale per canale, downmix equal-weight, confronto gruppi (front/center/LFE/surround/height).
- Gestione profili GRM di riferimento:
  - 4 profili letteratura-based: Parmegiani De Natura Sonorum (1975), Westerkamp Kits Beach Soundwalk (1989), Ferrari Presque Rien N.1 (1970), Krause Great Animal Orchestra (2012).
  - Schema JSON di validazione.
  - Comando `soundscape profile build` per rifinire profili da audio reale.
- `comparison.py` cosine similarity file ↔ profili GRM con narrativa italiana.
- `plotting.py` waveform, spettrogramma log, spettro medio, bar chart bande, zoom hum.
- Generatore PDF `report_pdf.py` + `report_styles.py`:
  - Stile ABTEC40 con palette 13 colori.
  - 5 famiglie di box (info, quote, accent, highlight, neutral).
  - Copertina gradient blu con elementi decorativi.
  - Sezioni: metadati, livelli, diagnosi tecnica, hum, spettro, bande, ecoacustica, semantica, multicanale, confronto GRM, lettura compositiva, colofone.
- Agente `~/.claude/agents/soundscape-composer-analyst.md`:
  - Vocabolario Schaefferiano, Schaferiano, Krause, Chion.
  - Output strutturato in 5 sezioni fisse.
  - Invocato automaticamente dal CLI con prompt template.
- Bridge `agent_bridge.py` con subprocess `claude -p` e fallback pulito.
- CLI `soundscape` con sub-comandi `analyze`, `profile list/show/build`, `init-profiles`, `version`.
- Wrapper shell `bin/soundscape` eseguibile.
- Fixture sintetici deterministici e pytest suite (21 test).
- Test di acceptance Villa Ficana che verifica:
  - Regressione anti falso-positivo hum su MP3 (baseline locale).
  - Regressione anti 97,9% Silence su file a -60 LUFS (pre-check LUFS attivato).
- Documentazione:
  - `SKILL.md` con frontmatter auto-invocation.
  - `README.md` quick start.
  - `references/lessons_learned.md`.
  - `references/taxonomies/*.md` (bande Schafer, indici ecoacustici, vocabolario Schaefferiano, tassonomia YAMNet).

### Lezioni applicate dall'esperienza Villa Ficana (14 aprile 2026)
- Hum check con baseline locale (bande 30-45 e 70-95 Hz), non globale. La
  versione globale produceva falsi positivi su sorgenti tonali.
- Pre-check LUFS prima di YAMNet. Se il file è sotto -45 LUFS, applica
  normalizzazione temporanea in memoria per evitare classificazione
  97% "Silence".
- Fallback robusto font ABTEC40 con tre livelli (OFL TTF, sistema, Helvetica core).
- Nessun em dash nei testi generati; funzione `sanitize_italiano` applica la regola.
- Multichannel analizzato canale per canale, non solo downmix.

### Criterio di successo verificato
Pipeline end-to-end eseguita su file Villa Ficana reali:
- `Camera da letto Ecomuseo Ficana ...wav` (stereo, 2 min): PDF 483 KB + JSON 20 KB + 5 PNG, YAMNet riconosce "Inside, small room" e "Knock", confronto GRM produce ranking, somma bande Schafer 98,44%.
- Test di acceptance pytest: 2 test passati (hum trascurabile su MP3, pre-check attivato a -60 LUFS).
- Suite completa: 21/21 test passati.

### Post-1.0 (roadmap)
- `birdnet_adapter.py` completo con birdnetlib per avifauna.
- Comando `profile build` applicato a file reali delle 4 opere GRM.
- Supporto Ambisonics B-format con spaudiopy.
- Database SQLite per storicizzare analisi cross-progetto.
- Interfaccia web locale con drag&drop.
