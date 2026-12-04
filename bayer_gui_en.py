#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
https://www.latente.it

Bayer Channel Extractor (GUI) - Italiano / English

Estrae i canali PURI del mosaico Bayer (nessun demosaicing: ogni canale e'
formato solo dai fotositi di quel colore, quindi meta' risoluzione per lato)
e compone un'immagine RGB a 48 bit con gamma e bilanciamento del bianco.

Extracts the PURE Bayer mosaic channels (no demosaicing: each channel only
contains the photosites of that colour, so half resolution per side) and
builds a 48-bit RGB image with gamma and white balance.

Extra / Extra: "Gfull" = green channel at full resolution (G1+G2 placed at their
true photosite positions, holes at R/B sites estimated with Hamilton-Adams,
Bilinear/Malvar-He-Cutler or non-local SSD, green-only variant of Buades et al.).
It contains interpolated values: saved separately.

Dependencies / Dipendenze: rawpy, numpy, pillow, tkinterdnd2 (optional, drag&drop)
"""

import os
import queue
import struct
import subprocess
import sys
import threading
import zlib
from collections import OrderedDict

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import numpy as np
from PIL import Image, ImageTk
import rawpy

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    HAS_DND = True
except Exception:  # drag&drop non disponibile: resta il pulsante "Apri"
    HAS_DND = False

RAW_EXT = (
    "*.arw *.srf *.sr2 *.cr2 *.cr3 *.crw *.nef *.nrw *.raf *.orf *.rw2 "
    "*.raw *.dng *.pef *.srw *.3fr *.fff *.iiq *.erf *.mrw *.kdc *.dcr "
    "*.mef *.rwl"
)

# ----------------------------------------------------------------------
#  TRADUZIONI / TRANSLATIONS
# ----------------------------------------------------------------------
LANG = "it"

STR = {
    "it": {
        "title": "Bayer Channel Extractor",
        "open": "Apri RAW…",
        "gamma_h": "Gamma",
        "wb_h": "Bilanciamento del bianco (moltiplicatori)",
        "wb_camera": "Come scattata",
        "wb_neutral": "Neutro",
        "wb_auto": "Auto",
        "protect": "Preserva alte luci (no clipping)",
        "hint": "Suggerimento: clicca sull'immagine su un punto\n"
                "neutro (grigio/bianco) per bilanciare il bianco.",
        "out_h": "Cartella di output",
        "choose": "Scegli…",
        "ch_check": "Canali singoli (R, G1, G2, Gmean, B)",
        "rgb_check": "Immagine RGB 48 bit (WB + gamma)",
        "open_after": "Apri la cartella dopo il salvataggio",
        "save": "Salva",
        "drop_hint": "Trascina qui un file RAW",
        "open_hint": "Apri un file RAW",
        "start_dnd": "Trascina qui un file RAW oppure premi «Apri RAW…»",
        "start_nodnd": "Premi «Apri RAW…» (drag&drop non disponibile)",
        "reading": "Lettura di {0}…",
        "no_wb_cam": "WB della fotocamera non disponibile nel file: impostato neutro.",
        "too_dark": "Punto troppo scuro per bilanciare il bianco.",
        "dlg_open": "Apri file RAW",
        "ft_raw": "File RAW",
        "ft_all": "Tutti i file",
        "dlg_out": "Cartella di output",
        "nothing_sel": "Seleziona almeno un tipo di file da salvare.",
        "save_title": "Salva",
        "saving": "Salvataggio…",
        "writing": "Scrivo {0}…",
        "saved": "Salvati {0} file in {1}",
        "err_title": "Errore",
        "err_short": "Errore.",
        "loaded": "{0}  |  RAW {1}×{2}  |  pattern {3}  |  canali {4}×{5}: {6}",
        "no_rgb": "  |  nessuna combinazione RGB (solo canali singoli)",
        "no_wb": "  |  WB fotocamera non disponibile",
        "e_type": "Tipo di RAW non supportato (non è un mosaico singolo).",
        "e_notmosaic": "Il file non contiene un mosaico grezzo (es. DNG già demosaicato).",
        "e_notbayer": "Sensore non Bayer 2x2 (es. Fujifilm X-Trans): non supportato.",
        "e_levels": "Livelli di nero/bianco non validi nel file.",
        "gfull_check": "Gfull: verde a piena risoluzione (interpolato)",
        "fill_h": "Riempimento dei buchi del verde:",
        "fill_ha": "Hamilton-Adams (dettaglio)",
        "fill_mhc": "Bilineare / Malvar-He-Cutler (robusto)",
        "fill_ssd": "SSD non locale (lento)",
        "ssd_init": "Gfull SSD: inizializzazione…",
        "ssd_prog": "Gfull SSD: iterazione {0}/{1}…",
    },
    "en": {
        "title": "Bayer Channel Extractor",
        "open": "Open RAW…",
        "gamma_h": "Gamma",
        "wb_h": "White balance (multipliers)",
        "wb_camera": "As shot",
        "wb_neutral": "Neutral",
        "wb_auto": "Auto",
        "protect": "Preserve highlights (no clipping)",
        "hint": "Tip: click on a neutral point (grey/white)\n"
                "in the image to set the white balance.",
        "out_h": "Output folder",
        "choose": "Browse…",
        "ch_check": "Single channels (R, G1, G2, Gmean, B)",
        "rgb_check": "48-bit RGB image (WB + gamma)",
        "open_after": "Open the folder after saving",
        "save": "Save",
        "drop_hint": "Drop a RAW file here",
        "open_hint": "Open a RAW file",
        "start_dnd": "Drop a RAW file here or press “Open RAW…”",
        "start_nodnd": "Press “Open RAW…” (drag&drop not available)",
        "reading": "Reading {0}…",
        "no_wb_cam": "Camera white balance not available in the file: set to neutral.",
        "too_dark": "Point too dark to set the white balance.",
        "dlg_open": "Open RAW file",
        "ft_raw": "RAW files",
        "ft_all": "All files",
        "dlg_out": "Output folder",
        "nothing_sel": "Select at least one type of file to save.",
        "save_title": "Save",
        "saving": "Saving…",
        "writing": "Writing {0}…",
        "saved": "Saved {0} files to {1}",
        "err_title": "Error",
        "err_short": "Error.",
        "loaded": "{0}  |  RAW {1}×{2}  |  pattern {3}  |  channels {4}×{5}: {6}",
        "no_rgb": "  |  no RGB combination (single channels only)",
        "no_wb": "  |  camera white balance not available",
        "e_type": "Unsupported RAW type (not a single flat mosaic).",
        "e_notmosaic": "The file does not contain a raw mosaic (e.g. already demosaiced DNG).",
        "e_notbayer": "Not a 2x2 Bayer sensor (e.g. Fujifilm X-Trans): unsupported.",
        "e_levels": "Invalid black/white levels in the file.",
        "gfull_check": "Gfull: full-resolution green (interpolated)",
        "fill_h": "Green hole-filling method:",
        "fill_ha": "Hamilton-Adams (detail)",
        "fill_mhc": "Bilinear / Malvar-He-Cutler (robust)",
        "fill_ssd": "Non-local SSD (slow)",
        "ssd_init": "Gfull SSD: initializing…",
        "ssd_prog": "Gfull SSD: iteration {0}/{1}…",
    },
}


def tr(key, *args):
    s = STR[LANG].get(key) or STR["it"][key]
    return s.format(*args) if args else s


# ----------------------------------------------------------------------
#  CORE
# ----------------------------------------------------------------------
class RawData:
    """Canali lineari normalizzati 0..1 + metadati."""


def load_raw(path):
    with rawpy.imread(path) as raw:
        if raw.raw_type != rawpy.RawType.Flat:
            raise ValueError(tr("e_type"))

        img = raw.raw_image_visible
        pattern = raw.raw_pattern

        if img is None or img.ndim != 2:
            raise ValueError(tr("e_notmosaic"))
        if pattern is None or pattern.shape != (2, 2):
            raise ValueError(tr("e_notbayer"))

        # Colori nella finestra VISIBILE (tiene conto di eventuali margini dispari)
        colors = np.array(raw.raw_colors_visible[:2, :2])

        desc = raw.color_desc
        if isinstance(desc, bytes):
            letters = desc.decode("ascii", errors="ignore")
        else:
            letters = "".join(chr(c) for c in desc if c)

        black = np.asarray(raw.black_level_per_channel, dtype=np.float32)
        white = float(raw.white_level)
        cam = np.asarray(raw.camera_whitebalance, dtype=np.float32)

        h2 = img.shape[0] // 2
        w2 = img.shape[1] // 2
        raw_shape = img.shape

        groups = OrderedDict()
        for y in range(2):
            for x in range(2):
                idx = int(colors[y, x])
                groups.setdefault(letters[idx], []).append((y, x, idx))

        order = [l for l in "RGB" if l in groups] + [l for l in groups if l not in "RGB"]

        channels = OrderedDict()
        positions = {}
        for letter in order:
            pos = sorted(groups[letter])
            for n, (y, x, idx) in enumerate(pos):
                name = letter if len(pos) == 1 else f"{letter}{n + 1}"
                bl = float(black[idx]) if idx < black.size else 0.0
                span = white - bl
                if span <= 0:
                    raise ValueError(tr("e_levels"))
                ch = img[y:y + 2 * h2:2, x:x + 2 * w2:2].astype(np.float32)
                ch -= bl
                np.maximum(ch, 0, out=ch)
                ch /= span
                np.minimum(ch, 1, out=ch)
                channels[name] = ch
                positions[name] = (y, x)

        pattern_str = "/".join(
            "".join(letters[int(colors[y, x])] for x in range(2)) for y in range(2)
        )

    # WB "come scattata", mappata per LETTERA del colore, normalizzata a G=1
    vals = {}
    for i, v in enumerate(cam):
        if i < len(letters) and v > 0:
            vals.setdefault(letters[i], []).append(float(v))
    as_shot = None
    if all(k in vals for k in "RGB"):
        g = float(np.mean(vals["G"]))
        as_shot = (float(np.mean(vals["R"])) / g, 1.0, float(np.mean(vals["B"])) / g)

    d = RawData()
    d.path = path
    d.channels = channels
    d.positions = positions
    d.as_shot = as_shot
    d.pattern = pattern_str
    d.raw_shape = raw_shape
    d.composite_ok = (
        "R" in channels and "B" in channels and any(k[0] == "G" for k in channels)
    )
    return d


def _reduce(a, f):
    if f == 1:
        return a
    h = a.shape[0] // f * f
    w = a.shape[1] // f * f
    return a[:h, :w].reshape(h // f, f, w // f, f).mean(axis=(1, 3), dtype=np.float32)


def build_preview(d, max_side=1400):
    ch = d.channels
    first = next(iter(ch.values()))
    f = max(1, -(-max(first.shape) // max_side))
    if d.composite_ok:
        r = _reduce(ch["R"], f)
        b = _reduce(ch["B"], f)
        gs = [_reduce(v, f) for k, v in ch.items() if k[0] == "G"]
        g = sum(gs) / len(gs)
    else:
        r = g = b = _reduce(first, f)
    return (r.astype(np.float32, copy=False),
            g.astype(np.float32, copy=False),
            b.astype(np.float32, copy=False))


def green_mean(channels):
    gs = [v for k, v in channels.items() if k[0] == "G"]
    if len(gs) == 1:
        return gs[0]
    return sum(gs) / len(gs)


def _fill_green_holes(cfa, gmask, pos, wbm, method, band=256, inplace=False):
    """Stima il verde ai siti R/B del mosaico `cfa` (i campioni G misurati restano
    invariati). method: "ha" (Hamilton-Adams) o "mhc" (Malvar-He-Cutler).
    R e B sono scalati con wbm solo per la stima (stessa scala del verde)."""
    H, W = cfa.shape
    cs = cfa.copy()
    ry, rx = pos["R"]
    by, bx = pos["B"]
    cs[ry::2, rx::2] *= np.float32(wbm[0])
    cs[by::2, bx::2] *= np.float32(wbm[2])
    # reflect di 2 pixel: conserva la parita' del pattern CFA ai bordi
    P = np.pad(cs, 2, mode="reflect")
    del cs
    out = cfa if inplace else cfa.copy()

    for a in range(0, H, band):
        b = min(a + band, H)
        c = P[a + 2:b + 2, 2:-2]
        n1, s1 = P[a + 1:b + 1, 2:-2], P[a + 3:b + 3, 2:-2]
        w1, e1 = P[a + 2:b + 2, 1:-3], P[a + 2:b + 2, 3:-1]
        n2, s2 = P[a:b, 2:-2], P[a + 4:b + 4, 2:-2]
        w2_, e2 = P[a + 2:b + 2, 0:-4], P[a + 2:b + 2, 4:]
        if method == "ha":
            lap_h = 2 * c - w2_ - e2
            lap_v = 2 * c - n2 - s2
            dh = np.abs(w1 - e1) + np.abs(lap_h)
            dv = np.abs(n1 - s1) + np.abs(lap_v)
            gh = (w1 + e1) * 0.5 + lap_h * 0.25
            gv = (n1 + s1) * 0.5 + lap_v * 0.25
            gb = (n1 + s1 + w1 + e1) * 0.25 + (4 * c - n2 - s2 - w2_ - e2) * 0.125
            g = np.where(dh < dv, gh, np.where(dv < dh, gv, gb))
        else:
            g = (4 * c + 2 * (n1 + s1 + w1 + e1) - n2 - s2 - w2_ - e2) * 0.125
        np.clip(g, 0.0, 1.0, out=g)
        np.copyto(out[a:b], g.astype(np.float32, copy=False), where=~gmask[a:b])
    return out


# ---- SSD (Buades, Coll, Morel, Sbert) -- variante "solo verde" -------------
SSD_H = (16.0, 4.0, 1.0)      # h dell'articolo, scala 0..255 (da grossolano a fine)
_SSD_PAD = 8                  # 7 (finestra di ricerca 15x15) + 1 (patch 3x3)


def _reflect_fill(a, p):
    """Riempie in place il bordo di p pixel (reflect, come np.pad) di un array
    gia' contenente l'interno; funziona su (H+2p, W+2p) o (C, H+2p, W+2p)."""
    a[..., :p, p:-p] = a[..., 2 * p:p:-1, p:-p]
    a[..., -p:, p:-p] = a[..., -p - 2:-2 * p - 2:-1, p:-p]
    a[..., :, :p] = a[..., :, 2 * p:p:-1]
    a[..., :, -p:] = a[..., :, -p - 2:-2 * p - 2:-1]


def _rebuild_rb(uP, eP, pos, band):
    """R e B completi dal verde corrente: interpolazione bilineare delle
    differenze R-G e B-G (Cok), campioni misurati rimessi al loro posto."""
    p = _SSD_PAD
    H, W = uP.shape[1] - 2 * p, uP.shape[2] - 2 * p
    xx = (np.arange(-1, W + 1) & 1)[None, :]
    for a in range(0, H, band):
        b = min(a + band, H)
        yy = (np.arange(a - 1, b + 1) & 1)[:, None]
        Gp = uP[1, a + p - 1:b + p + 1, p - 1:W + p + 1]
        C = eP[a + p - 1:b + p + 1, p - 1:W + p + 1]
        for ch, (sy, sx) in ((0, pos["R"]), (2, pos["B"])):
            m = (yy == sy) & (xx == sx)
            Dm = np.where(m, C - Gp, np.float32(0))
            core = (4 * Dm[1:-1, 1:-1]
                    + 2 * (Dm[:-2, 1:-1] + Dm[2:, 1:-1] + Dm[1:-1, :-2] + Dm[1:-1, 2:])
                    + (Dm[:-2, :-2] + Dm[:-2, 2:] + Dm[2:, :-2] + Dm[2:, 2:])) * 0.25
            dst = uP[ch, a + p:b + p, p:W + p]
            np.add(Gp[1:-1, 1:-1], core, out=dst)
            np.copyto(dst, C[1:-1, 1:-1], where=m[1:-1, 1:-1])


def _nlh_green(uP, eP, gnew, offs, hn, gpar, band):
    """Passo NLh dell'articolo, solo canale verde: ai siti R/B, media pesata dei
    campioni verdi MISURATI nella finestra 15x15; peso = exp(-d^2/h^2) con d^2
    distanza tra patch 3x3 a 3 canali nell'immagine corrente uP.
    Dove tutti i pesi sono nulli resta la stima precedente."""
    p = _SSD_PAD
    H, W = gnew.shape
    inv = np.float32(1.0 / (hn * hn))
    nb = band + 2
    buf = np.empty((3, nb, W + 2), np.float32)
    Dm = np.empty((nb, W + 2), np.float32)
    Dh = np.empty((nb, W), np.float32)
    S = np.empty((band, W), np.float32)
    T = np.empty((band, W), np.float32)
    num = np.empty((band, W), np.float32)
    den = np.empty((band, W), np.float32)
    x = np.arange(W)[None, :]
    with np.errstate(all="ignore"):
        for a in range(0, H, band):
            b = min(a + band, H)
            n = b - a
            bf, D1, Dh1 = buf[:, :n + 2], Dm[:n + 2], Dh[:n + 2]
            S1, T1, nu, de = S[:n], T[:n], num[:n], den[:n]
            nu.fill(0)
            de.fill(0)
            A = uP[:, a + p - 1:b + p + 1, p - 1:W + p + 1]
            for dy, dx in offs:
                Bq = uP[:, a + p - 1 + dy:b + p + 1 + dy, p - 1 + dx:W + p + 1 + dx]
                np.subtract(A, Bq, out=bf)
                np.multiply(bf, bf, out=bf)
                np.add(bf[0], bf[1], out=D1)
                np.add(D1, bf[2], out=D1)
                np.add(D1[:, :-2], D1[:, 1:-1], out=Dh1)
                np.add(Dh1, D1[:, 2:], out=Dh1)
                np.add(Dh1[:-2], Dh1[1:-1], out=S1)
                np.add(S1, Dh1[2:], out=S1)
                np.multiply(S1, -inv, out=S1)
                np.exp(S1, out=S1)
                np.multiply(S1, eP[a + p + dy:b + p + dy, p + dx:W + p + dx], out=T1)
                nu += T1
                de += S1
            holes = ((np.arange(a, b)[:, None] + x) & 1) != gpar
            ok = holes & (de > 1e-12)
            np.divide(nu, de, out=T1, where=ok)
            np.copyto(gnew[a:b], T1, where=ok)


def _chroma_reg(uP, eP, pos, gpar, band):
    """Regolarizzazione cromatica (CR): YUV, mediana 3x3 su U e V, ritorno a RGB,
    campioni CFA originali rimessi dove noti."""
    p = _SSD_PAD
    H, W = uP.shape[1] - 2 * p, uP.shape[2] - 2 * p
    ar, ag, ab = np.float32(0.299), np.float32(0.587), np.float32(0.114)
    R = uP[0, p:-p, p:-p]
    G = uP[1, p:-p, p:-p]
    B = uP[2, p:-p, p:-p]
    U = np.empty((H, W), np.float32)
    V = np.empty((H, W), np.float32)
    for a in range(0, H, band):
        b = min(a + band, H)
        Yb = ar * R[a:b] + ag * G[a:b] + ab * B[a:b]
        U[a:b] = R[a:b] - Yb
        V[a:b] = B[a:b] - Yb
    (ry, rx), (by, bx) = pos["R"], pos["B"]
    x = np.arange(W)[None, :]
    for a in range(0, H, band):
        b = min(a + band, H)
        n = b - a
        idx = np.clip(np.arange(a - 1, b + 1), 0, H - 1)
        med = []
        for M in (U, V):
            Mb = np.pad(M[idx], ((0, 0), (1, 1)), mode="edge")
            st = np.stack([Mb[i:i + n, j:j + W] for i in range(3) for j in range(3)])
            med.append(np.median(st, axis=0).astype(np.float32))
        Yb = ar * R[a:b] + ag * G[a:b] + ab * B[a:b]
        r2 = Yb + med[0]
        b2 = Yb + med[1]
        g2 = (Yb - ar * r2 - ab * b2) / ag
        Cb = eP[a + p:b + p, p:W + p]
        yy = np.arange(a, b)[:, None]
        np.copyto(r2, Cb, where=((yy & 1) == ry) & ((x & 1) == rx))
        np.copyto(b2, Cb, where=((yy & 1) == by) & ((x & 1) == bx))
        np.copyto(g2, Cb, where=((yy + x) & 1) == gpar)
        R[a:b] = r2
        G[a:b] = g2
        B[a:b] = b2


def _green_ssd(d, cfa, gmask, wbm, progress=None, band=16, gam=2.2):
    """Gfull con Self-Similarity Driven demosaicking (variante solo verde):
    HA iniziale -> per h in SSD_H: NLh sul verde, R/B ricostruiti dal nuovo
    verde, regolarizzazione cromatica. Lavora nel dominio "codificato" (gamma),
    con R/B scalati col WB, come le immagini 8 bit dell'articolo."""
    p = _SSD_PAD
    H, W = cfa.shape
    pos = d.positions
    gy, gx = next(v for k, v in pos.items() if k[0] == "G")
    gpar = (gy + gx) & 1
    if progress:
        progress(0, len(SSD_H))

    enc = cfa.copy()
    enc[pos["R"][0]::2, pos["R"][1]::2] *= np.float32(wbm[0])
    enc[pos["B"][0]::2, pos["B"][1]::2] *= np.float32(wbm[2])
    np.maximum(enc, 0.0, out=enc)
    np.power(enc, np.float32(1.0 / gam), out=enc)
    g0 = _fill_green_holes(enc, gmask, pos, (1.0, 1.0, 1.0), "ha")
    eP = np.pad(enc, p, mode="reflect")
    del enc

    uP = np.zeros((3, H + 2 * p, W + 2 * p), dtype=np.float32)
    uP[1, p:-p, p:-p] = g0
    del g0
    _reflect_fill(uP[1], p)
    _rebuild_rb(uP, eP, pos, band)
    _reflect_fill(uP, p)

    offs = [(dy, dx) for dy in range(-7, 8) for dx in range(-7, 8) if (dy + dx) & 1]
    for it, h in enumerate(SSD_H):
        if progress:
            progress(it + 1, len(SSD_H))
        gnew = uP[1, p:-p, p:-p].copy()
        _nlh_green(uP, eP, gnew, offs, h / 255.0, gpar, band)
        uP[1, p:-p, p:-p] = gnew
        del gnew
        _reflect_fill(uP[1], p)
        _rebuild_rb(uP, eP, pos, band)
        _chroma_reg(uP, eP, pos, gpar, band)
        _reflect_fill(uP, p)

    out = np.maximum(uP[1, p:-p, p:-p], 0.0)
    np.power(out, np.float32(gam), out=out)
    np.clip(out, 0.0, 1.0, out=out)
    np.copyto(out, cfa, where=gmask)       # campioni misurati: identici
    return out


def green_fullres(d, method="ha", band=256, progress=None):
    """Verde a piena risoluzione (H x W del mosaico).

    I campioni G1/G2 misurati restano INVARIATI nella loro posizione reale; i
    "buchi" (siti R e B) vengono stimati con:
      method="ha"  : Hamilton-Adams (interpolazione direzionale + correzione
                     Laplaciana del canale R/B)
      method="mhc" : Malvar-He-Cutler (filtro lineare 5x5, non direzionale)
      method="ssd" : Self-Similarity Driven (Buades et al.), variante solo verde:
                     iniziale HA, poi media non locale dei verdi misurati
                     (lento). progress(i, n) opzionale, i=0 = inizializzazione.
    R e B sono scalati col WB "come scattata" (se disponibile) per la stima.
    Ritorna None se il sensore non ha esattamente due verdi piu' R e B.
    """
    ch = d.channels
    if (sum(1 for k in ch if k[0] == "G") != 2) or "R" not in ch or "B" not in ch:
        return None
    h2, w2 = ch["R"].shape
    H, W = 2 * h2, 2 * w2

    cfa = np.zeros((H, W), dtype=np.float32)
    gmask = np.zeros((H, W), dtype=bool)
    for name, (y, x) in d.positions.items():
        cfa[y::2, x::2] = ch[name]
        if name[0] == "G":
            gmask[y::2, x::2] = True

    wbm = d.as_shot if d.as_shot else (1.0, 1.0, 1.0)
    if method == "ssd":
        return _green_ssd(d, cfa, gmask, wbm, progress)
    return _fill_green_holes(cfa, gmask, d.positions, wbm, method, band, inplace=True)


def compose(r, g, b, wb, gamma, protect):
    """RGB float32 0..1 con WB e gamma. protect=True: scala per il moltiplicatore
    massimo (nessun clipping, esposizione deterministica)."""
    m = np.asarray(wb, dtype=np.float32)
    if protect:
        m = m / float(m.max())
    rgb = np.empty(r.shape + (3,), dtype=np.float32)
    np.multiply(r, m[0], out=rgb[..., 0])
    np.multiply(g, m[1], out=rgb[..., 1])
    np.multiply(b, m[2], out=rgb[..., 2])
    np.clip(rgb, 0.0, 1.0, out=rgb)
    np.power(rgb, 1.0 / gamma, out=rgb)
    return rgb


def to_u16(a):
    a = a * np.float32(65535.0)
    np.rint(a, out=a)
    return a.astype(np.uint16)


def encode_gray16(a, gamma):
    out = np.clip(a, 0.0, 1.0)
    np.power(out, 1.0 / gamma, out=out)
    return to_u16(out)


def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png16(path, arr):
    """PNG a 16 bit (grigio o RGB) senza dipendenze esterne."""
    arr = np.ascontiguousarray(arr, dtype=np.uint16)
    if arr.ndim == 2:
        h, w = arr.shape
        ch, ctype = 1, 0
    else:
        h, w, ch = arr.shape
        ctype = 2
    be = arr.astype(">u2").reshape(h, w * ch).view(np.uint8)
    raw = np.zeros((h, 1 + w * ch * 2), dtype=np.uint8)  # 1 byte filtro (0) per riga
    raw[:, 1:] = be
    comp = zlib.compress(raw.reshape(-1).data, 4)
    with open(path, "wb") as fp:
        fp.write(b"\x89PNG\r\n\x1a\n")
        fp.write(_chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 16, ctype, 0, 0, 0)))
        fp.write(_chunk(b"IDAT", comp))
        fp.write(_chunk(b"IEND", b""))


