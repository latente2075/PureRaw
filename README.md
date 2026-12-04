# Bayer Channel Extractor

Extract the **pure channels of a camera's Bayer mosaic** from a RAW file, with no demosaicing, and optionally build a 48-bit RGB image with white balance and gamma. Simple desktop GUI (Tkinter), English / Italiano.

By [Latente](https://www.latente.it) · [Italiano](#italiano)

<!-- Add a screenshot here: ![screenshot](docs/screenshot.png) -->

## What it does

A Bayer sensor records one colour per photosite (R, G, G, B in a 2×2 cell). Normal RAW converters interpolate the missing values. This tool does the opposite: it separates the photosites by colour and saves each channel as it was recorded.

- **Pure channels**: R, G1, G2, B, each at **half the sensor resolution per side** (a 6024×4024 sensor gives 3012×2012 channels). Saved as 16-bit grayscale PNG.
- **Gmean**: the average of G1 and G2. Note that G1 and G2 sit one photosite apart diagonally, so this average is *not* spatially aligned (it is the classic "superpixel" green).
- **48-bit RGB**: R, Gmean and B combined into a 16-bit RGB PNG, with white balance and gamma.
- **Gfull** (optional): green at **full resolution**. G1 and G2 are placed at their true photosite positions; the holes at the R and B sites are estimated. The measured green samples are never modified, but the file contains interpolated values, so it is saved separately. Three fill methods are available:

| Method | Notes |
|---|---|
| **Hamilton-Adams** (default) | Directional interpolation with a Laplacian correction from the R/B channel. Good detail at low ISO. |
| **Bilinear / Malvar-He-Cutler** | Linear 5×5 filter, no direction decisions. More stable on noisy files. |
| **SSD (non-local)** | Green-only variant of the *Self-Similarity Driven Demosaicking* by Buades, Coll, Morel and Sbert. Slow (roughly a minute per 24 MP in my tests, about 1 GB of RAM). |

In my synthetic tests (noise-free) SSD helped clearly on repeating patterns such as building facades, while Hamilton-Adams or Malvar were as good or better elsewhere. These tests are not a substitute for trying the methods on your own RAW files.

## Features

- Open a RAW with the button or by **drag & drop** (needs `tkinterdnd2`, optional).
- **White balance**: as shot, neutral, auto, or click a neutral grey/white point on the preview.
- Gamma setting and a **preserve highlights (no clipping)** option.
- Choose which files to save and the output folder.
- Language switch Italiano / English.

### Output files

For an input `IMG_0001.CR3` the tool writes, depending on your selection:

```
IMG_0001_R.png   IMG_0001_G1.png   IMG_0001_G2.png   IMG_0001_B.png
IMG_0001_Gmean.png
IMG_0001_Gfull_HA.png  (or _MHC / _SSD)
IMG_0001_RGB48_WB.png
```

### Not supported

Sensors that are not a 2×2 Bayer mosaic (for example Fujifilm X-Trans) and files that are already demosaiced (for example some DNGs). The program shows an error message in these cases. Gfull needs a sensor with R, B and two greens.

## Installation

```
pip install rawpy numpy pillow tkinterdnd2
python bayer_gui_en.py
```

`tkinterdnd2` is optional: without it the drag & drop is disabled and you use the *Open RAW…* button.

### Standalone Windows executable

```
pip install pyinstaller
pyinstaller --clean --noconfirm BayerChannels.spec
```

The result is `dist\PureRaw.exe`. The included spec uses a windowed, single-file build and explicitly collects the `rawpy`, `tkinterdnd2` and Pillow dependencies.

## Notes and credits

- RAW decoding is done with [rawpy](https://github.com/letmaik/rawpy) (LibRaw).
- SSD is implemented from the description in: A. Buades, B. Coll, J.-M. Morel, C. Sbert, *Self-similarity driven color demosaicking*, IEEE Transactions on Image Processing, 2009, and the [IPOL article](https://www.ipol.im/pub/art/2011/bcms-ssdd/). The code in this repository was written from that description and does not copy the IPOL source. The IPOL source is provided for scientific and educational use only and may be linked to patents (see its [README](https://www.ipol.im/pub/art/2011/bcms-ssdd/srcdoc/)). If you plan to redistribute software using these methods, check the legal situation yourself.
- Hamilton-Adams and Malvar-He-Cutler are classic published demosaicing methods.

## License

_To be chosen._

---

# Italiano

Estrae i **canali puri del mosaico Bayer** da un file RAW, senza demosaicing, e può comporre un'immagine RGB a 48 bit con bilanciamento del bianco e gamma. Interfaccia grafica semplice (Tkinter), in italiano e in inglese.

## Cosa fa

Un sensore Bayer registra un solo colore per fotosito (R, G, G, B in ogni cella 2×2). I normali convertitori RAW interpolano i valori mancanti. Questo strumento fa l'opposto: separa i fotositi per colore e salva ogni canale così come è stato registrato.

- **Canali puri**: R, G1, G2, B, ciascuno a **metà della risoluzione del sensore per lato** (un sensore 6024×4024 dà canali 3012×2012). Salvati come PNG grigio a 16 bit.
- **Gmean**: la media di G1 e G2. G1 e G2 sono sfalsati di un fotosito in diagonale, quindi questa media **non** è allineata spazialmente (è il classico verde "superpixel").
- **RGB a 48 bit**: R, Gmean e B combinati in un PNG RGB a 16 bit, con bilanciamento del bianco e gamma.
- **Gfull** (opzionale): verde a **piena risoluzione**. G1 e G2 sono messi nelle loro posizioni reali e i buchi sui siti R e B vengono stimati. I campioni di verde misurati non vengono mai modificati, ma il file contiene valori interpolati, per questo è salvato a parte. Tre metodi di riempimento:

| Metodo | Note |
|---|---|
| **Hamilton-Adams** (default) | Interpolazione direzionale con correzione Laplaciana dal canale R/B. Buon dettaglio a ISO bassi. |
| **Bilineare / Malvar-He-Cutler** | Filtro lineare 5×5, nessuna scelta di direzione. Più stabile su file rumorosi. |
| **SSD (non locale)** | Variante solo verde della *Self-Similarity Driven Demosaicking* di Buades, Coll, Morel e Sbert. Lento (circa un minuto per 24 MP nei miei test, circa 1 GB di RAM). |

Nei miei test sintetici (senza rumore) SSD ha aiutato nettamente sui pattern ripetuti come le facciate degli edifici, mentre Hamilton-Adams o Malvar erano pari o migliori altrove. Questi test non sostituiscono una prova sui tuoi RAW.

## Funzioni

- Apri un RAW con il pulsante o con **drag & drop** (richiede `tkinterdnd2`, opzionale).
- **Bilanciamento del bianco**: come scattata, neutro, automatico, oppure clicca un punto grigio/bianco neutro sull'anteprima.
- Impostazione della gamma e opzione **preserva alte luci (no clipping)**.
- Scelta dei file da salvare e della cartella di output.
- Cambio lingua italiano / inglese.

### File di output

Per un file `IMG_0001.CR3` vengono scritti, in base alla selezione:

```
IMG_0001_R.png   IMG_0001_G1.png   IMG_0001_G2.png   IMG_0001_B.png
IMG_0001_Gmean.png
IMG_0001_Gfull_HA.png  (oppure _MHC / _SSD)
IMG_0001_RGB48_WB.png
```

### Non supportato

Sensori che non sono un mosaico Bayer 2×2 (ad esempio Fujifilm X-Trans) e file già demosaicati (ad esempio alcuni DNG): in questi casi il programma mostra un messaggio di errore. Gfull richiede un sensore con R, B e due verdi.

## Installazione

```
pip install rawpy numpy pillow tkinterdnd2
python bayer_gui_en.py
```

`tkinterdnd2` è opzionale: senza, il drag & drop è disattivato e si usa il pulsante *Apri RAW…*.

### Eseguibile Windows autonomo

```
pip install pyinstaller
pyinstaller --clean --noconfirm BayerChannels.spec
```

Il risultato è `dist\PureRaw.exe`. Lo spec incluso usa una build a finestra singola e a file unico e raccoglie esplicitamente le dipendenze `rawpy`, `tkinterdnd2` e Pillow.

## Note e crediti

- La decodifica dei RAW usa [rawpy](https://github.com/letmaik/rawpy) (LibRaw).
- SSD è implementato dalla descrizione in: A. Buades, B. Coll, J.-M. Morel, C. Sbert, *Self-similarity driven color demosaicking*, IEEE Transactions on Image Processing, 2009, e dall'[articolo IPOL](https://www.ipol.im/pub/art/2011/bcms-ssdd/). Il codice di questo repository è scritto da quella descrizione e non copia il sorgente IPOL. Il sorgente IPOL è fornito solo per uso scientifico e didattico e può essere legato a brevetti (vedi il suo [README](https://www.ipol.im/pub/art/2011/bcms-ssdd/srcdoc/)). Se intendi ridistribuire software che usa questi metodi, verifica tu la situazione legale.
- Hamilton-Adams e Malvar-He-Cutler sono metodi di demosaicing classici e pubblicati.

## Licenza

_Da scegliere._
