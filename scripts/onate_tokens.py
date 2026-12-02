#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
onate_tokens.py
───────────────
Tablas léxicas, tokenizador y extracción PAGE XML para el proyecto Oñate.
Importado por onate_bibl, onate_tei y onate_page2tei.
"""

import re
from pathlib import Path
from lxml import etree

PAGE_NS = "http://schema.primaresearch.org/PAGE/gts/pagecontent/2013-07-15"
TEI_NS  = "http://www.tei-c.org/ns/1.0"
XI_NS   = "http://www.w3.org/2001/XInclude"

ABBREV_WITH_DOT = {
    "quaest.",
    "d.",
    # Referencias bibliográficas estructurales
    "cap.", "lib.", "q.", "n.", "nu.", "num.", "art.", "ar.", "disp.", "disput.",
    "tract.", "tit.", "dub.", "punct.", "sect.", "par.", "prop.",
    "concl.", "coroll.", "obs.", "def.", "theor.", "prol.",
    # Partes de obra
    "p.", "pp.", "tom.", "vol.", "pars.", "part.",
    "var.", "verb.", "sum.", "summ.", "inst.", "instit.", "§.",
    "gloss.",
    # Abreviaturas de autores clásicos y patrísticos
    "Arist.", "Aristot.", "Aug.", "August.", "Th.", "Thom.", "Tho.",
    "Cic.", "Plat.", "Plut.", "Ambr.", "Hier.", "Greg.",
    "Ign.", "Tert.", "Orig.", "Bas.", "Chrys.",
    # Abreviaturas de autores frecuentes en Oñate
    "D.", "S.", "B.", "P.", "R.", "M.", "V.", "Fr.",
    "Nau.", "Mol.", "Molin.", "Less.", "Lessius.",
    "Sal.", "Salas.", "Salon.", "Couar.", "Couarr.",
    "Bonac.", "Bonacin.", "Regin.", "Reginal.", "Reginald.",
    "Azor.", "Tolet.", "Sot.", "Sotus.", "Med.", "Medin.",
    "Filliuc.", "Filliucc.", "Gabr.", "Manuel.", "Leff.",
    "Anton.", "Sylu.", "Angel.", "Rosel.", "Innocent.", "Ioan.", "Andr.", "Panormit.", "Salic.", "Ioann.", "Ancharan.", "Hostien.", "Maior.", "Salyc.", "Paul.", "Viuian.", "Emanu.", "Mercad.", "Graffes.", "Vazq.", "Conr.", "Corrad.", "Richard.", "Gandau.", "Bald.", "Ledesm.", "Gutier.", "Cordub.", "Syluest.", "Grassis.", "Pinel.", "Bonaci.", "Nauarr.", "Conrad.",
    "Faustus.", "Faust.", "Valent.", "Aragon.", "Caiet.",
    "Bannes.", "Bann.", "Hieron.", "B.", "Bart.", "Mai.", "Maior.", "Scot.",
    "Ledes.", "Ledesm.", "Ioan.", "Io.", "Ludou.", "Lop.",
    # Obras y colecciones
    "ethic.", "instit.", "mor.", "restit.", "restitut.",
    "iust.", "contract.", "contractib.", "empt.", "emptione.",
    "peccat.", "pecca.", "septem.", "trinitate.",
    "c.",   # caput (forma breve)
    "princ.", "conc.", "controu.", "controuers.",
    "diffieul.", "difficul.", "diffic.", "ca.", "2n.",
    # Divisiones internas de obra (van dentro de bibl)
    "princ.", "conc.", "controu.", "controuers.",
    "diffieul.", "difficul.", "diffic.", "ca.", "2n.",
    "opusc.", "fect.",   # opusculum, sectio (grafía alt.)
    "instruct.",         # instructorium
    "dist.",             # distinctione
    "Rebel.", "Rebell.", "Nauar.",  # Rebellus, Navarrus
    # Términos jurídico-escolásticos abreviados
    "reip.", "repub.", "rep.", "ff.", "seqq.", "iun.", "contr.",
    # Fuentes del derecho romano y canónico
    "l.",        # lex
    "C.",        # Codex Iustinianus
    "reg.",      # regula (iuris)
    # Títulos jurídicos abreviados (Corpus Iuris Civilis)
    "mand.",     # de mandato / mandati
    "mandata.",  # in re mandata (incipit C. 4.35.1)
    "Trebel.",   # ad SC Trebellianum
    "Falcid.",   # ad legem Falcidiam
    "Aquil.",    # ad legem Aquiliam
    "Falc.",     # ad legem Falcidiam (forma breve)
    "restit.",   # de restitutione (ya en BIBL_INTRA, aquí como abbrev)
    "glos.",     # glosa
    "fin.",      # in fine
    "fi.",       # ad finem
    "ma.",       # mandati (forma ultracorta)
    "reipubl.",  # reipublicae
    "corp.",     # corpore (in corp. articuli)
    "med.",      # medio (in med.); Med. con mayúscula es Medina
    "qq.",          # quaestionibus
    "decis.",       # decisionum
    "controuer.",   # controuersia
    "prac.",        # practicarum
    "litt.",     # littera (gloss. litt.)
    "lit.",      # littera (gloss. lit.)
    "ll.",          # leges
    "Trebell.",     # Trebellianum
    "quodlib.",     # quodlibeto
    "magn.",        # magnorum
    "rempub.",      # rempublicam
    "trac.",     # tractatu
    "moral.",    # moralium (institut. moral.)
    "republic.",    # republica
    "institut.",    # institutionum
    "distin.",   # distinctione
    "pun.",      # puncto
    "iudic.",    # iudiciis (de iudic.)
    "contract.",    # contractibus
    "signif.",      # significatione
    "notab.",       # notabili
    "praecit.",     # praecitata
    "contrah.",     # contrahenda
    "emption.",  # emptionis
    "praeced.",  # praecedenti (l. … praeced.)
    "tra.",      # tractatu
    "vlt.",      # vltimo (cap. vlt., q. vlt.)
    "vsur.",        # vsuris
    "ancil.",       # ancilla
    "rescind.",     # rescindenda
    "seq.",      # sequenti
    "artic.",    # articulo
    "action.",      # actionibus
    "contrahen.",   # contrahenda
    "conclus.",  # conclusione
    "remp.",        # rempublicam
    "rēp.",         # rempublicam
    "reb.",         # rebus
    "vers.",     # versiculo (Molin. disp. 348. vers. 3.)
    "reipub.",   # reipublicae
    "v.",           # v. g. = verbi gratia
    "g.",           # v. g. = verbi gratia
    "quest.",    # quaestio (grafía quest-)
    "epis.",     # epistola
    "can.",      # canone (Decretum)
    "neq.",      # neque
    "ciuit.",    # Ciuitate (de Ciuit. Dei)
    "ibid.",     # ibidem
    "mort.",     # mortalibus (peccat. mort.)
    "cod.",      # Codex (Iustinianus)
    "furt.",     # de furtis (título del Digesto, D. 47, 2)
    "qu.",          # quaestio
    "dubit.",       # dubium
    "DD.",          # Doctores
}

# Expansiones canónicas de abreviaturas conocidas (nominativo)
# Las que no están aquí quedan vacías para completar en Emacs
ABBREV_WITH_SEMICOLON = {
    "Itaq;", "qualiscumq;", "Qvomodocumq;", "quocūq;", "Quocūq;", "quocumq;", "Quocumq;", "vnusquisq;", "Vnusquisq;",
    "hucusq;", "Hucusq;",
    "cuiq;",
    "vtriusq;",
    "mariq;",
    "terrasq;",
    "vniuscuiusq;",
    "atq;", "Atq;",
    # abreviatura con dos puntos en vez de punto (así en el impreso)
    "n:",
}

ABBREV_SEMICOLON_EXPAN = {
    "Itaq;":        "Itaque",
    "qualiscumq;":  "qualiscumque",
    "Qvomodocumq;": "Quomodocumque",
    "quocūq;":      "quocunque",
    "Quocūq;":      "Quocunque",
    "quocumq;":     "quocumque",
    "Quocumq;":     "Quocumque",
    "vnusquisq;":   "unusquisque",
    "Vnusquisq;":   "Unusquisque",
    "n:":           "numero",
    "Vnusquisq;":   "Vnuſquiſque",
    "hucusq;":      "hucusque",
    "Hucusq;":      "Hucusque",
    "cuiq;":        "cuique",
    "vtriusq;":     "vtriusque",
    "mariq;":       "marique",
    "terrasq;":     "terrasque",
    "vniuscuiusq;": "vniuscuiusque",
    "atq;":         "atque",
    "Atq;":         "Atque",
}

ABBREV_EXPAN = {
    "gloss.":     "glossa",
    # Referencias estructurales
    "cap.":       "capitulo",
    "lib.":       "libro",
    "n.":         "numero",
    "nu.":        "numero",
    "num.":        "numero",
    "art.":       "articulo",
    "ar.":        "articulo",
    "artic.":     "articulo",
    "d.":         "distinctio",
    "disp.":      "disputatio",
    "disput.":    "disputatio",
    "tract.":     "tractatus",
    "tit.":       "titulo",
    "dub.":       "dubium",
    "punct.":     "punctum",
    "sect.":      "sectio",
    "par.":       "paragraphus",
    "q.":         "quaestio",
    "quaest.":    "quaestio",
    "prop.":      "propositio",
    "concl.":     "conclusio",
    "coroll.":    "corollarium",
    "obs.":       "observatio",
    "def.":       "definitio",
    "theor.":     "theorema",
    "prol.":      "prologus",
    "§.":         "",
    # Partes de obra
    "p.":         "pars",
    "pp.":        "partes",
    "tom.":       "tomus",
    "vol.":       "volumen",
    "pars.":      "pars",
    "part.":      "pars",
    "inst.":      "institutio",
    "instit.":    "institutio",
    "sum.":       "Summa",
    "summ.":      "Summa",
    "var.":       "variarum",
    "verb.":      "verbo",
    # Términos jurídico-escolásticos
    "reip.":      "reipublicae",
    "repub.":     "republica",
    "rep.":       "republica", 
    "ff.":        "Digesta",
    "l.":         "lex",
    "C.":         "Codex",
    "reg.":       "regula",
    # Títulos jurídicos
    "mand.":      "de mandato",
    "mandata.":   "in re mandata",
    "Trebel.":    "Trebellianum",
    "Falcid.":    "Falcidiam",
    "Aquil.":     "Aquiliam",
    "Falc.":      "Falcidiam",
    "glos.":      "glossa",
    "fin.":       "fine",
    "fi.":        "finem",
    "ma.":        "mandati",
    "reipubl.":   "reipublicae",
    "corp.":      "corpore",
    "med.":       "medio",
    "qq.":       "quaestionibus",
    "decis.":    "decisionum",
    "controuer.":"controuersia",
    "prac.":     "practicarum",
    "litt.":      "littera",
    "lit.":       "littera",
    "ll.":       "leges",
    "Trebell.":  "Trebellianum",
    "quodlib.":  "quodlibeto",
    "magn.":     "magnorum",
    "rempub.":   "rempublicam",
    "trac.":      "tractatu",
    "moral.":     "moralium",
    "republic.": "republica",
    "institut.": "institutionum",
    "distin.":    "distinctione",
    "pun.":       "puncto",
    "iudic.":     "iudiciis",
    "signif.":   "significatione",
    "notab.":    "notabili",
    "praecit.":  "praecitata",
    "contrah.":  "contrahenda",
    "emption.":   "emptionis",
    "praeced.":   "praecedenti",
    "tra.":       "tractatu",
    "vlt.":       "vltimo",
    "vsur.":     "vsuris",
    "ancil.":    "ancilla",
    "rescind.":  "rescindenda",
    "seq.":       "sequenti",
    "action.":   "actionibus",
    "contrahen.":"contrahenda",
    "conclus.":   "conclusione",
    "remp.":     "rempublicam",
    "rēp.":      "rempublicam",
    "reb.":      "rebus",
    "vers.":      "versiculo",
    "reipub.":    "reipublicae",
    "v.":        "verbi",
    "g.":        "gratia",
    "quest.":     "quaestio",
    "epis.":      "Epistola",
    "can.":       "canone",
    "neq.":       "neque",
    "ciuit.":     "Ciuitate",
    "ibid.":      "ibidem",
    "mort.":      "mortalibus",
    "cod.":       "Codex",
    "furt.":      "furtis",
    "qu.":       "quaestio",
    "dubit.":    "dubium",
    "DD.":       "Doctores",
    "seqq.":      "sequentibus",
    "iun.":       "iuncto",
    "contr.":     "controversia",
    "controu.":   "controversia",
    "controuers.": "controversia",
    "princ.":     "principio",
    "conc.":      "conclusio",
    "diffieul.":  "difficultas",
    "difficul.":  "difficultas",
    "diffic.":    "difficultas",
    "ca.":        "caput",
    "c.":         "caput",
    "pecca.":     "peccatis",
    "Ioan.":      "Ioannes",
    "2n.":        "secundo",
    "opusc.":     "opusculum",
    "fect.":      "sectio",
    "Rebel.":     "Rebellus",
    "Rebell.":    "Rebellus",
    "Nauar.":     "Navarrus",
    "Ledes.":     "Ledesma",
    "Scot.":      "Scotus",
    "dist.":      "distinctione",
    "Ludou.":     "Ludovicus",
    "Lop.":       "Lopez",
    "instruct.":  "instructorium",
    # Autores clásicos y patrísticos
    "D.":         "Divus",
    "Arist.":     "Aristoteles",
    "Aristot.":   "Aristoteles",
    "Aug.":       "Augustinus",
    "August.":    "Augustinus",
    "Th.":        "Thomas",
    "Thom.":      "Thomas",
    "Tho.":       "Thomas",
    "Cic.":       "Cicero",
    "Plat.":      "Plato",
    "Ambr.":      "Ambrosius",
    "Hier.":      "Hieronymus",
    "Greg.":      "Gregorius",
    "Orig.":      "Origenes",
    "Bas.":       "Basilius",
    # Autores escolásticos frecuentes en Oñate
    "Nau.":       "Navarrus",
    "Nauarr.":    "Navarrus",
    "Mol.":       "Molina",
    "Molin.":     "Molina",
    "Less.":      "Lessius",
    "Sal.":       "Salas",
    "Salon.":     "Salon",
    "Couar.":     "Covarrubias",
    "Couarr.":    "Covarrubias",
    "Bonac.":     "Bonacina",
    "Bonacin.":   "Bonacina",
    "Regin.":     "Reginaldus",
    "Reginald.":  "Reginaldus",
    "Reginal.":   "Reginaldus",
    "Azor.":      "Azorius",
    "Tolet.":     "Toletanus",
    "Sot.":       "Sotus",
    "Sotus.":     "Sotus",
    "Med.":       "Medina",
    "Mai.":       "Maior",
    "Maior.":     "Maior",
    "Medin.":     "Medina",
    "Filliuc.":   "Filliucius",
    "Filliucc.":  "Filliucius",
    "Gabr.":      "Gabriel",
    "Anton.":     "Antoninus",
    "Sylu.":      "Sylvester",
    "Grassis.":   "Graffis",
    "Syluest.":   "Sylvester",
    "Cordub.":    "Corduba",
    "Gutier.":    "Gutierrez",
    "Ledesm.":    "Ledesma",
    "Bald.":      "Baldus",
    "Gandau.":    "Gandauensis",
    "Richard.":   "Richardus",
    "Corrad.":    "Conradus",
    "Conr.":      "Conradus",
    "Vazq.":      "Vazquez",
    "Graffes.":   "Graffis",
    "Mercad.":    "Mercatus",
    "Emanu.":     "Emmanuel",
    "Viuian.":    "Viuianus",
    "Paul.":      "Paulus",
    "Salyc.":     "Salicetus",
    "Hostien.":   "Hostiensis",
    "Ancharan.":  "Ancharanus",
    "Ioann.":     "Ioannes",
    "Salic.":     "Salicetus",
    "Panormit.":  "Panormitanus",
    "Andr.":      "Andreae",
    "Innocent.":  "Innocentius",
    "Pinel.":     "Pinelus",
    "Bonaci.":    "Bonacina",
    "Angel.":     "Angelus",
    "Rosel.":     "Rosella",
    "Conrad.":    "Conradus",
    "Faust.":     "Faustus",
    "Faustus.":   "Faustus",
    "Valent.":    "Valentinus",
    "Aragon.":    "Aragonius",
    "Caiet.":     "Caietanus",
    "Bannes.":    "Bannez",
    "Hieron.":    "Hieronymus",
    "B.":         "beatus",
    "Bart.":      "Bartolus",
    "Bann.":      "Bannez",
    "Lessius.":   "Lessius",
    "Leff.":      "Lessius",
    "Manuel.":    "Manuel",
    "Gabr.":      "Gabriel",
    # Obras
    "ethic.":     "Ethica",
    "mor.":       "moralis",
    "restit.":    "restitutione",
    "restitut.":  "restitutione",
    "iust.":      "iustitia",
    "contract.":  "contractibus",
    "contractib.": "contractibus",
    "empt.":      "emptione",
    "emptione.":  "emptione",
    "peccat.":    "peccatis",
    "septem.":    "septem",
}


# Abreviaturas de autor que inician un nuevo <bibl>
AUTHOR_ABBREVS = {
    # Clásicos y patrísticos
    "Arist.", "Aristot.", "Aug.", "August.", "Th.", "Thom.", "Tho.",
    "Cic.", "Plat.", "Plut.", "Ambr.", "Hier.", "Greg.",
    "Ign.", "Tert.", "Orig.", "Bas.", "Chrys.", "D.",
    # Escolásticos
    "Nau.", "Mol.", "Molin.", "Less.", "Lessius.", "Leff.",
    "Sal.", "Salas.", "Salon.", "Couar.", "Couarr.",
    "Bonac.", "Bonacin.", "Regin.", "Reginal.", "Reginald.",
    "Azor.", "Tolet.", "Sot.", "Sotus.", "Med.", "Medin.",
    "Filliuc.", "Filliucc.", "Gabr.", "Manuel.",
    "Anton.", "Sylu.", "Angel.", "Rosel.", "Innocent.", "Ioan.", "Andr.", "Panormit.", "Salic.", "Pinel.", "Bonaci.", "Nauarr.", "Conrad.",
    "Faust.", "Faustus.", "Valent.", "Aragon.", "Caiet.",
    "Bannes.", "Bann.", "Hieron.", "B.", "Bart.", "S.", "Mai.", "Maior.", "Scot.",
    "Ledes.", "Ledesm.", "Ioan.", "Io.", "Ludou.", "Lop.",
    "Rebel.", "Rebell.", "Nauar.",
}

# Tokens que van DENTRO de un <bibl> (referencias estructurales)
BIBL_INTRA = {
    "cap.", "lib.", "q.", "n.", "nu.", "num.", "art.", "ar.", "disp.", "disput.",
    "tract.", "tit.", "dub.", "punct.", "sect.", "par.", "prop.",
    "concl.", "coroll.", "obs.", "def.", "theor.", "prol.",
    "p.", "pp.", "tom.", "vol.", "pars.", "part.",
    "var.", "verb.", "sum.", "summ.", "inst.", "instit.",
    "ethic.", "mor.", "restit.", "restitut.",
    "iust.", "contract.", "contractib.", "empt.", "emptione.",
    "peccat.", "pecca.", "septem.", "trinitate.",
    "c.", "instruct.", "dist.", "quest.", "epis.", "can.", "ciuit.", "ibid.", "mort.",
    "qu.", "dubit.",
    "reip.", "repub.", "ff.", "seqq.", "iun.", "contr.",
    # Preposiciones intra-bibl (forman parte del título de la obra)
    "de", "ad", "in", "ibi",
    # Nota: "ex" se omite — en el corpus aparece como separador (ex parte)
    # Divisiones internas de obra
    "princ.", "conc.", "controu.", "controuers.",
    "diffieul.", "difficul.", "diffic.", "ca.", "2n.",
}

# Tokens que van ENTRE <bibl> dentro del <hi> (conectores)
BIBL_INTER = {
    "ibi",
}

# Secuencias de dos tokens que actúan como conectores entre <bibl>.
# Cada entrada es una tupla (text1, text2).
BIBL_INTER_2 = {
    ("ex", "parte"),
}

# Prefijos honoríficos que preceden al nombre del autor.
# "D. Th." = Divus Thomas, "S. Aug." = Sanctus Augustinus, etc.
# Cuando el último token del bibl en construcción es un honorífico,
# el siguiente token de autor NO debe cerrar ese bibl ni abrir uno nuevo.
HONORIFIC_PREFIXES = {"D.", "S.", "B.", "V.", "P.", "Fr.", "R.", "M.", "Ioan.", "Io."}

# Nombres completos (sin punto) que actúan como inicio de <bibl>.
# Incluye word_lb (palabras partidas por guión de línea).
AUTHOR_FULL_NAMES = {
    "Philosophus",
    "Reginaldus", "Bannes", "Aragon", "Salon", "Lessius", "Salas",
    "Molina", "Navarrus", "Covarrubias", "Bonacina", "Filliucius",
    "Medina", "Azorius", "Antoninus", "Sylvester", "Conradus",
    "Sotus", "Soto", "Valentinus", "Caietanus", "Scotus", "Maior",
    "Toletus", "Gabriel", "Faustus", "Bannez", "Aragonius",
    "Rebellus", "Leffius", "Ludovicus", "Lopez", "Garzias", "Hieronymus", "Raymundus", "Bartolus",
}

PC_TYPES = {
    "-": "hyphen",
    ",": "comma", ";": "semicolon", ":": "colon",
    "?": "question", "!": "exclamation",
    "[": "bracket", "]": "bracket",
    "(": "bracket", ")": "bracket",
}

ORIG_REG = {
    "intollerabilem": "intolerabilem", "intollerabilis": "intolerabilis",
    "intollerabile": "intolerabile", "intollerabili": "intolerabili",
    "vt": "ut", "vsu": "usu", "vſu": "usu",
    "e": "ex", "E": "Ex", "è": "ex", "È": "Ex",   # variante de ex (e contra)
    "prudentivm": "prudentium",   # v por u en el impreso
    # variantes gráficas de la época (se conserva la forma impresa; el lema sale de la regularizada)
    "opportet": "oportet", "Opportet": "Oportet",
    "prætij": "pretij", "praetij": "pretij",   # grafía praetium (hipercorrección)
    "prætium": "pretium", "praetium": "pretium",
    "precium": "pretium", "precij": "pretij", "precio": "pretio",   # grafía con c
    "subbastatio": "subhastatio", "Subbastatio": "Subhastatio",   # sin h
    "Peruiani": "Peruani",   # variante gráfica (cf. Peruvianus)
    "eft": "est", "eſt": "est",
    "ſunt": "sunt", "ſed": "sed", "ſi": "si", "ſub": "sub",
    "iuſtitiam": "iustitiam", "iuſtitiae": "iustitiae",
    "indiuiſibili": "indiuisibili",
    "reſultans": "resultans", "reſultantis": "resultantis",
    "reſultantem": "resultantem", "reſultante": "resultante",
    "circūstantias": "circunstantias",
    "circūstantijs": "circunstantijs",
    "circūstantiis": "circunstantiis",
    "intrinſecum": "intrinsecum", "intrinſeci": "intrinseci",
    "intrinſeco": "intrinseco",   "intrinſecis": "intrinsecis",
    "intrinſeca": "intrinseca",   "intrinſecae": "intrinsecae",
}

# Abreviaturas que en el impreso aparecen SIN punto (seguidas de coma u
# otra puntuación): el tokenizador las ve como palabras normales, así que
# se expanden aquí. Clave = forma exacta del texto.
ABBREV_NO_DOT = {
    "Guttier": "Gutierrez",   # sin punto (43 izq)
    "l": "lege",   # sin punto (40 der)
    "ff": "Digestis",   # sin punto (40 der)
    "Nau": "Nauarrus",   # sin punto en el impreso (37 der)
    "ar": "articulo",   # sin punto en el impreso (37 der)
    "pecca": "peccatis",   # sin punto en el impreso (37 der)
    "punct": "puncto",   # punct sin punto (54 der)
    "vers": "versiculo",   # vers sin punto (54 izq)
    "DD":    "Doctores",
    "reip":  "reipublicae",
    "Reip":  "Reipublicae",
}

# Macrones que representan letras abreviadas
MACRON_MAP = {
    "ā": "am", "ē": "em", "ī": "im", "ō": "on", "ô": "on", "ū": "um",
    "Ā": "Am", "Ē": "Em", "Ī": "Im", "Ō": "On", "Ū": "Um",
}

# Tilde del impreso: equivale al macrón
MACRON_MAP.update({"ã": "am", "ẽ": "em", "ĩ": "im", "õ": "on", "ũ": "um",
                   "Ã": "Am", "Ẽ": "Em", "Ĩ": "Im", "Õ": "On", "Ũ": "Um"})

# Grafías con s larga frecuentes en impresos latinos del s. XVII
# La clave es la forma normalizada (como la devuelve Noscemus),
# el valor es la forma diplomática con ſ.
# Regla general: ſ aparece en posición inicial y medial, nunca final.
LONG_S = {
    "vers": "verſ",   # vers sin punto (abreviatura de versiculo), con ſ en el impreso
    "satisfaciat": "ſatisfaciat",   # s redonda ante f (53 der)
    "contractusm": "contractusm",   # errata del impresor, con s redonda (52 der)
    # nombres propios
    "esau":             "eſau",
    # excepciones: s redonda donde la raíz pondría ſ
    "falsò":            "falsò",
    "falso":            "falso",
    "versus":           "verſus",
    "quaest.":          "quaeſt.",
    "eisdem":            "eiſdem",
    "Eisdem":            "Eiſdem",
    "iisdem":            "iiſdem",
    "Iisdem":            "Iiſdem",
    "hisdem":            "hiſdem",
    # formas de sum/esse
    "est":              "eſt",
    "esse":             "eſſe",
    "sunt":             "ſunt",
    "sit":              "ſit",
    "sint":             "ſint",
    "sim":              "ſim",
    "sis":              "ſis",
    "esset":            "eſſet",
    "essent":           "eſſent",
    "esse":             "eſſe",
    # expresse/expressè: convención ſs (solo la primera s larga), no ſſ
    # como aplicaría por defecto la regla general ss→ſſ — confirmado
    # contra el facsímil.
    "expresse":         "expreſse",
    "expressè":         "expreſsè",
    # inesse / insunt
    "insunt":           "inſunt",
    "inest":            "ineſt",
    "indiuisibile":     "indiuiſibile",
    "indiuisibilis":    "indiuiſibilis",
    "indiuisibilem":    "indiuiſibilem",
    "indiuisibili":     "indiuiſibili",
    "indiuisibiles":    "indiuiſibiles",
    "indiuisibilium":   "indiuiſibilium",
    "indiuisibilibus":  "indiuiſibilibus",
    "indiuisibiliter":  "indiuiſibiliter",
    "inesse":           "ineſſe",
    "resultans":        "reſultans",
    "resultantis":      "reſultantis",
    "resultantem":      "reſultantem",
    "resultante":       "reſultante",
    "circūstantias":    "circūſtantias",
    "circūstantijs":    "circūſtantijs",
    "intrinsecum":      "intrinſecum",
    "intrinsecū":       "intrinſecū",
    "intrinseci":       "intrinſeci",
    "intrinseco":       "intrinſeco",
    "intrinsecis":      "intrinſecis",
    "intrinseca":       "intrinſeca",
    "intrinsecae":      "intrinſecae",
    # conjunciones/adverbios frecuentes
    "sed":              "ſed",

    # sanus y variantes
    "sanus":            "ſanus",
    "sana":             "ſana",
    "sanum":            "ſanum",
    "sani":             "ſani",
    "sano":             "ſano",
    "sanam":            "ſanam",
    "sanos":            "ſanos",
    "sanas":            "ſanas",
    "sanorum":          "ſanorum",
    "sanarum":          "ſanarum",
    "sanis":            "ſanis",
    "sane":             "ſane",
    "sanae":            "ſanæ",
    "sanitas":          "ſanitas",
    "sanitatem":        "ſanitatem",
    "sanitate":         "ſanitate",
    "sanitatis":        "ſanitatis",
    "sanitates":        "ſanitates",

    # pretiosior y variantes (s medial -> ſ)
    "pretiosior":       "pretioſior",
    "pretiosius":       "pretioſius",
    "pretiosiorem":     "pretioſiorem",
    "pretiosioris":     "pretioſioris",
    "pretiosiori":      "pretioſiori",
    "pretiosiore":      "pretioſiore",
    "pretiosiores":     "pretioſiores",
    "pretiosiora":      "pretioſiora",
    "pretiosiorum":     "pretioſiorum",
    "pretiosioribus":   "pretioſioribus",
    "si":               "ſi",
    "sic":              "ſic",
    "sicut":            "ſicut",
    "sicuti":           "ſicuti",
    "sub":              "ſub",
    "sine":             "ſine",
    "siue":             "ſiue",
    "singulis":         "ſingulis",
    "postea":           "poſtea",
    "aestimandum":      "æſtimandum",
    "aestimamus":       "æſtimamus",
    "aestimandi":       "æſtimandi",
    "aestimando":       "æſtimando",
    "aestimandus":      "æſtimandus",
    "aestimandum":      "æſtimandum",
    "aestimanda":       "æſtimanda",
    "aestimandae":      "æſtimandæ",
    "aestimandis":      "æſtimandis",
    "aestimas":         "æſtimas",
    "aestimabit":       "æſtimabit",
    "aestimabunt":      "æſtimabunt",
    "aestimabimus":     "æſtimabimus",
    "aestimabimus":     "æſtimabimus",
    "sermonem":         "ſermonem",
    "sectione":         "ſectione",
    "nostra":           "noſtra",
    "nostra":           "noſtra",
    "nostrae":          "noſtræ",
    "nostram":          "noſtram",
    "nostras":          "noſtras",
    "nostri":           "noſtri",
    "nostro":           "noſtro",
    "nostros":          "noſtros",
    "nostrum":          "noſtrum",
    "nostrorum":        "noſtrorum",
    "nostris":          "noſtris",
    "sectionem":        "ſectionem",
    "sectionis":        "ſectionis",
    "sectioni":         "ſectioni",
    "sectionibus":      "ſectionibus",
    "sectio":           "ſectio",
    "coeleste":         "cœleſte",
    "coelestis":        "cœleſtis",
    "caeleste":         "cœleſte",
    "caelestis":        "cœleſtis",
    "coelesti":         "cœleſti",
    "coelestia":        "cœleſtia",
    "coelestibus":      "cœleſtibus",
    "coelestium":       "cœleſtium",
    "instituimus":      "inſtituimus",
    "instituit":        "inſtituit",
    "instituere":       "inſtituere",
    "institui":         "inſtitui",
    "institutum":       "inſtitutum",
    "instituta":        "inſtituta",
    "instituti":        "inſtituti",
    "institutis":       "inſtitutis",
    "institutio":       "inſtitutio",
    "institutionis":    "inſtitutionis",
    "institutione":     "inſtitutione",
    "sermo":            "ſermo",
    "sermonis":         "ſermonis",
    "sermone":          "ſermone",
    "sermonibus":       "ſermonibus",
    "aestimatio":       "æſtimatio",
    "aestimationem":    "æſtimationem",
    "aestimationis":    "æſtimationis",
    "aestimatione":     "æſtimatione",
    "aestimationibus":  "æſtimationibus",
    "aestimatur":       "æſtimatur",
    "aestimari":        "æſtimari",
    "aestimare":        "æſtimare",
    "aestimanda":       "æſtimanda",
    "aestimandae":      "æſtimandæ",
    "aestimandis":      "æſtimandis",
    "aestimandum":      "æſtimandum",
    "aestimans":        "æſtimans",
    "aestimant":        "æſtimant",
    "aestimauit":       "æſtimauit",
    "aestimabat":       "æſtimabat",
    "posteaquam":       "poſteaquam",
    "singuli":          "ſinguli",
    "singulus":         "ſingulus",
    "singula":          "ſingula",
    "singularis":       "ſingularis",
    "singulare":        "ſingulare",
    "singularibus":     "ſingularibus",
    "singulariter":     "ſingulariter",
    "sibi":             "ſibi",
    "seu":              "ſeu",
    "satis":            "ſatis",
    "semper":           "ſemper",
    "solum":            "ſolum",
    "solus":            "ſolus",
    "sola":             "ſola",
    "solo":             "ſolo",
    "solam":             "ſolam",
    "solae":             "ſolae",
    "soli":              "ſoli",
    "solos":             "ſolos",
    "solas":             "ſolas",
    "solorum":           "ſolorum",
    "solarum":           "ſolarum",
    "super":            "ſuper",
    # términos jurídico-escolásticos de Oñate
    "secundum":         "ſecundum",
    "secundū":          "ſecundū",
    "sequendum":        "ſequendum",
    "secundam":         "ſecundam",
    "secundo":          "ſecundo",
    "secundò":          "ſecundò",
    "sequi":            "ſequi", 
    "status":           "ſtatus",
    "statuerc":         "ſtatuere",
    "statuere":         "ſtatuere",
    "stricta":          "ſtricta",
    "stricte":          "ſtricte",
    "significatione":   "ſignificatione",
    "sariae":           "ſariæ",
    "subintrat":        "ſubintrat",
    "sciremus":         "ſciremus",
    "scientes":         "ſcientes",
    "sumitur":          "ſumitur",
    "sumuntur":         "ſumuntur",
    "sumunt":           "ſumunt",
    "sumit":            "ſumit",
    "sumimus":          "ſumimus",
    "sumere":           "ſumere",
    "sumi":             "ſumi",
    "sumpta":           "ſumpta",
    "sumpti":           "ſumpti",
    "sumptu":           "ſumptu",
    "sumptum":          "ſumptum",
    "sumptus":          "ſumptus",
    "sumptos":          "ſumptos",
    "sumptas":          "ſumptas",
    "sumptas":          "ſumptas",
    "sumendo":          "ſumendo",
    "sumendae":         "ſumendæ",
    "sumendum":         "ſumendum",
    "sumendis":         "ſumendis",
    "summus":           "ſummus",
    "summi":            "ſummi",
    "summo":            "ſummo",
    "summos":           "ſummos",
    "summum":           "ſummum",
    "summe":            "ſumme",
    "summa":            "ſumma",
    "superiorum":       "ſuperiorum",
    "supponuntur":      "ſupponuntur",
    "iustitiam":        "iuſtitiam",
    "iustitiae":        "iuſtitiae",
    "iustitia":         "iuſtitia",
    "indiuisibili":     "indiuiſibili",
    "indiuisibilis":    "indiuiſibilis",
    "estimatio":        "æſtimatio",
    "aestimatio":       "æſtimatio",
    "mensura":          "menſura",
    "permutationem":    "permutationem",
    "siseruus":         "ſiſeruus",
    "saltem":           "ſaltem",
    "subijt":           "ſubijt",
    "subiit":           "ſubiit",
    "subire":           "ſubire",
    "subeunt":          "ſubeunt",
    "subeuntem":        "ſubeuntem",
    "subit":            "ſubit",
    "subiisse":         "ſubiſſe",
    "sumus":            "ſumus",
    "possumus":         "poſſumus",
    "posset":           "poſſet",
    "possent":          "poſſent",
    "possim":           "poſſim",
    "possint":          "poſſint",
    "possem":           "poſſem",
    "obserua":          "obſerua",
    "consistere":       "conſiſtere",
    "consueuerunt":     "conſueuerunt",
    "consuetudine":     "conſuetudine",
    "consequaris":      "conſequaris",
    "constituitur":     "conſtituitur",
    "consensus":        "conſenſus",
    "conclusa":         "concluſa",
    "casu":             "caſu",  
    "censetur":         "cenſetur",
    "cuiusque":         "cuiuſque",
    "dispensatio":      "diſpenſatio",
    "dispositio":       "diſpoſitio",
    "distinctio":       "diſtinctio",
    "discedere":        "diſcedere", 
    "quaestioni":       "quæſtioni",
    "quaestionem":      "quæſtionem",
    "quaestio":         "quæſtio",
    "praestatio":       "præſtatio",
    "praescribit":      "præſcribit",
    "praesumptio":      "præſumptio",
    "substantia":       "ſubſtantia",
    "subiectum":        "ſubiectum",
    "subrepere":        "ſubrepere",
    "sufficit":         "ſufficit",
    "supponit":         "ſupponit",
    "supponitur":       "ſupponitur",
    "suppono":          "ſuppono",
    "supponimus":       "ſupponimus",
    "supponunt":        "ſupponunt",
    "suppositum":       "ſuppoſitum",
    "suppositio":       "ſuppoſitio",
    "suppositionem":    "ſuppoſitionem",
    "suppositionis":    "ſuppoſitionis",
    "species":          "ſpecies",
    "speciem":          "ſpeciem",
    "specifice":        "ſpecifice",
    "stracta":         "ſtracta",
    "restitutio":       "reſtitutio",
    "restitutionis":    "reſtitutionis",
    "restituit":        "reſtituit",
    "respondeam":       "reſpondeam",
    "expositores":      "expoſitores",
    "institutio":       "inſtitutio",
    "institutum":       "inſtitutum",
    "immensam":         "immenſam",
    "iustum":           "iuſtum",
    # abreviaturas de iustus/iustitia con s larga
    "iust.":            "iuſt.",
    "iustam":           "iuſtam",
    "iustus":           "iuſtus",
    "iusta":            "iuſta",
    "iusti":            "iuſti",
    "iustis":           "iuſtis",
    "iusto":            "iuſto",
    "iustos":           "iuſtos",
    "iustorum":         "iuſtorum",
    "iuste":            "iuſte",
    "iustè":            "iuſtè",
    "iniustum":         "iniuſtum",
    # pretium supremum / infimum (latitud del precio justo)
    "supremum":         "ſupremum",
    "supremus":         "ſupremus",
    "suprema":          "ſuprema",
    "supremae":         "ſupremae",
    "supremam":         "ſupremam",
    "supremi":          "ſupremi",
    "supremo":          "ſupremo",
    "supremis":         "ſupremis",
    "supremorum":       "ſupremorum",
    "satisfactio":      "ſatisfactio",
    "satisfacit":       "ſatisfacit",
    "stipulatio":       "ſtipulatio",
    "probatissimam":    "probatiſſimam",
    "probatissima":     "probatiſſima",
    "vnusquisque":      "vnuſquiſque",
    "vniuscuiusque":    "vniuſcuiuſque",
    "vniuscuiusq;":       "vniuſcuiuſq;",
    "expēsæ":           "expēſæ",   # = expensae (macrón + s larga)
    "expēsae":          "expēſæ",   # ídem, staging con ae
    "uniuscuiusque":    "uniuſcuiuſque",
    "vnusquisq;":         "vnuſquiſq;",
    "Ledes.":              "Ledeſ.",
    "ledes.":              "ledeſ.",
    "arist.":              "Ariſt.",
    "aristot.":            "Ariſtot.",
    "sum.":               "ſum.",
    "summ.":              "ſumm.",
    "Sum.":               "Sum.",
    "restit.":            "reſtit.",
    "less.":              "leſſ.",   # Lessius (abreviatura)
    "conclus.":           "concluſ.",
    "terrasq;":           "terraſq;",
    "quest.":             "queſt.",  # quaestio (abreviatura)
    "epis.":              "epiſ.",   # epistola (abreviatura)
    "deest":             "deeſt",
    "deesse":            "deeſſe",
    "deesset":           "deeſſet",
    "deessent":          "deeſſent",
    "glos.":              "gloſ.",   # glossa (abreviatura)
    "Restit.":            "Reſtit.",
    "scutus":             "ſcutus",
    "suos":               "ſuos",
    "Suos":               "Suos",
    "suas":               "ſuas",
    "Suas":               "Suas",
    "suam":               "ſuam",
    "Suam":               "Suam",
    "suum":               "ſuum",
    "Suum":               "Suum",
    "suo":                "ſuo",
    "Suo":                "Suo",
    "sua":                "ſua",
    "Sua":                "Sua",
    "suae":               "ſuae",
    "Suae":               "Suae",
    "sui":                "ſui",
    "Sui":                "Sui",
    "transgredi":         "tranſgredi",
    "opusc.":             "opuſc.",
    "oppositam":          "oppoſitam",
    "sententiam":         "ſententiam",
    "ista":               "iſta",
    "Ista":               "Iſta",
    "istam":              "iſtam",
    "Istam":              "Iſtam",
    "istud":              "iſtud",
    "Istud":              "Iſtud",
    "iste":               "iſte",
    "Iste":               "Iſte",
    "isti":               "iſti",
    "Isti":               "Iſti",
    "isto":               "iſto",
    "Isto":               "Iſto",
    "istis":              "iſtis",
    "Istis":              "Iſtis",
    "istas":              "iſtas",
    "Istas":              "Iſtas",
    "istos":              "iſtos",
    "Istos":              "Iſtos",
    "Sententiam":         "Sententiam",
    "sententia":          "ſententia",
    "Sententia":          "Sententia",
    "sententiae":         "ſententiae",
    "Sententiae":         "Sententiae",
    "sententiarum":       "ſententiarum",
    "sententiis":         "ſententiis",
    "sententias":         "ſententias",
    "Oppositam":          "Oppoſitam",
    "opposita":           "oppoſita",
    "Opposita":           "Oppoſita",
    "oppositum":          "oppoſitum",
    "Oppositum":          "Oppoſitum",
    "oppositi":           "oppoſiti",
    "Oppositi":           "Oppoſiti",
    "opposito":           "oppoſito",
    "Opposito":           "Oppoſito",
    "oppositos":          "oppoſitos",
    "oppositas":          "oppoſitas",
    "oppositio":          "oppoſitio",
    "oppositionis":       "oppoſitionis",
    "oppositionem":       "oppoſitionem",
    "transgredior":       "tranſgredior",
    "transgreditur":      "tranſgreditur",
    "transgrediuntur":    "tranſgrediuntur",
    "suos":               "ſuos",
    "Suos":               "Suos",
    "suas":               "ſuas",
    "Suas":               "Suas",
    "suam":               "ſuam",
    "Suam":               "Suam",
    "suum":               "ſuum",
    "Suum":               "Suum",
    "suo":                "ſuo",
    "Suo":                "Suo",
    "sua":                "ſua",
    "Sua":                "Sua",
    "suae":               "ſuae",
    "Suae":               "Suae",
    "sui":                "ſui",
    "Sui":                "Sui",
    "scutus":             "ſcutus",
    "versatur":         "verſatur",
    # sanctus y derivados
    "sanctitatem":      "ſanctitatem",
    "sanctitas":        "ſanctitas",
    "sanctitate":       "ſanctitate",
    "sanctitatis":      "ſanctitatis",
    "sanctum":          "ſanctum",
    "sancta":           "ſancta",
    "sanctus":          "ſanctus",
    "sancti":           "ſancti",
    "sancte":           "ſancte",
    # sequor/consequor y derivados
    "consequaris":      "conſequaris",
    "consequitur":      "conſequitur",
    "consequens":       "conſequens",
    "consequenter":     "conſequenter",
    "sequitur":         "ſequitur",
    "sequatur":         "ſequatur",
    # scientia y derivados
    "scientia":         "ſcientia",
    "scientiam":        "ſcientiam",
    "scientiae":        "ſcientiae",
    "scilicet":         "ſcilicet",
    # solutio y derivados
    "sol":               "ſol",
    "solis":             "ſolis",
    "solem":             "ſolem",
    "solutio":          "ſolutio",
    "solutionem":       "ſolutionem",
    "soluti":           "ſoluti",
    "solvit":           "ſoluit",
    "solvitur":         "ſoluitur",
    # stare/statuo
    "stare":            "ſtare",
    "stat":             "ſtat",
    "statim":           "ſtatim",
    "statuit":          "ſtatuit",
    "statuunt":         "ſtatuunt",
    "statuimus":        "ſtatuimus",
    "statuerunt":       "ſtatuerunt",
    "statutum":         "ſtatutum",
    "statuta":          "ſtatuta",
    # sensus y derivados
    "sensum":           "ſenſum",
    "sensus":           "ſenſus",
    "sensu":            "ſenſu",
    "sensum":           "ſenſum",
    # similis y derivados
    "similiter":        "ſimiliter",
    "similis":          "ſimilis",
    "simile":           "ſimile",
    # supra/super
    "supra":            "ſupra",
    "supradicto":       "ſupradicto",
    "supradicta":       "ſupradicta",
    # suum/suus
    "suum":             "ſuum",
    "suus":             "ſuus",
    "sua":              "ſua",
    "suam":             "ſuam",
    "sui":              "ſui",
    "suo":              "ſuo",
    "suae":             "ſuæ",
    "suis":             "ſuis", 
    # pronombres y formas breves frecuentes
    "se":               "ſe",
    "ipsis":            "ipſis",
    "usu":              "uſu",
    "quasi":            "quaſi",
    # formas verbales frecuentes
    "potest":           "poteſt",
    "consurgit":        "conſurgit",
    "consurgere":       "conſurgere",
    # autores: Faustus / Faustinus
    "faustus":          "fauſtus",
    "Faustinus":        "Fauſtinus",
    "faustinus":        "fauſtinus",
    "Faustini":         "Fauſtini",
    "faustini":         "fauſtini",
    "Faustinum":        "Fauſtinum",
    "faustinum":        "fauſtinum",
    "Faustino":         "Fauſtino",
    "faustino":         "fauſtino",
    "Faust.":           "Fauſt.",
    "faust.":           "fauſt.",
    "Faustini":         "Fauſtini",
    "Faustinum":        "Fauſtinum",
    "Faustino":         "Fauſtino",
    # consuetudo y flexiones no cubiertas por la entrada exacta
    "consuetudinis":    "conſuetudinis",
    "consuetudini":     "conſuetudini",
    "consuetudinum":    "conſuetudinum",
    "consuetudines":    "conſuetudines",
    # diuersus y flexiones
    "diuersus":         "diuerſus",
    "diuersa":          "diuerſa",
    "diuersum":         "diuerſum",
    "diuersi":          "diuerſi",
    "diuerso":          "diuerſo",
    "diuersam":         "diuerſam",
    "diuersos":         "diuerſos",
    "diuersas":         "diuerſas",
    "diuersorum":       "diuerſorum",
    "diuersarum":       "diuerſarum",
    "diuersis":         "diuerſis",
    "diuerse":          "diuerſe",
    # indiuersus y flexiones (in- + diuersus)
    "indiuersus":       "indiuerſus",
    "indiuersa":        "indiuerſa",
    "indiuersum":       "indiuerſum",
    "indiuersi":        "indiuerſi",
    "indiuerso":        "indiuerſo",
    "indiuersam":       "indiuerſam",
    "indiuersos":       "indiuerſos",
    "indiuersas":       "indiuerſas",
    "indiuersorum":     "indiuerſorum",
    "indiuersarum":     "indiuerſarum",
    "indiuersis":       "indiuerſis",
    "indiuerse":        "indiuerſe",
    # respiciens (part. pres. de respicere) y flexiones
    "respiciens":       "reſpiciens",
    "respicientem":     "reſpicientem",
    "respicientis":     "reſpicientis",
    "respicienti":      "reſpicienti",
    "respiciente":      "reſpiciente",
    "respicientes":     "reſpicientes",
    "respicientium":    "reſpicientium",
    "respicientibus":   "reſpicientibus",
    # conclusio y flexiones
    "conclusio":        "concluſio",
    "conclusionis":     "concluſionis",
    "conclusioni":      "concluſioni",
    "conclusionem":     "concluſionem",
    "conclusione":      "concluſione",
    "conclusiones":     "concluſiones",
    "conclusionum":     "concluſionum",
    "conclusionibus":   "concluſionibus",
    "diuersitas":       "diuerſitas",
    "diuersitatem":     "diuerſitatem",
    "diuersitate":      "diuerſitate",
    # persona y flexiones
    "persona":          "perſona",
    "personam":         "perſonam",
    "personae":         "perſonae",
    "personarum":       "perſonarum",
    "personis":         "perſonis",
    "personas":         "perſonas",
    "persone":          "perſone",
    # usura / vsura y flexiones
    "usura":            "uſura",
    "usurae":           "uſurae",
    "usuram":           "uſuram",
    "usurarum":         "uſurarum",
    "usuris":           "uſuris",
    "usuras":           "uſuras",
    "vsura":            "vſura",
    "vsurae":           "vſurae",
    "vsuram":           "vſuram",
    "vsurarum":         "vſurarum",
    "vsuris":           "vſuris",
    "vsuras":           "vſuras",
    "vsu":              "vſu",
    # usus/vsus — declinación completa (4ª decl.) en ambas grafías
    "vsus":             "vſus",       # nom./gen. sg. & acc. pl.
    "vsui":             "vſui",       # dat. sg.
    "vsum":             "vſum",       # acc. sg.
    "vsuum":            "vſuum",      # gen. pl.
    "vsibus":           "vſibus",     # dat./abl. pl.
    "usus":             "uſus",
    "usui":             "uſui",
    "usum":             "uſum",
    "usuum":            "uſuum",
    "usibus":           "uſibus",
    # praesens / præsens y flexiones
    "praesenti":        "præſenti",
    "praesens":         "præſens",
    "praesentem":       "præſentem",
    "praesentis":       "præſentis",
    "praesentia":       "præſentia",
    "praesentiam":      "præſentiam",
    "praesentibus":     "præſentibus",
    # inspicere y compuestos
    "inspiciendum":     "inſpiciendum",
    "inspicere":        "inſpicere",
    "inspicit":         "inſpicit",
    "inspicitur":       "inſpicitur",
    # existere y flexiones
    "existente":        "exiſtente",
    "existens":         "exiſtens",
    "existentem":       "exiſtentem",
    "existentis":       "exiſtentis",
    "existentia":       "exiſtentia",
    "existentiam":      "exiſtentiam",
    "existentibus":     "exiſtentibus",
    "existit":          "exiſtit",
    "existunt":         "exiſtunt",
    # generosus y flexiones
    "generosus":        "generoſus",
    "generosa":         "generoſa",
    "generosi":         "generoſi",
    "generoso":         "generoſo",
    "generosam":        "generoſam",
    "generosos":        "generoſos",
    "generosis":        "generoſis",
    "generose":         "generoſe",
    # splendidus y flexiones
    "splendidus":       "ſplendidus",
    "splendida":        "ſplendida",
    "splendidae":       "ſplendidæ",
    "splendidi":        "ſplendidi",
    "splendidum":       "ſplendidum",
    "splendide":        "ſplendide",
    # idest
    "idest":            "ideſt",
    # circumstantia y flexiones (incluye grafía con j del s. XVII)
    "circumstantia":    "circumſtantia",
    "circumstantiam":   "circumſtantiam",
    "circumstantiae":   "circumſtantiae",
    "circumstantiarum": "circumſtantiarum",
    "circumstantiis":   "circumſtantiis",
    "circumstantias":   "circumſtantias",
    "circumstantijs":   "circumſtantijs",
    # repraesentation- / repræsentatio
    "repraesentatio":   "repræſentatio",
    "repraesentationem":"repræſentationem",
    "repraesentationis":"repræſentationis",
    "repraesentat":     "repræſentat",
    "repraesentare":    "repræſentare",
    # magisterium (también cubierto parcialmente por la raíz magistr-)
    "magisterium":      "magiſterium",
    "magisterii":       "magiſterii",
    "magisterio":       "magiſterio",
    # nisi
    "nisi":             "niſi",
    # diuisio y flexiones
    "diuisio":          "diuiſio",
    "diuisionem":       "diuiſionem",
    "diuisionis":       "diuiſionis",
    "diuisione":        "diuiſione",
    "diuisi":           "diuiſi",
    "diuisus":          "diuiſus",
    "diuisum":          "diuiſum",
    "diuisa":           "diuiſa",
    # sufficiens y flexiones (sufficit ya cubierto)
    "sufficiens":       "ſufficiens",
    "sufficientem":     "ſufficientem",
    "sufficientis":     "ſufficientis",
    "sufficienter":     "ſufficienter",
    "sufficientia":     "ſufficientia",
    "sufficientiam":    "ſufficientiam",
    # quaestio: flexiones adicionales (quaestio/i/em ya cubiertas)
    "quaestionis":      "quæſtionis",
    "quaestione":       "quæſtione",
    "quaestionum":      "quæſtionum",
    "quaestiones":      "quæſtiones",
    "quaestionibus":    "quæſtionibus",
    # huiusmodi
    "huiusmodi":        "huiuſmodi",
    "eiusmodi":         "eiuſmodi",
    # decrescere y flexiones
    "decrescere":       "decreſcere",
    "decrescit":        "decreſcit",
    "decrescunt":       "decreſcunt",
    "decrescens":       "decreſcens",
    # excrescere y flexiones
    "excrescere":       "excreſcere",
    "excrescit":        "excreſcit",
    "excrescunt":       "excreſcunt",
    "excrescens":       "excreſcens",
    "excrescebat":      "excreſcebat",
    "excresceret":      "excreſceret",
    "excrescat":        "excreſcat",
    "excrescent":       "excreſcent",

    # Abreviaturas con s larga (forma diplomática de la abreviatura)
    "disp.":            "diſp.",
    "disput.":          "diſput.",
    "sect.":            "ſect.",
    "subsect.":         "ſubſect.",
    "assert.":          "aſſert.",
    "assert":           "aſſert",
    "disp":             "diſp",
    "disput":           "diſput",
    "sect":             "ſect",
    # Compuestos con -cumque
    "cuiuscumque":        "cuiuſcumque",
    "quibuscumque":       "quibuſcumque",
    "huiusce":            "huiuſce",
    "easdem":             "eaſdem",
    "eosdem":             "eoſdem",
    "eiusdem":            "eiuſdem",
    "ansa":               "anſa",
    "ansam":              "anſam",
    "ansae":              "anſæ",
    "ansas":              "anſas",
    "ansarum":            "anſarum",
    "ansis":              "anſis",
}

# Raíces diplomáticas: si la forma normalizada *contiene* la subcadena clave,
# se sustituye por el valor diplomático. Cubre todos los casos morfológicos
# sin tener que enumerar cada forma.
# Orden importante: raíces más largas primero para evitar solapamientos.
LONG_S_ROOTS = [
    # administr- antes que ministr- y magistr-
    ("administr",  "adminiſtr"),  # administratio, administratorem…
    ("ministr",    "miniſtr"),    # ministrare, ministrat…
    ("minist",     "miniſt"),     # minister, ministerium, ministerio…
    ("magistr",    "magiſtr"),    # magistratus, magistratum, magistratui…
    ("registr",    "regiſtr"),    # registrum, registri…
    ("illustr",    "illuſtr"),    # illustris, illustrem…
    ("industri",   "induſtri"),   # industria, industriam…
    ("monstrat",   "monſtrat"),   # demonstratio, monstrat…
    ("demonstrat", "demonſtrat"),
    ("construc",   "conſtruc"),   # constructio…
    ("instruct",   "inſtruct"),   # instructio, instructus…
    ("restrict",   "reſtrict"),   # restrictio…
    ("distrinct",  "diſtrinct"),  # distinctio ya en LONG_S; cubre distrinctus…
    ("constr",     "conſtr"),     # constrictus, constringo…
    ("stric",      "ſtric"),      # stricte, strictè, stricta, strictius, strictissime…
    # nuevas raíces
    ("mensur",     "menſur"),     # mensura, commensurare, commensurationem…
    ("conscient",  "conſcient"),  # conscientia, conscientiam, conscientiae…
    ("aestimat",   "æſtimat"),    # aestimatione, aestimationem, aestimationis…
    ("aestim",     "aeſtim"),     # aestimantes, aestimant y cualquier forma no cubierta arriba
    ("rigoros",    "rigoroſ"),    # rigorosi, rigorosus, rigorosa…
    ("respons",    "reſponſ"),    # responsio, responsionum, responsum… (antes que resp)
    ("aduers",     "aduerſ"),     # aduersari, aduersus, aduersa…
    ("advers",     "adverſ"),
    ("opusc",      "opuſc"),      # opusc., opusculum, opuscula…
    ("vsurp",      "vſurp"),      # vsurpatur, vsurpatum, vsurpare…
    ("usurp",      "uſurp"),
    # cons- general (va al final: actúa solo si ninguna raíz más específica coincidió)
    ("suprem",      "ſuprem"),      # supremum, supremus, suprema… (pretium supremum)
    ("suprem",      "ſuprem"),      # supremum, supremus, suprema… (pretium supremum)
    ("suprem",      "ſuprem"),      # supremum, supremus, suprema… (pretium supremum)
    ("cresc",      "creſc"),       # excrescere, decrescere, accrescere, increscere…
    ("sist",       "ſiſt"),        # consistit, subsistit, insistit, persistit…
    ("proposit",   "propoſit"),    # proposita, propositum, propositi, propositis…
    ("circumstant", "circumſtant"),  # circumstantij y formas no listadas
    ("circunstant", "circunſtant"),
    ("circust",     "circuſt"),      # errata del impreso (circustantiæ)  # circunstantias, circunstantiarum…
    ("excus",       "excuſ"),         # excusari, excusat, excusatio…
    ("supposit",    "ſuppoſit"),   # suppositione, suppositiones… (antes que posit)
    ("suppon",      "ſuppon"),     # supponit, supponendum…
    ("posit",       "poſit"),          # posita, positum, positio… (excl. opp-, supp- ya en LONG_S)
    ("diuis",      "diuiſ"),       # diuisibilis, diuisibile, diuisibili… (indiuis- ya en LONG_S)
    ("salu",       "ſalu"),          # saluandorum, saluare, saluatio…
    ("seclu",      "ſeclu"),       # seclusa, seclusum, seclusus…
    ("exist",     "exiſt"),     # existimo, existimans, existimat…
    ("seque",     "ſeque"),     # sequendam, sequentem, sequendos…
    ("suad",      "ſuad"),      # suadent, suadet, suadere…
    ("interes",   "intereſ"),   # interest, interesse…
    ("fals",      "falſ"),      # falsa, falsum, falsi, falsus…
    ("praescr",   "præſcr"),    # praescriptione, praescriptio, praescribere…
    ("vsuc",      "vſuc"),      # vsucapione, vsucapio…
    ("sont",      "ſont"),      # sontem, sontes…
    ("absol",     "abſol"),     # absoluit, absolvit, absolutio…
    ("profest",   "profeſt"),   # profestum, profestis…
    ("sci",       "ſci"),       # scientis, scienter… (scientia ya en LONG_S)
    ("persp",      "perſp"),      # perspicerent, perspicere, perspicis…
    ("resc",       "reſc"),       # rescindendos, rescindere, rescinde…
    ("restit",     "reſtit"),     # restitutionem, restitutioni, restitutione…
    ("asc",        "aſc"),        # ascendere, ascendendi, ascensus…
    ("exquis",     "exquiſ"),     # exquisitarum, exquisitus…
    ("resp",       "reſp"),       # respondetur, respondet…
    ("expens",     "expenſ"),     # expensas, expensarum…
    ("appos",      "appoſ"),      # apposuit, appositus…
    ("manifest",   "manifeſt"),   # manifestum, manifesta, manifestus…
    ("iniust",     "iniuſt"),     # iniustitiam, iniustitia, iniustitiae…
    ("statu",      "ſtatu"),      # statuitur, statuit, statutum, statuta…
    ("gloss",      "gloſſ"),      # gloss., glossae, glossator…
    ("scop",       "ſcop"),       # scopulos, scopulus, scopuli…
    ("sufful",     "ſufful"),     # suffulta, suffulcit, suffulcire…
    ("transm",     "tranſm"),     # transmittit, transmittere, transmisit…
    ("transil",   "tranſil"),     # transiliant, transilire…
    ("perpens",   "perpenſ"),     # perpensis, perpensa, perpensum…
    ("transcend", "tranſcend"),   # transcendit, transcendere, transcendens, transcendentia…
    ("superflu",   "ſuperflu"),   # superfluus, superfluae, superfluitas…
    ("pretios",    "pretioſ"),    # pretiosus, pretiosas, pretiosum…
    ("vitios",     "vitioſ"),     # vitiosus, vitiosam…
    ("uitios",     "uitioſ"),
    ("musc",       "muſc"),       # musca, muscae, musculus…
    ("subst",      "ſubſt"),      # substantiae, substantia…
    ("sub",        "ſub"),        # subijt, subiit, subit, subire…
    ("spirit",     "ſpirit"),     # spiritualibus, spiritualis, spiritus, spirituum…
    ("sume",       "ſume"),       # sumendum, sumere, sumens…
    ("exclus",     "excluſ"),      # exclusa, exclusum, exclusi…
    ("inters",     "interſ"),      # interse
    ("controuers", "controuerſ"),  # controuers.
    ("conclus",    "concluſ"),     # conclus.
    ("diseut",     "diſeut"),      # diseut.
    ("distant",    "diſtant"),     # distantia, distantiam, distantiarum…
    ("dist",       "diſt"),         # distet, distat, distare…
    ("pensit",     "penſit"),      # pensitari, pensitat…
    ("ips",        "ipſ"),          # ipse, ipsa, ipsum, ipsi, ipsis, ipso…
    ("cons",       "conſ"),        # consurgit, consuetudo, consensus…
    ("resolu",     "reſolu"),     # resoluitur, resoluit, resoluendo, resoluta…
    ("postpon",    "poſtpon"),    # postponimus, postponit, postponendum, postponere…
    ("obseru",     "obſeru"),     # obseruata, obseruat, obseruatur, obseruans, obseruare…
    ("stater",     "ſtater"),     # stateris, statera, staterae, staterarum…
    ("special",    "ſpecial"),    # specialis, specialiter, specialissime, specialitas…
    ("vniuers",    "vniuerſ"),    # vniuersalis, vniuersaliter, vniuersitas, vniuersum…
    ("august",     "auguſt"),     # Augustinus, Augustini, Augustino, Augustinianus…
    ("sanct",      "ſanct"),      # sanctissime y cualquier forma no cubierta en las entradas exactas
    ("desud",      "deſud"),      # desudabit, desudat, desudare, desudavit, desudans…
    ("disput",     "diſput"),     # disputationis, disputatio, disputationem, disputare, disputans…
    ("testator",   "teſtator"),   # testatoris, testatori, testatorem, testatore, testatores…
    ("seru",       "ſeru"),       # seruum, seruus, seruo, seruorum, seruitium, seruire…
    ("script",     "ſcript"),     # scriptum, scriptus, scriptio, scriptura…
    ("scrib",      "ſcrib"),      # scribit, scribere, scribens, scribendum…
    ("illaes",     "illæſ"),      # illaesa, illaesus, illaesum, illaesi, illaesae…
    ("possess",    "poſſeſſ"),    # possessore, possessor, possessorem, possessio, possessus…
    ("frustr",     "fruſtr"),     # frustra, frustror, frustratur, frustratio, frustrari…
    ("praesent",   "præſent"),    # praesenti, repraesentatio, repraesentare…
    ("splend",     "ſplend"),      # splendidus, splendida, splendidae, splendorem…
    ("vest",       "veſt"),
    ("super",      "ſuper"),
    ("trans",      "tranſ"),
    ("solut",      "ſolut"),
    ("vsque",      "vſque"),      # vsque, quovsque, hucvsque…
    ("usque",      "uſque"),
    ("compens",    "compenſ"),
    ("caus",       "cauſ"),
    ("iust",       "iuſt"),
    ("recus",      "recuſ"),
    ("casu",       "caſu"),       # casum, casus, casui, casuum…
    ("casib",      "caſib"),
    ("descen",     "deſcen"),
    ("hisp",       "hiſp"),
    ("vilesc",     "vileſc"),
    ("instan",     "inſtan"),
    ("sequu",      "ſequu"),
    ("result",     "reſult"),
    ("notesc",     "noteſc"),
    ("gnosc",      "gnoſc"),
    ("solù",       "ſolù"),    # solùm
    ("quęst",      "quęſt"),   # quęstu
    ("quaest",     "quæſt"),   # quaestu, quaestio
    ("sper",       "ſper"),    # speret, sperare…
    ("expos",      "expoſ"),      # exposuerunt, expositi, expositio…
    ("stren",      "ſtren"),      # strenuè, strenuus…
    ("expēs",      "expēſ"),      # expēsas (expensas, abreviado)
    ("asport",     "aſport"),     # asportare, asportandis…
    ("obsid",      "obſid"),      # obsidio, obsideo…
    ("steril",     "ſteril"),     # sterilis, sterilitas…
    ("pest",       "peſt"),       # pestis, pestilentia…
    ("iurios",     "iurioſ"),     # iniuriosus, iniuriosam…
    ("seric",      "ſeric"),      # sericis, sericum (seda)
    ("sole",       "ſole"),       # soleat, solet, solent, solere…
    ("solit",      "ſolit"),      # solitus, solitum…
    ("singul",     "ſingul"),     # singulorum, singularum, singulos…
    ("pensa",      "penſa"),      # pensantur, pensare, pensatur…      # dignoscere, cognoscere, agnoscere…     # innotescat, innotescere, notescit…     # resultat, resultare, resultans…      # sequuntur, sequutus…     # instantia, instans, instanter…     # vilescere, vilescunt, vilescit…       # Hispani, Hispania, Hispanorum…     # descendere, descendendo, descensus…      # casibus      # recusare, recusarent, recusatio…       # iustit., iustus, iustitia… (general)       # causa, causam, causis, causare…    # compensatio, compensare…      # usque, quousque, hucusque…      # solutis, soluta, solutum…      # transportent, transferre… (general)
    ("vers",       "verſ"),       # versus, versatur, conuersio… (general)
    ("uers",       "uerſ"),       # grafía con u: conuersatio…      # superare, superat, insuper… (general, al final)        # vestis, vestimentum, vestitus, vestiarium…
]

# ss medial → ſſ: aplica cuando ss no está en posición final absoluta
# (en latín del s. XVII las dos eses en posición medial son siempre largas)
_LONG_SS_RE = re.compile(r'ss(?=\w)', re.IGNORECASE)


def _apply_long_s_roots(text: str) -> str | None:
    """
    Regla de posición de la s larga, comprobada en este impreso (98,5 % de
    coincidencia con las columnas revisadas a mano):
      - ſ a principio y en medio de palabra (también ante f: tranſfundit);
      - s redonda solo a final de palabra;
      - ante el punto de una abreviatura la palabra sigue: ſ (verſ., gloſ.).
    Las excepciones van en LONG_S (forma completa) o con [-palabra] en el
    staging; ambas se consultan antes que esta función. La S mayúscula no
    cambia. Devuelve la forma diplomática si hay cambio, o None.
    """
    out = []
    for i, c in enumerate(text):
        if c == "s":
            sig = text[i + 1] if i + 1 < len(text) else ""
            final = sig == "" or (not sig.isalpha() and sig != ".")
            out.append("s" if final else "ſ")
        else:
            out.append(c)
    result = "".join(out)
    return result if result != text else None

def apply_long_s_to_split(left: str, right: str):
    """
    Aplica LONG_S (y como fallback LONG_S_ROOTS) a una palabra partida
    entre dos columnas. Reconstruye la palabra completa, busca la forma
    diplomática con ſ y distribuye las grafías entre left y right
    según la longitud original.
    Devuelve (orig_left, orig_right) o (None, None) si no hay cambio.
    """
    full = left + right
    key  = full.lower()
    if key in LONG_S:
        orig_full = LONG_S[key]
    else:
        orig_full = _apply_long_s_roots(full)
        if orig_full is None:
            return None, None
    if full and full[0].isupper():
        orig_full = orig_full[0].upper() + orig_full[1:]
    if orig_full == full:
        return None, None
    return orig_full[:len(left)], orig_full[len(left):]


# Grafemas originales del s. XVII que se sustituyen uno a uno
ORIG_CHARS = {
    "ſ": "s", "æ": "ae", "Æ": "Ae", "œ": "oe", "Œ": "Oe", "ę": "ae", "Ę": "Ae",
}


def classify_tag(text: str, expansion: str) -> str:
    """
    Devuelve 'abbr' u 'orig' para un par (texto_original, expansion).

    Regla 1 — termina en punto → abbr
      reip.  lib.  cap.  D.  n.
    Regla 2 — contiene macron → abbr
      pretiū (ū=m), omniū, definiū
    Regla 3 — expansión bastante más larga → abbr
      reip(5) → reipublicae(11): diferencia > 3
    Regla 4 — solo sustitución de grafemas conocidos → orig
      poteſtatem → potestatem  (ſ→s)
      æqualiter  → aequaliter  (æ→ae)
      vt         → ut          (v→u)
    """
    if not expansion:
        return "orig"  # sin expansión, tratar como orig

    # Caso especial: & siempre es abbr
    if text.strip() in ("&", "&amp;"):
        return "abbr"

    # Regla 1: termina en punto o semicolon → abbr
    if text.rstrip().endswith(".") or text.rstrip().endswith(";"):
        return "abbr"

    # Regla 2: contiene macron → abbr
    if any(c in text for c in MACRON_MAP):
        return "abbr"

    # Regla 3: expansión sustancialmente más larga → abbr
    # (diferencia > 3 caracteres, excluyendo puntuación)
    t_clean = text.rstrip(".")
    if len(expansion) - len(t_clean) > 3:
        return "abbr"

    # Regla 4: comprobar si es pura sustitución de grafemas
    # Normalizar el texto con sustituciones de grafemas y macrones
    normalized = text
    for orig_char, reg_char in ORIG_CHARS.items():
        normalized = normalized.replace(orig_char, reg_char)
    for macron, letters in MACRON_MAP.items():
        normalized = normalized.replace(macron, letters)
    normalized = normalized.rstrip(".")

    # Si la normalización produce la expansión (o muy similar) → orig
    if normalized.lower() == expansion.lower():
        return "orig"
    # Si difieren solo en 1-2 caracteres → orig (variante ortográfica menor)
    if abs(len(normalized) - len(expansion)) <= 1:
        return "orig"

    # Por defecto → abbr
    return "abbr"



# ── Extracción PAGE XML ───────────────────────────────────────────────────────

def parse_abbrev_tags(custom: str) -> list:
    tags = []
    for m in re.finditer(
        r"abbrev\s*\{[^}]*?offset:(\d+);[^}]*?length:(\d+);[^}]*?"
        r"(?:expansion:([^;}]+))?[^}]*?\}", custom
    ):
        expansion = (m.group(3) or "").strip().strip("'\"")
        tags.append({
            "offset": int(m.group(1)),
            "length": int(m.group(2)),
            "expansion": expansion,
        })
    return sorted(tags, key=lambda t: t["offset"])


def parse_sic_tags(custom: str) -> list:
    """Extrae tags sic {offset:N;length:M;corr:VALUE;} del atributo custom de Transkribus."""
    import re as _re
    tags = []
    for m in _re.finditer(
        r'sic\s*\{[^}]*?offset:(\d+);[^}]*?length:(\d+);[^}]*?(?:corr:([^;}]+))?[^}]*?\}',
        custom
    ):
        corr = (m.group(3) or "").strip().strip("'\"")
        corr = corr.replace("¬", "-")
        tags.append({
            "offset": int(m.group(1)),
            "length": int(m.group(2)),
            "corr":   corr,
            "_type":  "sic",
        })
    return sorted(tags, key=lambda t: t["offset"])


def parse_structure_type(custom: str) -> str | None:
    """Extrae el tipo estructural de structure {type:XXX;} en el atributo custom."""
    m = re.search(r'structure\s*\{[^}]*?type:([^;}]+)', custom)
    return m.group(1).strip() if m else None


def parse_span_tags(custom: str, tag_name: str) -> list:
    """
    Extrae todos los spans de un tag dado del atributo custom de Transkribus.
    Soporta: sentence, index_entry, summary_item, textStyle, etc.
    Devuelve lista de {offset, length, continued, italic}.
    """
    spans = []
    pattern = rf'{re.escape(tag_name)}\s*\{{([^}}]*)\}}'
    for m in re.finditer(pattern, custom):
        body = m.group(1)
        mo = re.search(r'offset:(\d+)', body)
        ml = re.search(r'length:(\d+)', body)
        if not mo or not ml:
            continue
        spans.append({
            'offset':    int(mo.group(1)),
            'length':    int(ml.group(1)),
            'continued': 'continued:true' in body,
            'italic':    'italic:true' in body,
        })
    return sorted(spans, key=lambda s: s['offset'])



def _parse_staging_sic(text: str):
    """
    Parsea patrones {sic|corr} en texto de staging.
    Devuelve (clean_text, sic_spans) donde sic_spans es lista de
    {"start": int, "end": int, "corr": str} con offsets en clean_text.
    Ejemplos:
      "{cnnsue|consue}¬"  →  "cnnsue¬",  [{start, end, corr="consue"}]
      "texto {err|ok} fin" →  "texto err fin", [{start, end, corr="ok"}]
    """
    pattern = re.compile(r"\{([^|{}]+)\|([^|{}]*)\}")
    sic_spans = []
    clean = ""
    prev_end = 0
    for m in pattern.finditer(text):
        clean += text[prev_end:m.start()]
        offset = len(clean)
        sic_text = m.group(1)
        corr_text = m.group(2)
        clean += sic_text
        sic_spans.append({
            "offset": offset,
            "length": len(sic_text),
            "corr":   corr_text,
            "_type":  "sic",
        })
        prev_end = m.end()
    clean += text[prev_end:]
    return clean, sic_spans


import re as _re

_LONG_S_OVERRIDE_RE = _re.compile(r'\[([+-])(\w+)\]')

def parse_long_s_overrides(text: str):
    """
    Extrae [-palabra]/[+palabra] del texto de staging.
    Devuelve (texto_limpio, overrides_dict).
    overrides_dict: {palabra.lower(): True (forzar) | False (suprimir)}
    """
    overrides: dict = {}
    def _replace(m):
        sign, word = m.group(1), m.group(2)
        overrides[word.lower()] = (sign == '+')
        return word
    clean = _LONG_S_OVERRIDE_RE.sub(_replace, text)
    return clean, overrides

import re as _re

_LONG_S_OVERRIDE_RE = _re.compile(r'\[([+\-=])([^\]]+)\]')

def parse_long_s_overrides(text: str):
    # [-palabra]           -> suprime long-s automatica
    # [+palabra]           -> fuerza long-s automatica (LONG_S/LONG_S_ROOTS)
    # [=formaDiplomatica]  -> fuerza forma diplomatica EXACTA, sin pasar por
    #   LONG_S/LONG_S_ROOTS. La palabra que sigue en el texto debe ser la
    #   forma normalizada. Ejemplo: [=conſistit]consistit
    overrides = {}
    def _replace(m):
        sign, content = m.group(1), m.group(2)
        if sign == '=':
            key = content.lower().replace('ſ', 's')
            overrides[key] = content
        else:
            overrides[content.lower()] = (sign == '+')
        return ''
    clean = _LONG_S_OVERRIDE_RE.sub(_replace, text).strip()
    return clean, overrides

_LS_MARK_RE = re.compile(r'\[([+\-=])([^\]\s]+)\]')

def parse_long_s_marks(text: str):
    """
    Quita las marcas de s larga del staging y las asocia a UNA aparición:
      [-palabra]palabra   suprime la s larga solo en esa palabra
      [+palabra]palabra   la fuerza
      [=forma]palabra     forma diplomática exacta (ej. [=conſistit]consistit)
    Devuelve (texto_limpio, [(clave, valor, n)]) donde n es el índice
    (0, 1, 2…) de la aparición de la palabra dentro de la línea.
    Se llama ANTES de parse_editorial_marks para no desplazar @ * //.
    """
    import sys as _sys
    clean, marks, prev = "", [], 0
    for m in _LS_MARK_RE.finditer(text):
        clean += text[prev:m.start()]
        sign, content = m.group(1), m.group(2)
        if sign == "=":
            key, val = content.lower().replace("ſ", "s"), content
        else:
            key, val = content.lower(), (sign == "+")
        marks.append((key, val, len(clean)))
        prev = m.end()
    clean += text[prev:]
    words = [(w.start(), w.group().lower()) for w in re.finditer(r"\w+", clean)]
    out = []
    for key, val, pos in marks:
        base = key.rstrip(".")
        if any(st >= pos and w == base for st, w in words):
            occ = sum(1 for st, w in words if st < pos and w == base)
            out.append((key, val, occ))
        else:
            nxt = [w for st, w in words if st >= pos]
            if (len(nxt) == 1 and base.startswith(nxt[0])
                    and clean.rstrip().endswith(("¬", "~"))):
                out.append((key, val, "split"))     # 1.ª mitad de palabra partida
            else:
                print(f"  ⚠ marca de s larga sin la palabra detrás: [{key}] en «{clean}»",
                      file=_sys.stderr)
    return clean, out


def extract_lines(page_xml_path: Path) -> list:
    """
    Lee líneas desde:
      - Formato staging ligero: <lines><line id="...">texto</line></lines>
      - PAGE XML de Transkribus: formato habitual con TextLine y coordenadas

    Devuelve lista de dicts compatibles con el resto del pipeline.
    """
    tree = etree.parse(str(page_xml_path))
    root = tree.getroot()

    # ── Formato staging ligero ────────────────────────────────────────────────
    if root.tag == "lines":
        lines = []
        for i, line_elem in enumerate(root.findall("line")):
            text = (line_elem.text or "").strip()
            if not text:
                continue
            text, _ls_marks = parse_long_s_marks(text)
            # {_} / {_N}: hueco en blanco del impreso → <space/> (ver onate_tei._emit_spaces)
            text = re.sub(r"\{_(\d*)\}", lambda m: " \ue010" + m.group(1) + " ", text)
            # «-|» al final: guion impreso entre dos palabras (prae-| omnibus)
            printed_hyphen = text.rstrip().endswith("-|")
            if printed_hyphen:
                text = text.rstrip()[:-2].rstrip()
            soft_hyphen     = text.rstrip().endswith("¬")
            no_hyphen_break = text.rstrip().endswith("~")
            if soft_hyphen:
                text = text.rstrip()[:-1].rstrip()
            elif no_hyphen_break:
                text = text.rstrip()[:-1].rstrip()
            text, sic_spans = _parse_staging_sic(text)
            lines.append({
                "text":               text,
                "abbrevs":            [],
                "structure_type":     None,
                "sentence_spans":     [],
                "index_entry_spans":  [],
                "summary_item_spans": [],
                "italic_spans":       [],
                "sic_spans":          sic_spans,
                "long_s_marks":       _ls_marks,
                "printed_hyphen":     printed_hyphen,
                "region_id":          "r1",
                "reading_order":      i,
                "soft_hyphen":        soft_hyphen,
                "no_hyphen_break":    no_hyphen_break,
                "first_x":            0,
                "line_n":             i + 1,
            })
        # Procesar marcas editoriales (¶ // * @ @@)
        parse_editorial_marks(lines)
        return lines

    # ── PAGE XML de Transkribus ───────────────────────────────────────────────
    lines = []
    for tl in root.iter(f"{{{PAGE_NS}}}TextLine"):
        equiv = tl.find(f".//{{{PAGE_NS}}}TextEquiv/{{{PAGE_NS}}}Unicode")
        if equiv is None or not equiv.text:
            continue
        raw = equiv.text
        soft_hyphen = raw.rstrip().endswith("¬")
        text = raw.rstrip()[:-1].rstrip() if soft_hyphen else raw.rstrip()
        custom = tl.get("custom", "")
        parent = tl.getparent()
        region_id = parent.get("id", "") if parent is not None else ""
        m = re.search(r"readingOrder\s*\{index:(\d+)", custom)
        order = int(m.group(1)) if m else 999
        # Extraer x inicial desde Baseline
        baseline = tl.find(f"{{{PAGE_NS}}}Baseline")
        first_x = 0
        if baseline is not None:
            pts = baseline.get("points", "")
            if pts:
                first_x = int(pts.split()[0].split(",")[0])
        # Si un sic tag tiene corr que termina en ¬, la línea es realmente
        # un soft hyphen — el error original fue omitir el guión de partición
        sic_spans = parse_sic_tags(custom)
        for sic in sic_spans:
            if sic.get("corr", "").endswith("¬"):
                soft_hyphen = True
                sic["corr"] = sic["corr"][:-1]  # quitar ¬ del corr

        lines.append({
            "text":               text,
            "abbrevs":            parse_abbrev_tags(custom),
            "structure_type":     None,  # se asigna en parse_editorial_marks
            "sentence_spans":     parse_span_tags(custom, "sentence"),
            "index_entry_spans":  parse_span_tags(custom, "index_entry"),
            "summary_item_spans": parse_span_tags(custom, "summary_item"),
            "italic_spans":       parse_span_tags(custom, "textStyle"),
            "sic_spans":          sic_spans,
            "region_id":          region_id,
            "reading_order":      order,
            "soft_hyphen":        soft_hyphen,
            "first_x":            first_x,
        })
    lines.sort(key=lambda l: (l["region_id"], l["reading_order"]))
    for i, line in enumerate(lines):
        line["line_n"] = i + 1
    # Procesar marcas editoriales si el archivo viene de staging/
    parse_editorial_marks(lines)
    return lines


# ── Segmentación por abbrev tags ──────────────────────────────────────────────

def apply_abbrev_tags(text: str, abbrevs: list, sic_tags: list = None) -> list:
    """
    Divide el texto en segmentos {text, expansion, is_abbrev, is_sic, corr}.
    Los offsets son posiciones de caracteres en el texto original.
    Combina abbrev tags y sic tags en una sola pasada ordenada por offset.
    """
    combined = sorted(
        [dict(t, _type="abbrev") for t in abbrevs] +
        [dict(t) for t in (sic_tags or [])],
        key=lambda t: t["offset"]
    )
    if not combined:
        return [{"text": text, "expansion": None, "is_abbrev": False,
                 "is_sic": False, "is_unclear": False, "is_supplied": False, "corr": None}]
    segments = []
    pos = 0
    for tag in combined:
        o, l = tag["offset"], tag["length"]
        if pos < o:
            segments.append({"text": text[pos:o], "expansion": None, "is_abbrev": False,
                              "is_sic": False, "is_unclear": False, "is_supplied": False, "corr": None})
        seg_text = text[o: o + l]
        if seg_text:
            if tag.get("_type") == "sic":
                segments.append({"text": seg_text, "expansion": None, "is_abbrev": False,
                                  "is_sic": True, "is_unclear": False, "is_supplied": False,
                                  "corr": tag.get("corr", "")})
            elif tag.get("_type") == "unclear":
                segments.append({"text": seg_text, "expansion": None, "is_abbrev": False,
                                  "is_sic": False, "is_unclear": True, "is_supplied": False,
                                  "corr": None})
            elif tag.get("_type") == "supplied":
                segments.append({"text": seg_text, "expansion": None, "is_abbrev": False,
                                  "is_sic": False, "is_unclear": False, "is_supplied": True,
                                  "corr": None})
            else:
                exp = tag.get("expansion") or None
                segments.append({"text": seg_text, "expansion": exp, "is_abbrev": True,
                                  "is_sic": False, "is_unclear": False, "is_supplied": False,
                                  "corr": None})
        pos = o + l
    if pos < len(text):
        segments.append({"text": text[pos:], "expansion": None, "is_abbrev": False,
                         "is_sic": False, "is_unclear": False, "is_supplied": False, "corr": None})
    return segments


# ── Tokenizador ───────────────────────────────────────────────────────────────

TOKEN_RE = re.compile(
    r"(&amp;|&)"
    r"|(\[|\]|\(|\))"
    r"|([,;:?!])"
    r"|(\.\.\.|\.)"
    r"|([^\s,;:.?!\[\]()\-&]+(?:-[^\s,;:.?!\[\]()\-&]+)*)"
    r"|\s+", re.UNICODE
)

def tokenize(text: str) -> list:
    toks = []
    for m in TOKEN_RE.finditer(text):
        amp, bracket, punct, dot, word = m.groups()
        raw = m.group(0).strip()
        if not raw:
            continue
        if amp:       toks.append(("amp",  raw))
        elif bracket: toks.append(("pc",   raw))
        elif punct:   toks.append(("pc",   raw))
        elif dot:     toks.append(("dot",  raw))
        elif word:    toks.append(("word", raw))

    # Fusionar word+dot cuando forman abreviatura conocida
    result = []
    i = 0
    while i < len(toks):
        ttype, ttext = toks[i]
        if (ttype == "word"
                and i + 1 < len(toks)
                and toks[i+1] == ("dot", ".")      # no unir con puntos suspensivos
                and not ttext.isdigit()):
            candidate = ttext + "."
            if candidate in ABBREV_WITH_DOT or candidate.lower() in ABBREV_WITH_DOT:
                result.append(("abbrev_dot", candidate))
                i += 2
                continue
        result.append((ttype, ttext))
        i += 1
    # Fusionar word+semicolon (o dos puntos) cuando forman abreviatura conocida
    # (e.g. Itaq;  n:)
    result2 = []
    i = 0
    while i < len(result):
        ttype, ttext = result[i]
        if (ttype == "word"
                and i + 1 < len(result)
                and result[i+1][0] == "pc"
                and result[i+1][1] in (";", ":")
                and not ttext.isdigit()):
            candidate = ttext + result[i+1][1]
            if candidate in ABBREV_WITH_SEMICOLON or candidate.lower() in ABBREV_WITH_SEMICOLON:
                result2.append(("abbrev_dot", candidate))
                i += 2
                continue
        result2.append((ttype, ttext))
        i += 1
    return result2


# ── Construcción TEI ──────────────────────────────────────────────────────────



# ── Marcas editoriales (staging/) ────────────────────────────────────────────

def _close_span(lines: list, kind: str,
                end_li: int, start_li: int,
                start_off: int, end_off: int) -> None:
    """
    Registra un span (italic o bibl) que va desde lines[start_li][start_off]
    hasta lines[end_li][end_off].
    kind: 'italic' | 'bibl'
    Si cruza líneas, registra fragmentos en cada línea con length=end_of_line
    calculado a posteriori (se fija cuando se procesa esa línea).
    """
    INF = float("inf")
    if start_li == end_li:
        if kind == "italic":
            lines[end_li]["italic_spans"].append({
                "offset": start_off, "length": end_off - start_off,
                "italic": True, "continued": False, "_editorial": True,
            })
        else:
            lines[end_li]["bibl_spans"].append({
                "offset": start_off, "length": end_off - start_off,
            })
    else:
        # Línea de inicio: hasta el final (length=INF → se reemplaza al final del loop)
        if kind == "italic":
            lines[start_li]["italic_spans"].append({
                "offset": start_off, "length": INF,
                "italic": True, "continued": False, "_editorial": True,
            })
            for mid in range(start_li + 1, end_li):
                lines[mid]["italic_spans"].append({
                    "offset": 0, "length": INF,
                    "italic": True, "continued": True, "_editorial": True,
                })
            lines[end_li]["italic_spans"].append({
                "offset": 0, "length": end_off,
                "italic": True, "continued": True, "_editorial": True,
            })
        else:
            lines[start_li]["bibl_spans"].append({
                "offset": start_off, "length": INF,
            })
            for mid in range(start_li + 1, end_li):
                lines[mid]["bibl_spans"].append({
                    "offset": 0, "length": INF,
                })
            lines[end_li]["bibl_spans"].append({
                "offset": 0, "length": end_off,
            })


def _has_editorial_marks(lines: list) -> bool:
    """True si alguna línea contiene marcas editoriales."""
    marks = {"¶", "*", "@", "/", "{"}
    return any(
        any(ch in marks for ch in line.get("text", ""))
        for line in lines
    )


def parse_editorial_marks(lines: list) -> None:
    """
    Procesa marcas editoriales en el texto Unicode de staging/:

      ¶      → nueva <p> antes de esta posición
      //     → límite de oración en esta posición
      *…*    → span itálico (puede cruzar líneas)
      @…@    → span bibliográfico (puede cruzar líneas)
      @@     → cierra bibl actual y abre nuevo inmediatamente

    Modifica los dicts de línea in-place:
      - Elimina las marcas del texto limpio
      - Ajusta offsets de abbrevs/sic/italic_spans existentes
      - Convierte sentence_breaks en sentence_spans compatibles con _flatten_spans
      - Añade: paragraph_break (bool), bibl_spans ([{offset, length}])
      - Extiende italic_spans con spans de *…*
    """
    # Estado entre líneas
    in_italic = False
    in_bibl   = False
    italic_start_li = italic_start_off = None
    bibl_start_li   = bibl_start_off   = None

    # Continuidad de oración: True = la siguiente línea continúa la oración actual
    sentence_is_open = False

    for li, line in enumerate(lines):
        text = line["text"]

        # Inicializar campos nuevos
        line.setdefault("paragraph_break", False)
        line.setdefault("bibl_spans", [])

        # ── Escanear y limpiar marcas ─────────────────────────────────────
        clean_chars     = []
        sentence_breaks = []   # posiciones en clean donde cae //
        para_break      = False
        removed         = []   # [(orig_pos, n_chars)]

        i = 0
        while i < len(text):
            ch = text[i]

            # ## → head type="main"
            if ch == "#" and i + 1 < len(text) and text[i + 1] == "#":
                line["structure_type"] = "main"
                removed.append((i, 2))
                i += 2
                continue

            # # → head type="sub"
            if ch == "#" and (i + 1 >= len(text) or text[i + 1] != "#"):
                line["structure_type"] = "sub"
                removed.append((i, 1))
                i += 1
                continue

            # ## → head type="main"
            if ch == "#" and i + 1 < len(text) and text[i + 1] == "#":
                line["structure_type"] = "main"
                removed.append((i, 2))
                i += 2
                continue

            # # → head type="sub"
            if ch == "#" and (i + 1 >= len(text) or text[i + 1] != "#"):
                line["structure_type"] = "sub"
                removed.append((i, 1))
                i += 1
                continue

            # >>> → inicio de item del summarium
            if ch == ">" and i + 1 < len(text) and text[i + 1] == ">" and i + 2 < len(text) and text[i + 2] == ">":
                line["structure_type"] = "summarium"
                line["item_start"] = True
                removed.append((i, 3))
                i += 3
                continue
            # >> → continuación de item del summarium
            if ch == ">" and i + 1 < len(text) and text[i + 1] == ">":
                line["structure_type"] = "summarium"
                line["item_start"] = False
                removed.append((i, 2))
                i += 2
                continue

            # ¶ → párrafo
            if ch == "¶":
                para_break = True
                removed.append((i, 1))
                i += 1
                continue

            # // → límite de oración
            if ch == "/" and i + 1 < len(text) and text[i + 1] == "/":
                sentence_breaks.append(len(clean_chars))
                removed.append((i, 2))
                i += 2
                continue

            # @@ → cierra bibl actual, abre nuevo
            if ch == "@" and i + 1 < len(text) and text[i + 1] == "@":
                if in_bibl:
                    _close_span(lines, "bibl", li,
                                bibl_start_li, bibl_start_off, len(clean_chars))
                in_bibl = True
                bibl_start_li  = li
                bibl_start_off = len(clean_chars)
                removed.append((i, 2))
                i += 2
                continue

            # @ → abre / cierra bibl
            if ch == "@":
                if not in_bibl:
                    in_bibl = True
                    bibl_start_li  = li
                    bibl_start_off = len(clean_chars)
                else:
                    in_bibl = False
                    _close_span(lines, "bibl", li,
                                bibl_start_li, bibl_start_off, len(clean_chars))
                removed.append((i, 1))
                i += 1
                continue

            # * → abre / cierra italic
            if ch == "*":
                if not in_italic:
                    in_italic = True
                    italic_start_li  = li
                    italic_start_off = len(clean_chars)
                else:
                    in_italic = False
                    _close_span(lines, "italic", li,
                                italic_start_li, italic_start_off, len(clean_chars))
                removed.append((i, 1))
                i += 1
                continue

            # { → sic/unclear/supplied según contenido
            if ch == "{":
                end = text.find("}", i + 1)
                if end != -1:
                    inner = text[i + 1:end]
                    if "|" in inner:
                        # {texto erróneo|corrección}  →  <choice><sic><w/><corr><w/>
                        sic_text, corr_text = inner.split("|", 1)
                        corr_raw_len = len(corr_text)   # longitud en el texto original
                        # Si el corr termina en ¬, la línea parte una palabra
                        if corr_text.endswith("¬"):
                            corr_text = corr_text[:-1]
                            line["soft_hyphen"] = True
                        sic_start = len(clean_chars)
                        clean_chars.extend(list(sic_text))
                        # Eliminar { y |corr} del clean; sic_text queda intacto
                        removed.append((i, 1))
                        removed.append((i + 1 + len(sic_text), corr_raw_len + 2))
                        line.setdefault("sic_spans", []).append({
                            "offset": sic_start,
                            "length": len(sic_text),
                            "corr":   corr_text,
                            "_type":  "sic",
                        })
                        i = end + 1
                        continue
                    elif inner.startswith("[") and inner.endswith("]"):
                        # {[texto]}  →  <supplied><w/>
                        supplied_text = inner[1:-1]
                        supplied_start = len(clean_chars)
                        clean_chars.extend(list(supplied_text))
                        removed.append((i, 2))                             # {[
                        removed.append((i + 2 + len(supplied_text), 2))   # ]}
                        line.setdefault("sic_spans", []).append({
                            "offset": supplied_start,
                            "length": len(supplied_text),
                            "corr":   None,
                            "_type":  "supplied",
                        })
                        i = end + 1
                        continue
                    elif inner.endswith("?"):
                        # {texto?}  →  <unclear><w/>
                        unclear_text = inner[:-1]
                        unclear_start = len(clean_chars)
                        clean_chars.extend(list(unclear_text))
                        removed.append((i, 1))                              # {
                        removed.append((i + 1 + len(unclear_text), 2))     # ?}
                        line.setdefault("sic_spans", []).append({
                            "offset": unclear_start,
                            "length": len(unclear_text),
                            "corr":   None,
                            "_type":  "unclear",
                        })
                        i = end + 1
                        continue
                # { sin patrón reconocido → tratar como literal
                clean_chars.append(ch)
                i += 1
                continue

            clean_chars.append(ch)
            i += 1

        clean_text = "".join(clean_chars)

        # ── Reemplazar INF por longitud real de la línea ──────────────────
        # (solo en líneas ya procesadas; la línea actual aún no tiene spans con INF
        # añadidos en _close_span para sí misma — esos se añadieron con length real)
        real_len = len(clean_text)
        for span in line.get("italic_spans", []):
            if span.get("length") == float("inf"):
                span["length"] = real_len
        for span in line.get("bibl_spans", []):
            if span.get("length") == float("inf"):
                span["length"] = real_len

        # ── Ajustar offsets existentes por los chars eliminados ───────────
        if removed:
            def adjust(off):
                return off - sum(n for p, n in removed if p < off)
            for a in line.get("abbrevs", []):
                a["offset"] = adjust(a["offset"])
            for s in line.get("sic_spans", []):
                s["offset"] = adjust(s["offset"])
            # italic_spans de Transkribus (no los recién añadidos desde *)
            for s in line.get("italic_spans", []):
                if not s.get("continued") and s.get("_editorial") is not True:
                    if s.get("offset") is not None:
                        s["offset"] = adjust(s["offset"])

        line["text"] = clean_text

        # ── Párrafo ───────────────────────────────────────────────────────
        if para_break:
            line["paragraph_break"] = True
            sentence_is_open = False

        # ── sentence_spans desde sentence_breaks ──────────────────────────
        # Construir lista de spans que _flatten_spans ya entiende.
        # Positions: [0] + sentence_breaks + (nada, el final lo marca length)
        breaks = sorted(set(sentence_breaks))

        if breaks or not sentence_is_open:
            # Necesitamos generar sentence_spans explícitos
            cuts = [0] + breaks + [len(clean_text)]
            spans = []
            for idx in range(len(cuts) - 1):
                start = cuts[idx]
                end   = cuts[idx + 1]
                if end <= start:
                    continue
                spans.append({
                    "offset":    start,
                    "length":    end - start,
                    "continued": sentence_is_open if idx == 0 else False,
                    "italic":    False,
                })
                sentence_is_open = False  # tras primer span, siempre nueva oración

            if spans:
                line["sentence_spans"] = spans

            # La última oración de la línea continúa en la siguiente
            # solo si no terminó exactamente en el último break
            if breaks and breaks[-1] >= len(clean_text):
                sentence_is_open = False
            else:
                sentence_is_open = True

        else:
            # Línea sin marcas que continúa una oración abierta:
            # Añadir un span explícito con continued=True para que
            # _flatten_spans no cierre la oración al final de la línea.
            if clean_text.strip():
                line.setdefault("sentence_spans", None)
                if not line.get("sentence_spans"):
                    line["sentence_spans"] = [{
                        "offset":    0,
                        "length":    len(clean_text),
                        "continued": True,
                        "italic":    False,
                    }]
            sentence_is_open = True