def open_folder(path):
    """Apre la cartella nel file manager del sistema."""
    try:
        if sys.platform == "win32":
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
    except Exception:
        pass


# ----------------------------------------------------------------------
#  GUI
# ----------------------------------------------------------------------
class App:
    def __init__(self, root):
        self.root = root
        root.geometry("1100x720")
        root.minsize(820, 560)

        self.q = queue.Queue()
        self.data = None
        self.prev = None
        self.photo = None
        self.disp = None
        self.out_user = False
        self.busy = False
        self._after = None
        self._i18n = []          # (widget, chiave, opzione) per il cambio lingua
        self._say_last = ("start_dnd" if HAS_DND else "start_nodnd", ())

        self.gamma = tk.DoubleVar(value=2.2)
        self.wr = tk.DoubleVar(value=1.0)
        self.wg = tk.DoubleVar(value=1.0)
        self.wb_ = tk.DoubleVar(value=1.0)
        self.protect = tk.BooleanVar(value=True)
        self.save_ch = tk.BooleanVar(value=True)
        self.save_rgb = tk.BooleanVar(value=True)
        self.open_after = tk.BooleanVar(value=True)
        self.save_gfull = tk.BooleanVar(value=True)
        self.fill_idx = 0        # 0 = Hamilton-Adams (default), 1 = Bilineare/Malvar, 2 = SSD
        self.outdir = tk.StringVar()
        self.status = tk.StringVar()
        self.lang_var = tk.StringVar(value="Italiano")

        self._build()
        self._refresh_texts()
        self.root.after(100, self._poll)

    # ---------------- traduzioni ----------------
    def _t(self, widget, key, opt="text"):
        self._i18n.append((widget, key, opt))
        return widget

    def _refresh_texts(self):
        self.root.title(tr("title"))
        for w, key, opt in self._i18n:
            w.configure(**{opt: tr(key)})
        self.cb_fill.configure(values=[tr("fill_ha"), tr("fill_mhc"), tr("fill_ssd")])
        self.cb_fill.current(self.fill_idx)
        self._refresh_status()
        self._schedule()

    def _on_fill(self, _e=None):
        self.fill_idx = self.cb_fill.current()

    def _on_lang(self, _e=None):
        global LANG
        LANG = "en" if self.lang_var.get() == "English" else "it"
        self._refresh_texts()

    def _say(self, key, *args):
        self._say_last = (key, args)
        self._refresh_status()

    def _refresh_status(self):
        key, args = self._say_last
        if key == "__loaded__" and self.data is not None:
            self.status.set(self._loaded_msg())
        else:
            self.status.set(tr(key, *args) if key != "__loaded__" else "")

    def _loaded_msg(self):
        d = self.data
        h, w = d.raw_shape
        first = next(iter(d.channels.values()))
        msg = tr("loaded", os.path.basename(d.path), w, h, d.pattern,
                 first.shape[1], first.shape[0], ", ".join(d.channels))
        if not d.composite_ok:
            msg += tr("no_rgb")
        elif not d.as_shot:
            msg += tr("no_wb")
        return msg

    # ---------------- UI ----------------
    def _build(self):
        r = self.root
        r.columnconfigure(0, weight=1)
        r.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(r, bg="#202020", highlightthickness=0,
                                cursor="crosshair")
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.canvas.bind("<Configure>", lambda e: self._schedule())
        self.canvas.bind("<Button-1>", self._on_click)

        p = ttk.Frame(r, padding=10)
        p.grid(row=0, column=1, sticky="ns")

        top = ttk.Frame(p)
        top.pack(fill="x")
        self._t(ttk.Button(top, command=self._open_dialog), "open").pack(
            side="left", expand=True, fill="x")
        cb = ttk.Combobox(top, textvariable=self.lang_var, state="readonly",
                          values=["Italiano", "English"], width=9)
        cb.pack(side="left", padx=(6, 0))
        cb.bind("<<ComboboxSelected>>", self._on_lang)

        ttk.Separator(p).pack(fill="x", pady=8)
        self._t(ttk.Label(p, font=("", 10, "bold")), "gamma_h").pack(anchor="w")
        self._slider(p, "Gamma", self.gamma, 0.5, 3.5)

        ttk.Separator(p).pack(fill="x", pady=8)
        self._t(ttk.Label(p, font=("", 10, "bold")), "wb_h").pack(anchor="w")
        self._slider(p, "R", self.wr, 0.1, 6.0)
        self._slider(p, "G", self.wg, 0.1, 6.0)
        self._slider(p, "B", self.wb_, 0.1, 6.0)

        bf = ttk.Frame(p)
        bf.pack(fill="x", pady=4)
        self._t(ttk.Button(bf, command=self._wb_camera), "wb_camera").pack(
            side="left", expand=True, fill="x")
        self._t(ttk.Button(bf, command=lambda: self._set_wb((1, 1, 1))), "wb_neutral").pack(
            side="left", expand=True, fill="x")
        self._t(ttk.Button(bf, command=self._wb_auto), "wb_auto").pack(
            side="left", expand=True, fill="x")

        self._t(ttk.Checkbutton(p, variable=self.protect, command=self._schedule),
                "protect").pack(anchor="w", pady=2)
        self._t(ttk.Label(p, foreground="#666"), "hint").pack(anchor="w", pady=(2, 0))

        ttk.Separator(p).pack(fill="x", pady=8)
        self._t(ttk.Label(p, font=("", 10, "bold")), "out_h").pack(anchor="w")
        of = ttk.Frame(p)
        of.pack(fill="x", pady=2)
        ttk.Entry(of, textvariable=self.outdir, width=26).pack(side="left", fill="x", expand=True)
        self._t(ttk.Button(of, command=self._choose_out), "choose").pack(
            side="left", padx=(4, 0))

        self._t(ttk.Checkbutton(p, variable=self.save_ch), "ch_check").pack(anchor="w", pady=(6, 0))
        self._t(ttk.Checkbutton(p, variable=self.save_rgb), "rgb_check").pack(anchor="w")
        self._t(ttk.Checkbutton(p, variable=self.save_gfull), "gfull_check").pack(anchor="w")
        self._t(ttk.Label(p), "fill_h").pack(anchor="w", padx=(20, 0))
        self.cb_fill = ttk.Combobox(p, state="readonly", width=30)
        self.cb_fill.pack(fill="x", padx=(20, 0), pady=(0, 2))
        self.cb_fill.bind("<<ComboboxSelected>>", self._on_fill)
        self._t(ttk.Checkbutton(p, variable=self.open_after), "open_after").pack(anchor="w")

        self.btn_save = ttk.Button(p, command=self._save, state="disabled")
        self._t(self.btn_save, "save").pack(fill="x", pady=(10, 4))
        self.progress = ttk.Progressbar(p, mode="indeterminate")
        self.progress.pack(fill="x")

        sb = ttk.Label(r, textvariable=self.status, anchor="w", padding=(8, 3), relief="sunken")
        sb.grid(row=1, column=0, columnspan=2, sticky="ew")

    def _slider(self, parent, text, var, lo, hi):
        f = ttk.Frame(parent)
        f.pack(fill="x", pady=2)
        ttk.Label(f, text=text, width=6).pack(side="left")
        val = tk.StringVar(value=f"{var.get():.2f}")
        ttk.Label(f, textvariable=val, width=5, anchor="e").pack(side="right")
        ttk.Scale(f, from_=lo, to=hi, variable=var, orient="horizontal",
                  length=170).pack(side="left", fill="x", expand=True, padx=4)

        def upd(*_):
            val.set(f"{var.get():.2f}")
            self._schedule()
        var.trace_add("write", upd)

    def enable_dnd(self):
        def reg(w):
            try:
                w.drop_target_register(DND_FILES)
                w.dnd_bind("<<Drop>>", self._on_drop)
            except Exception:
                pass
            for c in w.winfo_children():
                reg(c)
        reg(self.root)

    # ---------------- parametri ----------------
    def _wb(self):
        return (self.wr.get(), self.wg.get(), self.wb_.get())

    def _gamma(self):
        return max(0.1, float(self.gamma.get()))

    def _set_wb(self, wb):
        lo, hi = 0.1, 6.0
        self.wr.set(float(np.clip(wb[0], lo, hi)))
        self.wg.set(float(np.clip(wb[1], lo, hi)))
        self.wb_.set(float(np.clip(wb[2], lo, hi)))

    def _wb_camera(self):
        if self.data is not None and self.data.as_shot:
            self._set_wb(self.data.as_shot)
        else:
            self._set_wb((1, 1, 1))
            self._say("no_wb_cam")

    def _wb_auto(self):
        if self.prev is None or not self.data.composite_ok:
            return
        r, g, b = (float(a.mean()) for a in self.prev)
        if min(r, g, b) > 1e-6:
            self._set_wb((g / r, 1.0, g / b))

    def _on_click(self, ev):
        if self.prev is None or not self.data.composite_ok or self.disp is None:
            return
        x0, y0, dw, dh = self.disp
        if not (x0 <= ev.x < x0 + dw and y0 <= ev.y < y0 + dh):
            return
        r, g, b = self.prev
        h, w = r.shape
        px = min(w - 1, int((ev.x - x0) / dw * w))
        py = min(h - 1, int((ev.y - y0) / dh * h))
        sl = (slice(max(0, py - 2), py + 3), slice(max(0, px - 2), px + 3))
        mr, mg, mb = (float(a[sl].mean()) for a in (r, g, b))
        if min(mr, mg, mb) <= 1e-5:
            self._say("too_dark")
            return
        self._set_wb((mg / mr, 1.0, mg / mb))

    # ---------------- file ----------------
    def _open_dialog(self):
        p = filedialog.askopenfilename(
            title=tr("dlg_open"),
            filetypes=[(tr("ft_raw"), RAW_EXT), (tr("ft_all"), "*.*")])
        if p:
            self.load(p)

    def _on_drop(self, ev):
        files = self.root.tk.splitlist(ev.data)
        if files:
            self.load(files[0])

    def _choose_out(self):
        d = filedialog.askdirectory(title=tr("dlg_out"),
                                    initialdir=self.outdir.get() or None)
        if d:
            self.outdir.set(d)
            self.out_user = True

    def load(self, path):
        if self.busy:
            return
        self._busy(True, "reading", os.path.basename(path))
        threading.Thread(target=self._load_worker, args=(path,), daemon=True).start()

    def _load_worker(self, path):
        try:
            d = load_raw(path)
            d.preview = build_preview(d)
            self.q.put(("loaded", d))
        except Exception as e:
            self.q.put(("error", f"{type(e).__name__}: {e}"))

    def _save(self):
        if self.data is None or self.busy:
            return
        out = self.outdir.get().strip()
        if not out:
            self._choose_out()
            out = self.outdir.get().strip()
            if not out:
                return
        want_rgb = self.save_rgb.get() and self.data.composite_ok
        want_gfull = self.save_gfull.get() and self.data.composite_ok
        if not (self.save_ch.get() or want_rgb or want_gfull):
            messagebox.showinfo(tr("save_title"), tr("nothing_sel"))
            return
        params = dict(out=out, gamma=self._gamma(), wb=self._wb(),
                      protect=self.protect.get(), ch=self.save_ch.get(), rgb=want_rgb,
                      gfull=want_gfull, fill=("ha", "mhc", "ssd")[self.fill_idx],
                      open=self.open_after.get())
        self._busy(True, "saving")
        threading.Thread(target=self._save_worker, args=(self.data, params),
                         daemon=True).start()

    def _save_worker(self, d, p):
        try:
            os.makedirs(p["out"], exist_ok=True)
            base = os.path.splitext(os.path.basename(d.path))[0]
            written = []

            def put(name, arr):
                path = os.path.join(p["out"], f"{base}_{name}.png")
                self.q.put(("status", ("writing", os.path.basename(path))))
                write_png16(path, arr)
                written.append(path)

            if p["ch"]:
                for name, a in d.channels.items():
                    put(name, encode_gray16(a, p["gamma"]))
                if sum(1 for k in d.channels if k[0] == "G") > 1:
                    put("Gmean", encode_gray16(green_mean(d.channels), p["gamma"]))

            if p["gfull"]:
                def _prog(i, n):
                    key = "ssd_init" if i == 0 else "ssd_prog"
                    self.q.put(("status", (key, i, n) if i else (key,)))

                gf = green_fullres(d, p["fill"], progress=_prog)
                if gf is not None:
                    put("Gfull_" + p["fill"].upper(), encode_gray16(gf, p["gamma"]))

            if p["rgb"]:
                rgb = compose(d.channels["R"], green_mean(d.channels), d.channels["B"],
                              p["wb"], p["gamma"], p["protect"])
                put("RGB48_WB", to_u16(rgb))

            self.q.put(("saved", (p["out"], len(written), p["open"])))
        except Exception as e:
            self.q.put(("error", f"{type(e).__name__}: {e}"))

    # ---------------- coda eventi ----------------
    def _poll(self):
        try:
            while True:
                kind, payload = self.q.get_nowait()
                if kind == "loaded":
                    self._on_loaded(payload)
                elif kind == "status":
                    self._say(payload[0], *payload[1:])
                elif kind == "saved":
                    out, n, do_open = payload
                    self._busy(False, "saved", n, out)
                    if do_open:
                        open_folder(out)
                elif kind == "error":
                    self._busy(False, "err_short")
                    messagebox.showerror(tr("err_title"), payload)
        except queue.Empty:
            pass
        self.root.after(100, self._poll)

    def _on_loaded(self, d):
        self.data = d
        self.prev = d.preview
        if not self.out_user:
            self.outdir.set(os.path.dirname(os.path.abspath(d.path)))
        self._set_wb(d.as_shot if d.as_shot else (1, 1, 1))
        self._busy(False, "__loaded__")
        self._schedule()

    def _busy(self, flag, key, *args):
        self.busy = flag
        self._say(key, *args)
        if flag:
            self.progress.start(12)
            self.btn_save.state(["disabled"])
        else:
            self.progress.stop()
            self.btn_save.state(["!disabled"] if self.data is not None else ["disabled"])

    # ---------------- anteprima ----------------
    def _schedule(self):
        if self._after is None:
            self._after = self.root.after(30, self._redraw)

    def _redraw(self):
        self._after = None
        c = self.canvas
        c.delete("all")
        cw, ch = c.winfo_width(), c.winfo_height()
        if self.prev is None:
            c.create_text(cw // 2, ch // 2, fill="#9a9a9a", font=("", 16), justify="center",
                          text=tr("drop_hint") if HAS_DND else tr("open_hint"))
            return
        r, g, b = self.prev
        rgb = compose(r, g, b, self._wb() if self.data.composite_ok else (1, 1, 1),
                      self._gamma(), self.protect.get())
        im = Image.fromarray((rgb * 255.0 + 0.5).astype(np.uint8))
        s = min(max(cw, 1) / im.width, max(ch, 1) / im.height, 1.0)
        dw, dh = max(1, int(im.width * s)), max(1, int(im.height * s))
        if (dw, dh) != im.size:
            im = im.resize((dw, dh), Image.BILINEAR)
        x0, y0 = (cw - dw) // 2, (ch - dh) // 2
        self.photo = ImageTk.PhotoImage(im)
        c.create_image(x0, y0, anchor="nw", image=self.photo)
        self.disp = (x0, y0, dw, dh)


def main():
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass

    root = TkinterDnD.Tk() if HAS_DND else tk.Tk()
    app = App(root)
    if HAS_DND:
        app.enable_dnd()
    if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]):
        root.after(200, lambda: app.load(sys.argv[1]))
    root.mainloop()


if __name__ == "__main__":
    main()
