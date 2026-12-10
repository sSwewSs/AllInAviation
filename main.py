from dataclasses import dataclass, asdict
import calendar
import csv
from datetime import datetime, timedelta
import json
from pathlib import Path
import shutil
import tkinter as tk
from tkinter import ttk, messagebox, filedialog


@dataclass
class Pilot:
    id: str
    name: str
    lizenz: str


@dataclass
class Flugzeug:
    kennzeichen: str
    typ: str


@dataclass
class Flug:
    datum: datetime
    kennung: str
    flugzeugtyp: str
    pilot_id: str
    passagier: str
    startzeit: datetime
    landezeit: datetime
    landungen: int
    startflugplatz: str
    zielflugplatz: str

    @property
    def dauer(self) -> timedelta:
        return self.landezeit - self.startzeit


def parse_datum(datum_str: str) -> datetime:
    return datetime.strptime(datum_str.strip(), "%Y-%m-%d")


def parse_zeitpunkt(datum_str: str, uhrzeit_str: str, naechster_tag: bool = False) -> datetime:
    dt = datetime.strptime(f"{datum_str.strip()} {uhrzeit_str.strip()}", "%Y-%m-%d %H:%M")
    if naechster_tag:
        dt += timedelta(days=1)
    return dt


def flug_erstellen(
    pilot: Pilot,
    flugzeug: Flugzeug,
    datum_str: str,
    passagier: str,
    start_str: str,
    ende_str: str,
    landungen_str: str,
    startplatz: str,
    zielplatz: str,
) -> Flug:
    datum = parse_datum(datum_str)
    start = parse_zeitpunkt(datum_str, start_str, naechster_tag=False)
    ende = parse_zeitpunkt(datum_str, ende_str, naechster_tag=False)

    # Falls über Mitternacht geflogen wird (z. B. 23:20 bis 00:40)
    if ende < start:
        ende += timedelta(days=1)

    if ende == start:
        raise ValueError("Startzeit und Landezeit dürfen nicht gleich sein.")

    landungen = int(landungen_str.strip())
    if landungen < 0:
        raise ValueError("Anzahl der Landungen darf nicht negativ sein.")

    startplatz_clean = startplatz.strip().upper()
    zielplatz_clean = zielplatz.strip().upper()
    if not startplatz_clean or not zielplatz_clean:
        raise ValueError("Startflugplatz und Zielflugplatz dürfen nicht leer sein.")

    return Flug(
        datum=datum,
        kennung=flugzeug.kennzeichen,
        flugzeugtyp=flugzeug.typ,
        pilot_id=pilot.id,
        passagier=passagier.strip() or "—",
        startzeit=start,
        landezeit=ende,
        landungen=landungen,
        startflugplatz=startplatz_clean,
        zielflugplatz=zielplatz_clean,
    )


def format_dauer(td: timedelta) -> str:
    gesamt_minuten = int(td.total_seconds() // 60)
    stunden, minuten = divmod(gesamt_minuten, 60)
    return f"{stunden:02d}:{minuten:02d} h"


class FlugbuchApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("AeroLog | Flugverwaltung")
        self.root.geometry("1360x900")
        self.root.minsize(1050, 720)

        self.dateipfad = Path(__file__).resolve().with_name("flugbuch_v2.json")
        self._bearbeitung_index: int | None = None
        self._sort_spalte = "datum"
        self._sort_aufsteigend = False
        self.suche_var = tk.StringVar()
        self.von_var = tk.StringVar()
        self.bis_var = tk.StringVar()

        self.piloten: list[Pilot] = [
            Pilot("P1", "Anna Weber", "PPL(A)"),
            Pilot("P2", "Lukas Richter", "LAPL"),
        ]
        self.flugzeuge: list[Flugzeug] = [
            Flugzeug("D-EABC", "Cessna 172 Skyhawk"),
            Flugzeug("D-KXYZ", "Robin DR400/180"),
        ]
        self.fluege: list[Flug] = []

        self._konfiguriere_stile()
        self._baue_ui()
        self._lade_daten()
        self._aktualisiere_alles()

    def _konfiguriere_stile(self) -> None:
        self.root.configure(bg="#f5f7fb")
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        style.configure(".", font=("TkDefaultFont", 10), background="#f5f7fb", foreground="#172b4d")
        style.configure("TFrame", background="#f5f7fb")
        style.configure("Card.TFrame", background="#ffffff")
        style.configure("Header.TFrame", background="#0f243e")
        style.configure("TLabel", background="#f5f7fb", foreground="#344563")
        style.configure("Card.TLabel", background="#ffffff", foreground="#344563")
        style.configure("Title.TLabel", font=("TkDefaultFont", 22, "bold"), foreground="#172b4d")
        style.configure("Subtitle.TLabel", font=("TkDefaultFont", 10), foreground="#65758b")
        style.configure("Error.TLabel", background="#ffffff", foreground="#b42318", font=("TkDefaultFont", 9, "bold"))
        style.configure("Hint.TLabel", background="#ffffff", foreground="#65758b", font=("TkDefaultFont", 8))
        style.configure("Brand.TLabel", background="#0f243e", foreground="#ffffff", font=("TkDefaultFont", 12, "bold"))
        style.configure("BrandSub.TLabel", background="#0f243e", foreground="#bfcee0", font=("TkDefaultFont", 9))
        style.configure("CardTitle.TLabel", background="#ffffff", foreground="#65758b", font=("TkDefaultFont", 9, "bold"))
        style.configure("Metric.TLabel", background="#ffffff", foreground="#172b4d", font=("TkDefaultFont", 19, "bold"))
        style.configure("Section.TLabelframe", background="#ffffff", bordercolor="#dce3ed", relief="solid")
        style.configure("Section.TLabelframe.Label", background="#ffffff", foreground="#172b4d", font=("TkDefaultFont", 10, "bold"))
        style.configure("TEntry", padding=(8, 6), fieldbackground="#ffffff", bordercolor="#c8d2df")
        style.configure("TCombobox", padding=(7, 5), fieldbackground="#ffffff", bordercolor="#c8d2df")
        style.configure("TButton", padding=(11, 7), background="#e8edf4", foreground="#172b4d", bordercolor="#d4dce7")
        style.map("TButton", background=[("active", "#dce5f0"), ("pressed", "#cbd8e8")])
        style.configure("Accent.TButton", padding=(13, 8), background="#0f6cbd", foreground="#ffffff", bordercolor="#0f6cbd", font=("TkDefaultFont", 10, "bold"))
        style.map("Accent.TButton", background=[("active", "#115ea3"), ("pressed", "#0c4a85")], foreground=[("disabled", "#dce7f3")])
        style.configure("TNotebook", background="#f5f7fb", borderwidth=0, tabmargins=(0, 0, 0, 0))
        style.configure("TNotebook.Tab", padding=(18, 10), background="#e9eef5", foreground="#52647b", font=("TkDefaultFont", 10, "bold"), borderwidth=0)
        style.map("TNotebook.Tab", background=[("selected", "#ffffff"), ("active", "#e0eaf5")], foreground=[("selected", "#0f6cbd")])
        style.configure("Treeview", background="#ffffff", fieldbackground="#ffffff", foreground="#253858", rowheight=30, bordercolor="#e5eaf1")
        style.configure("Treeview.Heading", background="#f0f3f8", foreground="#52647b", font=("TkDefaultFont", 9, "bold"), padding=(8, 9), relief="flat")
        style.map("Treeview", background=[("selected", "#d7eaff")], foreground=[("selected", "#123b63")])
        style.configure("Vertical.TScrollbar", background="#eef2f7", troughcolor="#f5f7fb", bordercolor="#f5f7fb", arrowsize=12)

    def _baue_ui(self) -> None:
        kopf = ttk.Frame(self.root, style="Header.TFrame", padding=(22, 12))
        kopf.pack(fill="x")
        ttk.Label(kopf, text="AeroLog", style="Brand.TLabel").pack(side="left", padx=(0, 10))
        ttk.Label(kopf, text="FLUGBETRIEB · VERWALTUNG", style="BrandSub.TLabel").pack(side="left")
        ttk.Label(kopf, text="DIGITALES FLUGBUCH", style="BrandSub.TLabel").pack(side="right")

        haupt = ttk.Frame(self.root, padding=(22, 16, 22, 18))
        haupt.pack(fill="both", expand=True)

        ttk.Label(haupt, text="Flugverwaltung", style="Title.TLabel").pack(anchor="w")
        ttk.Label(haupt, text="Dein Überblick über Flugbetrieb und Flugbuch.", style="Subtitle.TLabel").pack(
            anchor="w", pady=(2, 12)
        )

        kpi_zeile = ttk.Frame(haupt)
        kpi_zeile.pack(fill="x", pady=(0, 12))
        self.lbl_kpi_fluege = self._baue_kpi(kpi_zeile, "ERFASSTE FLÜGE", "0")
        self.lbl_kpi_piloten = self._baue_kpi(kpi_zeile, "PILOTEN", "0")
        self.lbl_kpi_flugzeit = self._baue_kpi(kpi_zeile, "GESAMTFLUGZEIT", "00:00 h")
        self.lbl_kpi_landungen = self._baue_kpi(kpi_zeile, "LANDUNGEN", "0")

        stamm_zeile = ttk.Frame(haupt)
        stamm_zeile.pack(fill="x", pady=(0, 10))
        stamm_frame = ttk.LabelFrame(stamm_zeile, text="Pilot hinzufügen", style="Section.TLabelframe", padding=(12, 9))
        stamm_frame.pack(side="left", fill="both", expand=True, padx=(0, 6))
        ttk.Label(stamm_frame, text="Name", style="Card.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 6), pady=(0, 4))
        self.entry_pilot_name = ttk.Entry(stamm_frame)
        self.entry_pilot_name.grid(row=1, column=0, sticky="ew", padx=(0, 8))
        ttk.Label(stamm_frame, text="Lizenz", style="Card.TLabel").grid(row=0, column=1, sticky="w", padx=(0, 6), pady=(0, 4))
        self.entry_pilot_lizenz = ttk.Entry(stamm_frame, width=12)
        self.entry_pilot_lizenz.grid(row=1, column=1, sticky="ew", padx=(0, 8))
        ttk.Button(stamm_frame, text="Pilot hinzufügen", command=self._pilot_hinzufuegen).grid(row=1, column=2, sticky="ew")
        stamm_frame.columnconfigure(0, weight=3)
        stamm_frame.columnconfigure(1, weight=1)

        fz_frame = ttk.LabelFrame(stamm_zeile, text="Flugzeug hinzufügen", style="Section.TLabelframe", padding=(12, 9))
        fz_frame.pack(side="left", fill="both", expand=True, padx=(6, 0))
        ttk.Label(fz_frame, text="Kennung", style="Card.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 6), pady=(0, 4))
        self.entry_fz_kennung = ttk.Entry(fz_frame, width=12)
        self.entry_fz_kennung.grid(row=1, column=0, sticky="ew", padx=(0, 8))
        ttk.Label(fz_frame, text="Flugzeugtyp", style="Card.TLabel").grid(row=0, column=1, sticky="w", padx=(0, 6), pady=(0, 4))
        self.entry_fz_typ = ttk.Entry(fz_frame)
        self.entry_fz_typ.grid(row=1, column=1, sticky="ew", padx=(0, 8))
        ttk.Button(fz_frame, text="Flugzeug hinzufügen", command=self._flugzeug_hinzufuegen).grid(row=1, column=2, sticky="ew")
        fz_frame.columnconfigure(0, weight=1)
        fz_frame.columnconfigure(1, weight=3)

        eingabe_frame = ttk.LabelFrame(haupt, text="Neuen Flug erfassen", style="Section.TLabelframe", padding=(12, 10))
        eingabe_frame.pack(fill="x", pady=(0, 14))

        ttk.Label(eingabe_frame, text="Datum · JJJJ-MM-TT", style="Card.TLabel").grid(row=0, column=0, sticky="w", padx=4, pady=(0, 4))
        ttk.Label(eingabe_frame, text="Kennung / Flugzeug", style="Card.TLabel").grid(row=0, column=1, sticky="w", padx=4, pady=(0, 4))
        ttk.Label(eingabe_frame, text="Flugzeugtyp", style="Card.TLabel").grid(row=0, column=2, sticky="w", padx=4, pady=(0, 4))
        ttk.Label(eingabe_frame, text="Pilot", style="Card.TLabel").grid(row=0, column=3, sticky="w", padx=4, pady=(0, 4))
        datum_frame = ttk.Frame(eingabe_frame, style="Card.TFrame")
        datum_frame.grid(row=1, column=0, sticky="ew", padx=4, pady=(0, 9))
        self.entry_datum = ttk.Entry(datum_frame, width=12)
        self.entry_datum.pack(side="left", fill="x", expand=True)
        self.entry_datum.insert(0, datetime.now().strftime("%Y-%m-%d"))
        ttk.Button(datum_frame, text="▦", width=3, command=self._kalender_oeffnen).pack(side="left", padx=(4, 0))
        self.combo_flugzeug = ttk.Combobox(eingabe_frame, state="readonly")
        self.combo_flugzeug.grid(row=1, column=1, sticky="ew", padx=4, pady=(0, 9))
        self.combo_flugzeug.bind("<<ComboboxSelected>>", self._sync_flugzeugtyp)
        self.entry_typ = ttk.Entry(eingabe_frame)
        self.entry_typ.grid(row=1, column=2, sticky="ew", padx=4, pady=(0, 9))
        self.combo_pilot = ttk.Combobox(eingabe_frame, state="readonly")
        self.combo_pilot.grid(row=1, column=3, sticky="ew", padx=4, pady=(0, 9))

        for column, label in enumerate(("Passagier", "Startzeit · HH:MM", "Landezeit · HH:MM", "Landungen", "Startflugplatz", "Zielflugplatz")):
            ttk.Label(eingabe_frame, text=label, style="Card.TLabel").grid(row=2, column=column, sticky="w", padx=4, pady=(0, 4))
        self.entry_passagier = ttk.Entry(eingabe_frame)
        self.entry_passagier.grid(row=3, column=0, sticky="ew", padx=4, pady=(0, 9))
        self.entry_start = ttk.Entry(eingabe_frame, width=9)
        self.entry_start.grid(row=3, column=1, sticky="ew", padx=4, pady=(0, 9))
        self.entry_start.insert(0, "09:00")
        self.entry_ende = ttk.Entry(eingabe_frame, width=9)
        self.entry_ende.grid(row=3, column=2, sticky="ew", padx=4, pady=(0, 9))
        self.entry_ende.insert(0, "10:15")
        self.entry_landungen = ttk.Entry(eingabe_frame, width=6)
        self.entry_landungen.grid(row=3, column=3, sticky="ew", padx=4, pady=(0, 9))
        self.entry_landungen.insert(0, "1")
        self.entry_startplatz = ttk.Entry(eingabe_frame, width=10)
        self.entry_startplatz.grid(row=3, column=4, sticky="ew", padx=4, pady=(0, 9))
        self.entry_startplatz.insert(0, "EDAQ")
        self.entry_zielplatz = ttk.Entry(eingabe_frame, width=10)
        self.entry_zielplatz.grid(row=3, column=5, sticky="ew", padx=4, pady=(0, 9))
        self.entry_zielplatz.insert(0, "EDAQ")

        btn_frame = ttk.Frame(eingabe_frame)
        btn_frame.grid(row=3, column=6, columnspan=2, sticky="e", padx=4, pady=(0, 9))
        self.btn_flug_speichern = ttk.Button(
            btn_frame, text="Flug eintragen", style="Accent.TButton", command=self._flug_hinzufuegen
        )
        self.btn_flug_speichern.pack(side="left", padx=(0, 6))
        self.btn_bearbeitung_abbrechen = ttk.Button(
            btn_frame, text="Abbrechen", command=self._bearbeitung_abbrechen, state="disabled"
        )
        self.btn_bearbeitung_abbrechen.pack(side="left")
        self.lbl_form_fehler = ttk.Label(
            eingabe_frame, text="", style="Error.TLabel", wraplength=900
        )
        self.lbl_form_fehler.grid(row=4, column=0, columnspan=8, sticky="w", padx=4)
        for column in range(8):
            eingabe_frame.columnconfigure(column, weight=1)

        self.notebook = ttk.Notebook(haupt)
        self.notebook.pack(fill="both", expand=True)

        self.tab_logbuch = ttk.Frame(self.notebook, padding=8)
        self.tab_piloten = ttk.Frame(self.notebook, padding=8)
        self.tab_flugzeuge = ttk.Frame(self.notebook, padding=8)

        self.notebook.add(self.tab_logbuch, text="Standard-Logbuch")
        self.notebook.add(self.tab_piloten, text="Piloten-Übersicht")
        self.notebook.add(self.tab_flugzeuge, text="Flugzeug-Übersicht")

        self._baue_logbuch_tab()
        self._baue_piloten_tab()
        self._baue_flugzeuge_tab()

        self._aktualisiere_dropdowns()
        self._sync_flugzeugtyp()

    def _baue_kpi(self, parent: ttk.Frame, titel: str, wert: str) -> ttk.Label:
        karte = ttk.Frame(parent, style="Card.TFrame", padding=(14, 10))
        karte.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Label(karte, text=titel, style="CardTitle.TLabel").pack(anchor="w")
        label = ttk.Label(karte, text=wert, style="Metric.TLabel")
        label.pack(anchor="w", pady=(4, 0))
        return label

    def _baue_logbuch_tab(self) -> None:
        werkzeugleiste = ttk.Frame(self.tab_logbuch, style="Card.TFrame", padding=(10, 8))
        werkzeugleiste.pack(fill="x", pady=(0, 8))
        ttk.Label(werkzeugleiste, text="Suche", style="Card.TLabel").pack(side="left", padx=(0, 5))
        suche = ttk.Entry(werkzeugleiste, textvariable=self.suche_var, width=22)
        suche.pack(side="left", padx=(0, 12))
        ttk.Label(werkzeugleiste, text="Von", style="Card.TLabel").pack(side="left", padx=(0, 5))
        ttk.Entry(werkzeugleiste, textvariable=self.von_var, width=12).pack(side="left", padx=(0, 8))
        ttk.Label(werkzeugleiste, text="Bis", style="Card.TLabel").pack(side="left", padx=(0, 5))
        ttk.Entry(werkzeugleiste, textvariable=self.bis_var, width=12).pack(side="left", padx=(0, 6))
        ttk.Button(werkzeugleiste, text="Filter zurücksetzen", command=self._filter_zuruecksetzen).pack(side="left", padx=(0, 12))
        ttk.Button(werkzeugleiste, text="Bearbeiten", command=self._flug_zum_bearbeiten_laden).pack(side="left", padx=(0, 6))
        ttk.Button(werkzeugleiste, text="Löschen", command=self._flug_loeschen).pack(side="left", padx=(0, 6))
        ttk.Button(werkzeugleiste, text="CSV exportieren", command=self._csv_exportieren).pack(side="left")
        self.lbl_filter_status = ttk.Label(werkzeugleiste, text="", style="Subtitle.TLabel")
        self.lbl_filter_status.pack(side="right", padx=(8, 0))
        self.suche_var.trace_add("write", lambda *_: self._aktualisiere_logbuch())
        self.von_var.trace_add("write", lambda *_: self._aktualisiere_logbuch())
        self.bis_var.trace_add("write", lambda *_: self._aktualisiere_logbuch())

        spalten = (
            "datum",
            "kennung",
            "typ",
            "pilot",
            "passagier",
            "start",
            "ende",
            "dauer",
            "landungen",
            "von",
            "nach",
        )
        self.tree_logbuch = ttk.Treeview(self.tab_logbuch, columns=spalten, show="headings")

        kopftexte = {
            "datum": "Datum",
            "kennung": "Kennung",
            "typ": "Flugzeugtyp",
            "pilot": "Pilot",
            "passagier": "Passagier",
            "start": "Startzeit",
            "ende": "Landezeit",
            "dauer": "Flugzeit",
            "landungen": "Landungen",
            "von": "Startflugplatz",
            "nach": "Zielflugplatz",
        }
        breiten = {
            "datum": 95,
            "kennung": 90,
            "typ": 145,
            "pilot": 140,
            "passagier": 125,
            "start": 75,
            "ende": 75,
            "dauer": 85,
            "landungen": 80,
            "von": 95,
            "nach": 95,
        }

        for col in spalten:
            self.tree_logbuch.heading(
                col, text=kopftexte[col], command=lambda c=col: self._logbuch_sortieren(c)
            )
            anker = "center" if col in {"datum", "kennung", "start", "ende", "dauer", "landungen", "von", "nach"} else "w"
            self.tree_logbuch.column(col, width=breiten[col], anchor=anker)

        scroll_y = ttk.Scrollbar(self.tab_logbuch, orient="vertical", command=self.tree_logbuch.yview)
        scroll_x = ttk.Scrollbar(self.tab_logbuch, orient="horizontal", command=self.tree_logbuch.xview)
        self.tree_logbuch.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        self.tree_logbuch.pack(fill="both", expand=True)
        scroll_y.pack(side="right", fill="y")
        scroll_x.pack(side="bottom", fill="x")
        self.tree_logbuch.bind("<Double-1>", lambda _event: self._flug_zum_bearbeiten_laden())

    def _baue_piloten_tab(self) -> None:
        split = ttk.PanedWindow(self.tab_piloten, orient="horizontal")
        split.pack(fill="both", expand=True)

        links = ttk.LabelFrame(split, text="Piloten (anklicken für Details)", style="Section.TLabelframe", padding=8)
        rechts = ttk.LabelFrame(split, text="Piloten-Logbuch & Kennzahlen", style="Section.TLabelframe", padding=8)
        split.add(links, weight=1)
        split.add(rechts, weight=3)

        self.listbox_piloten = tk.Listbox(
            links, font=("TkDefaultFont", 10), exportselection=False,
            background="#ffffff", foreground="#253858", selectbackground="#d7eaff",
            selectforeground="#123b63", relief="flat", highlightthickness=1,
            highlightbackground="#e5eaf1", activestyle="none",
        )
        self.listbox_piloten.pack(fill="both", expand=True)
        self.listbox_piloten.bind("<<ListboxSelect>>", lambda _e: self._aktualisiere_pilot_detail())

        self.lbl_pilot_stats = ttk.Label(
            rechts,
            text="Bitte links einen Piloten auswählen.",
            font=("TkDefaultFont", 10, "bold"),
            justify="left",
            style="Card.TLabel",
        )
        self.lbl_pilot_stats.pack(anchor="w", pady=(0, 8))

        cols = ("datum", "kennung", "typ", "passagier", "start", "ende", "dauer", "landungen", "route")
        self.tree_pilot_fluege = ttk.Treeview(rechts, columns=cols, show="headings", height=14)
        for c, title, w in [
            ("datum", "Datum", 95),
            ("kennung", "Kennung", 85),
            ("typ", "Flugzeugtyp", 140),
            ("passagier", "Passagier", 120),
            ("start", "Start", 70),
            ("ende", "Landung", 70),
            ("dauer", "Flugzeit", 80),
            ("landungen", "Landungen", 80),
            ("route", "Strecke", 110),
        ]:
            self.tree_pilot_fluege.heading(c, text=title)
            self.tree_pilot_fluege.column(c, width=w, anchor="center" if c != "typ" and c != "passagier" else "w")
        self.tree_pilot_fluege.pack(fill="both", expand=True)

    def _baue_flugzeuge_tab(self) -> None:
        split = ttk.PanedWindow(self.tab_flugzeuge, orient="horizontal")
        split.pack(fill="both", expand=True)

        links = ttk.LabelFrame(split, text="Flugzeuge (anklicken für Details)", style="Section.TLabelframe", padding=8)
        rechts = ttk.LabelFrame(split, text="Flugzeug-Logbuch & Kennzahlen", style="Section.TLabelframe", padding=8)
        split.add(links, weight=1)
        split.add(rechts, weight=3)

        self.listbox_flugzeuge = tk.Listbox(
            links, font=("TkDefaultFont", 10), exportselection=False,
            background="#ffffff", foreground="#253858", selectbackground="#d7eaff",
            selectforeground="#123b63", relief="flat", highlightthickness=1,
            highlightbackground="#e5eaf1", activestyle="none",
        )
        self.listbox_flugzeuge.pack(fill="both", expand=True)
        self.listbox_flugzeuge.bind("<<ListboxSelect>>", lambda _e: self._aktualisiere_flugzeug_detail())

        self.lbl_fz_stats = ttk.Label(
            rechts,
            text="Bitte links ein Flugzeug auswählen.",
            font=("TkDefaultFont", 10, "bold"),
            justify="left",
            style="Card.TLabel",
        )
        self.lbl_fz_stats.pack(anchor="w", pady=(0, 8))

        cols = ("datum", "pilot", "passagier", "start", "ende", "dauer", "landungen", "route")
        self.tree_fz_fluege = ttk.Treeview(rechts, columns=cols, show="headings", height=14)
        for c, title, w in [
            ("datum", "Datum", 95),
            ("pilot", "Pilot", 140),
            ("passagier", "Passagier", 120),
            ("start", "Start", 70),
            ("ende", "Landung", 70),
            ("dauer", "Flugzeit", 80),
            ("landungen", "Landungen", 80),
            ("route", "Strecke", 110),
        ]:
            self.tree_fz_fluege.heading(c, text=title)
            self.tree_fz_fluege.column(c, width=w, anchor="center" if c not in {"pilot", "passagier"} else "w")
        self.tree_fz_fluege.pack(fill="both", expand=True)

    def _aktualisiere_dropdowns(self) -> None:
        aktueller_p = self.combo_pilot.current()
        aktueller_f = self.combo_flugzeug.current()

        self.combo_pilot["values"] = [f"{p.name} ({p.lizenz})" for p in self.piloten]
        if self.piloten:
            self.combo_pilot.current(aktueller_p if 0 <= aktueller_p < len(self.piloten) else 0)

        self.combo_flugzeug["values"] = [f"{f.kennzeichen} – {f.typ}" for f in self.flugzeuge]
        if self.flugzeuge:
            self.combo_flugzeug.current(aktueller_f if 0 <= aktueller_f < len(self.flugzeuge) else 0)

    def _sync_flugzeugtyp(self, _event=None) -> None:
        idx = self.combo_flugzeug.current()
        if 0 <= idx < len(self.flugzeuge):
            self.entry_typ.delete(0, tk.END)
            self.entry_typ.insert(0, self.flugzeuge[idx].typ)

    def _kalender_oeffnen(self) -> None:
        try:
            aktuell = parse_datum(self.entry_datum.get())
        except ValueError:
            aktuell = datetime.now()

        fenster = tk.Toplevel(self.root)
        fenster.title("Datum auswählen")
        fenster.transient(self.root)
        fenster.resizable(False, False)
        fenster.grab_set()
        monat = [aktuell.replace(day=1)]

        kopf = ttk.Frame(fenster, padding=(10, 10, 10, 6))
        kopf.pack(fill="x")
        kal_frame = ttk.Frame(fenster, padding=(10, 0, 10, 10))
        kal_frame.pack()
        lbl_monat = ttk.Label(kopf, anchor="center", font=("TkDefaultFont", 11, "bold"))

        def verschiebe_monat(delta: int) -> None:
            jahr = monat[0].year + (monat[0].month - 1 + delta) // 12
            monatszahl = (monat[0].month - 1 + delta) % 12 + 1
            monat[0] = monat[0].replace(year=jahr, month=monatszahl, day=1)
            zeichne_monat()
        ttk.Button(kopf, text="‹", width=3, command=lambda: verschiebe_monat(-1)).pack(side="left")
        ttk.Button(kopf, text="‹", width=3, command=lambda: verschiebe_monat(-1)).pack(side="left")
        lbl_monat.pack(side="left", fill="x", expand=True)
        ttk.Button(kopf, text="›", width=3, command=lambda: verschiebe_monat(1)).pack(side="right")

        def waehle_datum(tag: int) -> None:
            self.entry_datum.delete(0, tk.END)
            self.entry_datum.insert(0, monat[0].replace(day=tag).strftime("%Y-%m-%d"))
            fenster.destroy()

        def zeichne_monat() -> None:
            for kind in kal_frame.winfo_children():
                kind.destroy()
            monatsnamen = (
                "Januar", "Februar", "März", "April", "Mai", "Juni",
                "Juli", "August", "September", "Oktober", "November", "Dezember",
            )
            lbl_monat.config(text=f"{monatsnamen[monat[0].month - 1]} {monat[0].year}")
            for spalte, tagname in enumerate(("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")):
                ttk.Label(kal_frame, text=tagname, width=4, anchor="center").grid(row=0, column=spalte, padx=1, pady=3)
            for zeile, tage in enumerate(calendar.monthcalendar(monat[0].year, monat[0].month), start=1):
                for spalte, tag in enumerate(tage):
                    if tag:
                        ttk.Button(
                            kal_frame, text=str(tag), width=4,
                            command=lambda t=tag: waehle_datum(t),
                        ).grid(row=zeile, column=spalte, padx=1, pady=1)

        zeichne_monat()

    def _filter_zuruecksetzen(self) -> None:
        self.suche_var.set("")
        self.von_var.set("")
        self.bis_var.set("")

    def _logbuch_sortieren(self, spalte: str) -> None:
        if self._sort_spalte == spalte:
            self._sort_aufsteigend = not self._sort_aufsteigend
        else:
            self._sort_spalte = spalte
            self._sort_aufsteigend = True
        self._aktualisiere_logbuch()

    def _logbuch_sortierwert(self, flug: Flug, spalte: str, pilot_map: dict[str, str]):
        werte = {
            "datum": flug.datum,
            "kennung": flug.kennung.casefold(),
            "typ": flug.flugzeugtyp.casefold(),
            "pilot": pilot_map.get(flug.pilot_id, flug.pilot_id).casefold(),
            "passagier": flug.passagier.casefold(),
            "start": flug.startzeit.strftime("%H:%M"),
            "ende": flug.landezeit.strftime("%H:%M"),
            "dauer": flug.dauer.total_seconds(),
            "landungen": flug.landungen,
            "von": flug.startflugplatz.casefold(),
            "nach": flug.zielflugplatz.casefold(),
        }
        return werte[spalte]

    def _aktualisiere_logbuch(self) -> None:
        if not hasattr(self, "tree_logbuch"):
            return
        for item in self.tree_logbuch.get_children():
            self.tree_logbuch.delete(item)

        try:
            datum_von = parse_datum(self.von_var.get()) if self.von_var.get().strip() else None
            datum_bis = parse_datum(self.bis_var.get()) if self.bis_var.get().strip() else None
            if datum_von and datum_bis and datum_von > datum_bis:
                raise ValueError("Das Startdatum des Filters liegt nach dem Enddatum.")
        except ValueError as err:
            self.lbl_filter_status.config(text=f"Filter prüfen: {err}")
            return

        suchtext = self.suche_var.get().strip().casefold()
        pilot_map = {p.id: p.name for p in self.piloten}
        treffer = []
        for index, flug in enumerate(self.fluege):
            if datum_von and flug.datum.date() < datum_von.date():
                continue
            if datum_bis and flug.datum.date() > datum_bis.date():
                continue
            suchfelder = (
                flug.datum.strftime("%Y-%m-%d"), flug.kennung, flug.flugzeugtyp,
                pilot_map.get(flug.pilot_id, flug.pilot_id), flug.passagier,
                flug.startzeit.strftime("%H:%M"), flug.landezeit.strftime("%H:%M"),
                flug.startflugplatz, flug.zielflugplatz, str(flug.landungen),
            )
            if suchtext and not any(suchtext in feld.casefold() for feld in suchfelder):
                continue
            treffer.append((index, flug))

        treffer.sort(
            key=lambda element: self._logbuch_sortierwert(element[1], self._sort_spalte, pilot_map),
            reverse=not self._sort_aufsteigend,
        )
        for index, flug in treffer:
            self.tree_logbuch.insert(
                "", tk.END, iid=str(index),
                values=(
                    flug.datum.strftime("%Y-%m-%d"), flug.kennung, flug.flugzeugtyp,
                    pilot_map.get(flug.pilot_id, flug.pilot_id), flug.passagier,
                    flug.startzeit.strftime("%H:%M"), flug.landezeit.strftime("%H:%M"),
                    format_dauer(flug.dauer), flug.landungen,
                    flug.startflugplatz, flug.zielflugplatz,
                ),
            )
        self.lbl_filter_status.config(text=f"{len(treffer)} von {len(self.fluege)} Flügen")

    def _flug_zum_bearbeiten_laden(self) -> None:
        auswahl = self.tree_logbuch.selection()
        if not auswahl:
            messagebox.showinfo("Hinweis", "Bitte zuerst einen Flug im Logbuch auswählen.")
            return
        try:
            index = int(auswahl[0])
            flug = self.fluege[index]
        except (ValueError, IndexError):
            messagebox.showerror("Fehler", "Der ausgewählte Flug konnte nicht gefunden werden.")
            return

        self._bearbeitung_index = index
        self.entry_datum.delete(0, tk.END)
        self.entry_datum.insert(0, flug.datum.strftime("%Y-%m-%d"))
        self.entry_passagier.delete(0, tk.END)
        self.entry_passagier.insert(0, "" if flug.passagier == "—" else flug.passagier)
        self.entry_start.delete(0, tk.END)
        self.entry_start.insert(0, flug.startzeit.strftime("%H:%M"))
        self.entry_ende.delete(0, tk.END)
        self.entry_ende.insert(0, flug.landezeit.strftime("%H:%M"))
        self.entry_landungen.delete(0, tk.END)
        self.entry_landungen.insert(0, str(flug.landungen))
        self.entry_startplatz.delete(0, tk.END)
        self.entry_startplatz.insert(0, flug.startflugplatz)
        self.entry_zielplatz.delete(0, tk.END)
        self.entry_zielplatz.insert(0, flug.zielflugplatz)
        self.entry_typ.delete(0, tk.END)
        self.entry_typ.insert(0, flug.flugzeugtyp)
        pilot_index = next((i for i, pilot in enumerate(self.piloten) if pilot.id == flug.pilot_id), -1)
        aircraft_index = next((i for i, aircraft in enumerate(self.flugzeuge) if aircraft.kennzeichen == flug.kennung), -1)
        if pilot_index >= 0:
            self.combo_pilot.current(pilot_index)
        if aircraft_index >= 0:
            self.combo_flugzeug.current(aircraft_index)
        self.btn_flug_speichern.config(text="Änderungen speichern")
        self.btn_bearbeitung_abbrechen.config(state="normal")
        self.lbl_form_fehler.config(text="Flug wird bearbeitet. Änderungen mit „Änderungen speichern“ übernehmen.")
        self.entry_datum.focus_set()

    def _bearbeitung_abbrechen(self) -> None:
        self._bearbeitung_index = None
        self.btn_flug_speichern.config(text="Flug eintragen")
        self.btn_bearbeitung_abbrechen.config(state="disabled")
        self.lbl_form_fehler.config(text="")

    def _csv_exportieren(self) -> None:
        if self.lbl_filter_status.cget("text").startswith("Filter prüfen:"):
            messagebox.showerror("Filter ungültig", self.lbl_filter_status.cget("text"))
            return
        datei = filedialog.asksaveasfilename(
            title="Flugbuch als CSV exportieren",
            defaultextension=".csv",
            filetypes=(("CSV-Datei", "*.csv"), ("Alle Dateien", "*.*")),
            initialfile="flugbuch_export.csv",
        )
        if not datei:
            return
        try:
            with open(datei, "w", newline="", encoding="utf-8-sig") as datei_objekt:
                writer = csv.writer(datei_objekt, delimiter=";")
                writer.writerow(("Datum", "Kennung", "Flugzeugtyp", "Pilot", "Passagier", "Startzeit", "Landezeit", "Flugzeit", "Landungen", "Startflugplatz", "Zielflugplatz"))
                for item in self.tree_logbuch.get_children():
                    writer.writerow(self.tree_logbuch.item(item, "values"))
        except OSError as err:
            messagebox.showerror("Export fehlgeschlagen", f"Die CSV-Datei konnte nicht gespeichert werden:\n{err}")
            return
        messagebox.showinfo("Export abgeschlossen", f"{len(self.tree_logbuch.get_children())} Flüge wurden exportiert.")

    def _pilot_hinzufuegen(self) -> None:
        name = self.entry_pilot_name.get().strip()
        lizenz = self.entry_pilot_lizenz.get().strip()
        if not name or not lizenz:
            messagebox.showwarning("Fehlende Angabe", "Bitte Namen und Lizenz des Piloten eingeben.")
            return

        neue_id = f"P{len(self.piloten) + 1}"
        self.piloten.append(Pilot(neue_id, name, lizenz))
        if not self._speichere_daten():
            self.piloten.pop()
            return
        self.entry_pilot_name.delete(0, tk.END)
        self.entry_pilot_lizenz.delete(0, tk.END)

        self._aktualisiere_dropdowns()
        self.combo_pilot.current(len(self.piloten) - 1)
        self._aktualisiere_alles()

    def _flugzeug_hinzufuegen(self) -> None:
        kennung = self.entry_fz_kennung.get().strip().upper()
        typ = self.entry_fz_typ.get().strip()
        if not kennung or not typ:
            messagebox.showwarning("Fehlende Angabe", "Bitte Kennung und Flugzeugtyp eingeben.")
            return

        if any(f.kennzeichen == kennung for f in self.flugzeuge):
            messagebox.showwarning("Bereits vorhanden", f"Die Kennung {kennung} existiert schon.")
            return

        self.flugzeuge.append(Flugzeug(kennung, typ))
        if not self._speichere_daten():
            self.flugzeuge.pop()
            return
        self.entry_fz_kennung.delete(0, tk.END)
        self.entry_fz_typ.delete(0, tk.END)

        self._aktualisiere_dropdowns()
        self.combo_flugzeug.current(len(self.flugzeuge) - 1)
        self._sync_flugzeugtyp()
        self._aktualisiere_alles()

    def _flug_hinzufuegen(self) -> None:
        p_idx = self.combo_pilot.current()
        f_idx = self.combo_flugzeug.current()
        if p_idx < 0 or f_idx < 0:
            self.lbl_form_fehler.config(text="Bitte einen Piloten und ein Flugzeug auswählen.")
            return

        gewaehltes_fz = self.flugzeuge[f_idx]
        individueller_typ = self.entry_typ.get().strip() or gewaehltes_fz.typ
        fz_fuer_flug = Flugzeug(kennzeichen=gewaehltes_fz.kennzeichen, typ=individueller_typ)

        try:
            flug = flug_erstellen(
                pilot=self.piloten[p_idx],
                flugzeug=fz_fuer_flug,
                datum_str=self.entry_datum.get(),
                passagier=self.entry_passagier.get(),
                start_str=self.entry_start.get(),
                ende_str=self.entry_ende.get(),
                landungen_str=self.entry_landungen.get(),
                startplatz=self.entry_startplatz.get(),
                zielplatz=self.entry_zielplatz.get(),
            )
            if self._bearbeitung_index is None:
                self.fluege.append(flug)
                index = len(self.fluege) - 1
                vorheriger_flug = None
            else:
                index = self._bearbeitung_index
                vorheriger_flug = self.fluege[index]
                self.fluege[index] = flug
            if not self._speichere_daten():
                if vorheriger_flug is None:
                    self.fluege.pop()
                else:
                    self.fluege[index] = vorheriger_flug
                return
            self._bearbeitung_abbrechen()
            self._aktualisiere_alles()
        except ValueError as err:
            self.lbl_form_fehler.config(text=f"Eingabe prüfen: {err}")
            try:
                parse_datum(self.entry_datum.get())
            except ValueError:
                self.entry_datum.focus_set()
            else:
                try:
                    datetime.strptime(self.entry_start.get().strip(), "%H:%M")
                except ValueError:
                    self.entry_start.focus_set()
                else:
                    try:
                        datetime.strptime(self.entry_ende.get().strip(), "%H:%M")
                    except ValueError:
                        self.entry_ende.focus_set()
                    else:
                        self.entry_landungen.focus_set()

    def _flug_loeschen(self) -> None:
        auswahl = self.tree_logbuch.selection()
        if not auswahl:
            messagebox.showinfo("Hinweis", "Bitte im Standard-Logbuch einen Flug markieren.")
            return

        try:
            idx = int(auswahl[0])
        except ValueError:
            messagebox.showerror("Fehler", "Der ausgewählte Flug konnte nicht gefunden werden.")
            return
        if not 0 <= idx < len(self.fluege):
            messagebox.showerror("Fehler", "Der ausgewählte Flug konnte nicht gefunden werden.")
            return
        if not messagebox.askyesno("Flug löschen", "Möchtest du diesen Logbucheintrag wirklich löschen?"):
            return
        geloeschter_flug = self.fluege.pop(idx)
        if not self._speichere_daten():
            self.fluege.insert(idx, geloeschter_flug)
            return
        if self._bearbeitung_index == idx:
            self._bearbeitung_abbrechen()
        elif self._bearbeitung_index is not None and idx < self._bearbeitung_index:
            self._bearbeitung_index -= 1
        self._aktualisiere_alles()

    def _aktualisiere_alles(self) -> None:
        pilot_map = {p.id: p.name for p in self.piloten}
        gesamtzeit = sum((flug.dauer for flug in self.fluege), start=timedelta())
        self.lbl_kpi_fluege.config(text=str(len(self.fluege)))
        self.lbl_kpi_piloten.config(text=str(len(self.piloten)))
        self.lbl_kpi_flugzeit.config(text=format_dauer(gesamtzeit))
        self.lbl_kpi_landungen.config(text=str(sum(flug.landungen for flug in self.fluege)))

        self._aktualisiere_logbuch()

        # 2. Pilotenliste aktualisieren
        sel_p = self.listbox_piloten.curselection()
        idx_p = sel_p[0] if sel_p else (0 if self.piloten else None)

        self.listbox_piloten.delete(0, tk.END)
        for p in self.piloten:
            p_fluege = [f for f in self.fluege if f.pilot_id == p.id]
            zeit = sum((f.dauer for f in p_fluege), start=timedelta())
            self.listbox_piloten.insert(tk.END, f"{p.name} ({p.lizenz}) – {format_dauer(zeit)}")

        if idx_p is not None and idx_p < len(self.piloten):
            self.listbox_piloten.selection_set(idx_p)
        self._aktualisiere_pilot_detail()

        # 3. Flugzeugliste aktualisieren
        sel_f = self.listbox_flugzeuge.curselection()
        idx_f = sel_f[0] if sel_f else (0 if self.flugzeuge else None)

        self.listbox_flugzeuge.delete(0, tk.END)
        for fz in self.flugzeuge:
            fz_fluege = [f for f in self.fluege if f.kennung == fz.kennzeichen]
            zeit = sum((f.dauer for f in fz_fluege), start=timedelta())
            self.listbox_flugzeuge.insert(tk.END, f"{fz.kennzeichen} – {fz.typ} ({format_dauer(zeit)})")

        if idx_f is not None and idx_f < len(self.flugzeuge):
            self.listbox_flugzeuge.selection_set(idx_f)
        self._aktualisiere_flugzeug_detail()

    def _aktualisiere_pilot_detail(self) -> None:
        for item in self.tree_pilot_fluege.get_children():
            self.tree_pilot_fluege.delete(item)

        auswahl = self.listbox_piloten.curselection()
        if not auswahl or auswahl[0] >= len(self.piloten):
            self.lbl_pilot_stats.config(text="Kein Pilot ausgewählt.")
            return

        pilot = self.piloten[auswahl[0]]
        fluege = [f for f in self.fluege if f.pilot_id == pilot.id]
        gesamtzeit = sum((f.dauer for f in fluege), start=timedelta())
        gesamtlandungen = sum(f.landungen for f in fluege)
        kennzeichen_liste = sorted({f.kennung for f in fluege})

        self.lbl_pilot_stats.config(
            text=(
                f"Pilot: {pilot.name}  |  Lizenz: {pilot.lizenz}\n"
                f"Flüge: {len(fluege)}  |  Gesamtflugzeit: {format_dauer(gesamtzeit)}  |  "
                f"Landungen gesamt: {gesamtlandungen}\n"
                f"Geflogene Kennungen: {', '.join(kennzeichen_liste) if kennzeichen_liste else 'keine'}"
            )
        )

        for f in fluege:
            self.tree_pilot_fluege.insert(
                "",
                tk.END,
                values=(
                    f.datum.strftime("%Y-%m-%d"),
                    f.kennung,
                    f.flugzeugtyp,
                    f.passagier,
                    f.startzeit.strftime("%H:%M"),
                    f.landezeit.strftime("%H:%M"),
                    format_dauer(f.dauer),
                    f.landungen,
                    f"{f.startflugplatz} -> {f.zielflugplatz}",
                ),
            )

    def _aktualisiere_flugzeug_detail(self) -> None:
        for item in self.tree_fz_fluege.get_children():
            self.tree_fz_fluege.delete(item)

        auswahl = self.listbox_flugzeuge.curselection()
        if not auswahl or auswahl[0] >= len(self.flugzeuge):
            self.lbl_fz_stats.config(text="Kein Flugzeug ausgewählt.")
            return

        fz = self.flugzeuge[auswahl[0]]
        pilot_map = {p.id: p.name for p in self.piloten}
        fluege = [f for f in self.fluege if f.kennung == fz.kennzeichen]
        gesamtzeit = sum((f.dauer for f in fluege), start=timedelta())
        gesamtlandungen = sum(f.landungen for f in fluege)
        piloten_namen = sorted({pilot_map.get(f.pilot_id, f.pilot_id) for f in fluege})

        self.lbl_fz_stats.config(
            text=(
                f"Kennung: {fz.kennzeichen}  |  Flugzeugtyp: {fz.typ}\n"
                f"Flüge: {len(fluege)}  |  Gesamtflugzeit: {format_dauer(gesamtzeit)}  |  "
                f"Landungen gesamt: {gesamtlandungen}\n"
                f"Piloten: {', '.join(piloten_namen) if piloten_namen else 'keine'}"
            )
        )

        for f in fluege:
            self.tree_fz_fluege.insert(
                "",
                tk.END,
                values=(
                    f.datum.strftime("%Y-%m-%d"),
                    pilot_map.get(f.pilot_id, f.pilot_id),
                    f.passagier,
                    f.startzeit.strftime("%H:%M"),
                    f.landezeit.strftime("%H:%M"),
                    format_dauer(f.dauer),
                    f.landungen,
                    f"{f.startflugplatz} -> {f.zielflugplatz}",
                ),
            )

    def _speichere_daten(self) -> bool:
        daten = {
            "piloten": [asdict(p) for p in self.piloten],
            "flugzeuge": [asdict(f) for f in self.flugzeuge],
            "fluege": [
                {
                    "datum": f.datum.isoformat(),
                    "kennung": f.kennung,
                    "flugzeugtyp": f.flugzeugtyp,
                    "pilot_id": f.pilot_id,
                    "passagier": f.passagier,
                    "startzeit": f.startzeit.isoformat(),
                    "landezeit": f.landezeit.isoformat(),
                    "landungen": f.landungen,
                    "startflugplatz": f.startflugplatz,
                    "zielflugplatz": f.zielflugplatz,
                }
                for f in self.fluege
            ],
        }
        temp_pfad = self.dateipfad.with_name(self.dateipfad.name + ".tmp")
        backup_pfad = self.dateipfad.with_name(self.dateipfad.name + ".bak")
        try:
            temp_pfad.write_text(json.dumps(daten, indent=2, ensure_ascii=False), encoding="utf-8")
            if self.dateipfad.exists():
                shutil.copy2(self.dateipfad, backup_pfad)
            temp_pfad.replace(self.dateipfad)
        except OSError as err:
            aufraeum_fehler = ""
            if temp_pfad.exists():
                try:
                    temp_pfad.unlink()
                except OSError as cleanup_err:
                    aufraeum_fehler = f"\nTemporäre Datei konnte nicht entfernt werden: {cleanup_err}"
            messagebox.showerror(
                "Speichern fehlgeschlagen",
                f"Die Änderungen konnten nicht gespeichert werden.\n"
                f"Prüfe den Speicherort und die Dateiberechtigungen:\n{err}{aufraeum_fehler}",
                parent=self.root,
            )
            return False
        return True

    def _lade_daten(self) -> None:
        if not self.dateipfad.exists():
            return
        try:
            daten = json.loads(self.dateipfad.read_text(encoding="utf-8"))
            if "piloten" in daten:
                self.piloten = [Pilot(**p) for p in daten["piloten"]]
            if "flugzeuge" in daten:
                self.flugzeuge = [Flugzeug(**f) for f in daten["flugzeuge"]]
            if "fluege" in daten:
                self.fluege = [
                    Flug(
                        datum=datetime.fromisoformat(f["datum"]),
                        kennung=f["kennung"],
                        flugzeugtyp=f["flugzeugtyp"],
                        pilot_id=f["pilot_id"],
                        passagier=f.get("passagier", "—"),
                        startzeit=datetime.fromisoformat(f["startzeit"]),
                        landezeit=datetime.fromisoformat(f["landezeit"]),
                        landungen=int(f.get("landungen", 0)),
                        startflugplatz=f.get("startflugplatz", ""),
                        zielflugplatz=f.get("zielflugplatz", ""),
                    )
                    for f in daten["fluege"]
                ]
            self._aktualisiere_dropdowns()
            self._sync_flugzeugtyp()
        except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as err:
            if isinstance(err, OSError):
                messagebox.showerror(
                    "Laden fehlgeschlagen",
                    f"Die Flugbuchdatei konnte nicht gelesen werden:\n{err}",
                    parent=self.root,
                )
                return
            messagebox.showwarning("Hinweis", "Vorhandene Speicherdatei konnte nicht vollständig geladen werden.")


if __name__ == "__main__":
    root = tk.Tk()
    app = FlugbuchApp(root)
    root.mainloop()