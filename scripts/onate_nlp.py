#!/usr/bin/env python3
"""
onate_nlp.py — Anotación morfológica y sintáctica NLP del TEI diplomático (src/)

Anota cada <w> con @lemma, @pos y @msd usando latincy (spaCy) y, para las
palabras que están dentro de una oración <s>, también las dependencias:
  @n       posición de la palabra en su oración (1, 2, 3…)
  @head    @n de la palabra de la que depende (0 = raíz de la oración)
  @deprel  relación de dependencia (Universal Dependencies: nsubj, obj, amod…)

El modelo analiza cada <s> como una oración completa, con las palabras ya
tokenizadas por el pipeline (no vuelve a tokenizar), así que usa el contexto
para la morfología y puede calcular la sintaxis. Las palabras fuera de toda
<s> (encabezados, cabeceras) se analizan sueltas, como antes.
Con --por-palabra se recupera el comportamiento anterior (cada palabra sola,
sin dependencias), útil para comparar.

Excluye <w> que sean descendientes de:
  - bibl   → nombres de autores, títulos, números de referencia
  - corr   → correcciones editoriales
  - supplied → texto suplido por el editor

Incluye <w> dentro de <sic> (forma impresa) y <orig> (grafía original).

Para cada <choice><sic><w>/<corr><w>:
  - Anota usando el texto de <corr><w> (forma correcta para el NLP)
  - Copia los mismos atributos al <corr><w>

Para cada <choice><orig><w>/<reg><w>:
  - Anota el <w> de <reg> (forma normalizada) → el modelo la procesa mejor
  - Copia los mismos atributos al <w> de <orig>

Para cada <choice><abbr><w>/<expan><w>:
  - Anota el <w> de <expan> (forma expandida)
  - No anota el <w> de <abbr> (abreviatura)

Uso:
  python3 onate_nlp.py src/disp63/pg_63_35_der.xml
  python3 onate_nlp.py src/disp63/pg_63_35_der.xml --model la_core_web_lg
  python3 onate_nlp.py src/disp63/pg_63_35_der.xml --dry-run
"""

import argparse
import sys
from pathlib import Path
from lxml import etree

from onate_tokens import AUTHOR_FULL_NAMES

# Nombres propios (autores) que LatinCy suele lematizar/etiquetar mal por
# falta de vocabulario. Se aplica DESPUES de spaCy, sobreescribiendo su
# resultado, en vez de antes (a diferencia de NLP_QUERY_OVERRIDES, que
# cambia el texto que se le consulta al modelo).
# Sembrado automaticamente desde AUTHOR_FULL_NAMES (lemma=el propio nombre,
# pos=PROPN). Añadir aqui manualmente variantes declinadas que necesiten
# un lemma distinto al texto tal cual aparece, p.ej.:
#   MANUAL_LEMMA["Salae"] = ("Salas", "PROPN", "Case=Gen|Gender=Masc|Number=Sing")
MANUAL_LEMMA = {name: (name, "PROPN", "Case=Nom|Gender=Masc|Number=Sing") for name in AUTHOR_FULL_NAMES}
MANUAL_LEMMA["republica"] = ("respublica", "NOUN", "Case=Abl|Gender=Fem|Number=Sing")
MANUAL_LEMMA["sanctissimum"] = ("sanctus", "ADJ", "Case=Acc|Degree=Sup|Gender=Masc|Number=Sing")
MANUAL_LEMMA["Patriarcham"] = ("patriarcha", "NOUN", "Case=Acc|Gender=Masc|Number=Sing")
MANUAL_LEMMA["Indijs"] = ("India", "PROPN", None)
MANUAL_LEMMA["Occidentalibus"] = ("occidentalis", "ADJ", None)
MANUAL_LEMMA["Pretia"] = ("pretium", "NOUN", None)
for _f in ("vulgare", "vulgari", "Vulgare", "Vulgari"):
    MANUAL_LEMMA[_f] = ("uulgaris", "ADJ", None)
for _f in ("vltroneae", "vltroneæ", "vltroneus", "vltronea", "vltroneas"):
    MANUAL_LEMMA[_f] = ("ultroneus", "ADJ", None)
MANUAL_LEMMA["Vasquez"] = ("Vazquez", "PROPN", None)   # grafía con s
MANUAL_LEMMA["Liceret"] = ("licet", "VERB", None)
MANUAL_LEMMA["Alioqui"] = ("alioqui", "ADV", "")
for _f in ("Itali", "Italus", "Italos", "Italis"):
    MANUAL_LEMMA[_f] = ("Italus", "PROPN", None)
MANUAL_LEMMA["corpore"] = ("corpus", "NOUN", None)   # in corp. (in corpore articuli)
for _f in ("extremè", "extreme"):
    MANUAL_LEMMA[_f] = ("extreme", "ADV", "")
MANUAL_LEMMA["libro"] = ("liber", "NOUN", None)   # lib. (libro)
MANUAL_LEMMA["Mexia"] = ("Mexia", "PROPN", None)
for _f in ("colophone", "colophon", "colophonem"):
    MANUAL_LEMMA[_f] = ("colophon", "NOUN", None)
MANUAL_LEMMA["prudentum"] = ("prudens", "ADJ", None)   # grafía por prudentium
for _f in ("pullices", "pullex", "pulices", "pulex"):
    MANUAL_LEMMA[_f] = ("pulex", "NOUN", None)
for _f in ("Duces", "Dux", "Ducem", "Ducis"):
    MANUAL_LEMMA[_f] = ("dux", "NOUN", None)
for _f in ("Marchiones", "Marchio", "marchiones", "marchio"):
    MANUAL_LEMMA[_f] = ("marchio", "NOUN", None)
for _f in ("Probant", "Probat", "Probatur", "Probantur"):
    MANUAL_LEMMA[_f] = ("probo", "VERB", None)
for _f in ("falsò", "falso"):
    MANUAL_LEMMA[_f] = ("falso", "ADV", "")   # falsò citat
MANUAL_LEMMA["Digestis"] = ("Digesta", "PROPN", None)   # ff sin punto
for _f in ("Efficacius", "efficacius"):
    MANUAL_LEMMA[_f] = ("efficaciter", "ADV", "")
for _f in ("Baratæ", "Baratae", "baratas", "baratis"):
    MANUAL_LEMMA[_f] = ("barata", "NOUN", None)   # baratas (castellano)
for _f in ("borocholæ", "borocholae", "borrocholas", "borocholas"):
    MANUAL_LEMMA[_f] = ("borochola", "NOUN", None)   # borrocholas (italiano)
for _f in ("haeredem", "hæredem", "haeres", "hæres", "haeredes", "hæredes", "haeredi", "hæredi", "haeredis", "hæredis"):
    MANUAL_LEMMA[_f] = ("heres", "NOUN", None)
for _f in ("regularum", "regularū"):
    MANUAL_LEMMA[_f] = ("regula", "NOUN", None)
for _f in ("suffulta", "suffultus", "suffultum"):
    MANUAL_LEMMA[_f] = ("suffulcio", "VERB", None)
for _f in ("SECVNDVM", "TERTIVM", "QVARTVM"):
    MANUAL_LEMMA[_f] = ({"SECVNDVM": "secundus", "TERTIVM": "tertius", "QVARTVM": "quartus"}[_f], "ADJ", None)
for _f, _l in (("SECUNDUM", "secundus"), ("TERTIUM", "tertius"), ("QUARTUM", "quartus")):
    MANUAL_LEMMA[_f] = (_l, "ADJ", None)
for _f in ("immodicè", "immodice"):
    MANUAL_LEMMA[_f] = ("immodice", "ADV", "")
for _f in ("appositissimum", "appositissimus", "appositissima"):
    MANUAL_LEMMA[_f] = ("appositus", "ADJ", None)
MANUAL_LEMMA["Demum"] = ("demum", "ADV", "")
for _f in ("definitum", "definitus", "definita", "definitam"):
    MANUAL_LEMMA[_f] = ("definio", "VERB", None)
for _f in ("Dominica", "Dominicae", "dominica"):
    MANUAL_LEMMA[_f] = ("dominicus", "ADJ", None)
for _f in ("profestum", "profestus", "profesta"):
    MANUAL_LEMMA[_f] = ("profestus", "ADJ", None)
MANUAL_LEMMA["interse"] = ("inter", "ADP", None)   # inter se en una palabra (in-terse)
for _f in ("Angelorum", "Angeli", "Angelis", "Angelos"):
    MANUAL_LEMMA[_f] = ("angelus", "NOUN", None)
for _f in ("geometrica", "geometricam", "geometricae", "Geometrica", "Geometricam"):
    MANUAL_LEMMA[_f] = ("geometricus", "ADJ", None)
for _f in ("grannorum", "granna", "grannis"):
    MANUAL_LEMMA[_f] = ("granum", "NOUN", None)
MANUAL_LEMMA["quodlibeto"] = ("quodlibetum", "NOUN", None)   # quodlib. (LiLa 74857)
MANUAL_LEMMA["Gandauensis"] = ("Gandauensis", "PROPN", None)   # Gandau. (Enrique de Gante)
for _f in ("varias", "varia", "varij", "uarias", "uaria"):
    MANUAL_LEMMA[_f] = ("uarius", "ADJ", None)
for _f in ("occultissimis", "occultissimus", "occultissima", "occultissimum"):
    MANUAL_LEMMA[_f] = ("occultus", "ADJ", None)
for _f in ("DVæ", "DVAE", "DVae", "Duae"):
    MANUAL_LEMMA[_f] = ("duo", "NUM", None)
MANUAL_LEMMA["PRIMVM"] = ("primus", "ADJ", None)
MANUAL_LEMMA["proposita"] = ("propono", "VERB", None)   # in re proposita
for _f in ("leucis", "leuca", "leucas", "leucae"):
    MANUAL_LEMMA[_f] = ("leuca", "NOUN", None)
for _f in ("circunstantiarum", "circunstantia", "circunstantiis", "circunstantias"):
    MANUAL_LEMMA[_f] = ("circumstantia", "NOUN", None)
for _f in ("Tertio", "Tertiò"):
    MANUAL_LEMMA[_f] = ("tertio", "ADV", "")
for _f in ("Secundo", "Secundò", "Primo", "Primò"):
    MANUAL_LEMMA[_f] = (_f.rstrip("òo").lower() + "o", "ADV", "")
MANUAL_LEMMA["libito"] = ("libitum", "NOUN", None)   # pro libito
for _f in ("praxi", "praxis", "praxim"):
    MANUAL_LEMMA[_f] = ("praxis", "NOUN", None)
for _f in ("Canùm", "Canum", "Canus", "Cani"):
    MANUAL_LEMMA[_f] = ("Canus", "PROPN", None)   # Melchor Cano
MANUAL_LEMMA["scutus"] = ("sequor", "VERB", None)   # «scutus» por secutus en el impreso (37 der)
MANUAL_LEMMA["venalum"] = ("uenalis", "ADJ", None)   # «venalum» por venalium en el impreso (37 der)
for _f in ("arctis", "arctus", "arcta", "arctum", "arctos"):
    MANUAL_LEMMA[_f] = ("artus", "ADJ", None)
for _f in ("in re mandata", "de mandato"):
    MANUAL_LEMMA[_f] = ("mandatum", "NOUN", None)   # expansiones (cita jurídica)
for _f in ("vnguem", "unguem", "vnguis", "vngue"):
    MANUAL_LEMMA[_f] = ("unguis", "NOUN", None)
for _f in ("Quinto", "Quintò"):
    MANUAL_LEMMA[_f] = ("quinto", "ADV", "")
for _f in ("Quarto", "Quartò"):
    MANUAL_LEMMA[_f] = ("quarto", "ADV", "")
MANUAL_LEMMA["mandati"] = ("mandatum", "NOUN", None)   # ma. (ff. mandati)
for _f in ("grandioris", "grandior", "grandiorem", "grandiori"):
    MANUAL_LEMMA[_f] = ("grandis", "ADJ", None)
MANUAL_LEMMA["funibuli"] = ("funambulus", "NOUN", None)   # variante del impreso (36 der)
for _f in ("indifferente", "indifferens", "indifferentem", "indifferenter"):
    MANUAL_LEMMA[_f] = ("indifferens", "ADJ", None)
for _f in ("Summistae", "Summistas", "Summista", "summistae"):
    MANUAL_LEMMA[_f] = ("summista", "NOUN", None)
for _f in ("probatissimam", "probatissimus", "probatissima", "probatissimum"):
    MANUAL_LEMMA[_f] = ("probatus", "ADJ", None)
# Revisión de las páginas 33-46
for _f in ("Trinitate", "Trinitas", "Trinitatis"):
    MANUAL_LEMMA[_f] = ("Trinitas", "PROPN", None)
for _f in ("fixum", "fixus", "fixa", "fixo", "fixam"):
    MANUAL_LEMMA[_f] = ("figo", "VERB", None)
for _f in ("incommodis", "incommoda", "incommodum", "incommodorum"):
    MANUAL_LEMMA[_f] = ("incommodum", "NOUN", None)
for _f in ("valori", "valor", "valorem", "valoris", "valore"):
    MANUAL_LEMMA[_f] = ("ualor", "NOUN", None)
for _f in ("collectiuè", "collectiue"):
    MANUAL_LEMMA[_f] = ("collectiue", "ADV", "")
for _f in ("aestimator", "aestimatorem", "aestimatores", "æstimator", "æstimatorem", "æstimatores"):
    MANUAL_LEMMA[_f] = ("aestimator", "NOUN", None)
for _f in ("acutissimè", "acutissime", "acutè", "acute"):
    MANUAL_LEMMA[_f] = ("acute", "ADV", "")
MANUAL_LEMMA["Desudabit"] = ("desudo", "VERB", None)
MANUAL_LEMMA["MATERIAM"] = ("materia", "NOUN", None)   # comienzo de la disputación (no numeral)
# Pasada global de lemas (2)
for _f in ("inauditam", "inauditus", "inauditum", "inaudita"):
    MANUAL_LEMMA[_f] = ("inauditus", "ADJ", None)
for _f in ("minutissimus", "minutissima", "minutissimum"):
    MANUAL_LEMMA[_f] = ("minutus", "ADJ", None)
for _f in ("attentissimè", "attentissime", "attentè", "attente"):
    MANUAL_LEMMA[_f] = ("attente", "ADV", "")
for _f in ("diligentes", "diligens", "diligentem", "diligenti"):
    MANUAL_LEMMA[_f] = ("diligens", "ADJ", None)
for _f in ("volenti", "volens", "volentem", "volentes"):
    MANUAL_LEMMA[_f] = ("uolo", "VERB", None)
MANUAL_LEMMA["vendique"] = ("uendo", "VERB", None)
MANUAL_LEMMA["Contractus"] = ("contractus", "NOUN", None)
for _f in ("arithmetica", "arithmeticam", "arithmeticae", "Arithmetica", "Arithmeticam"):
    MANUAL_LEMMA[_f] = ("arithmeticus", "ADJ", None)
MANUAL_LEMMA["numero"] = ("numerus", "NOUN", None)
MANUAL_LEMMA["caro"] = ("caro", "ADV", "")   # caro vendere/emere (de carus)
# Pasada global de lemas (páginas 33-46)
for _f in ("DVBIVM", "DUBIUM", "Dubium"):
    MANUAL_LEMMA[_f] = ("dubium", "NOUN", None)
for _f in ("moderator", "moderatorem", "moderatoris", "moderatores"):
    MANUAL_LEMMA[_f] = ("moderator", "NOUN", None)
MANUAL_LEMMA["aliàs"] = ("alias", "ADV", "")
MANUAL_LEMMA["Summa"] = ("summa", "NOUN", None)   # in sum. (título de la obra)
for _f in ("obuio", "obuius", "obuia", "obuium", "obuiam"):
    MANUAL_LEMMA[_f] = ("obuius", "ADJ", None)
MANUAL_LEMMA["merito"] = ("merito", "ADV", "")   # «con razón» (qui merito minuit)
for _f in ("corollariè", "corollarie"):
    MANUAL_LEMMA[_f] = ("corollarie", "ADV", "")
# Correcciones de la revisión (54 der)
for _f in ("Addunt", "Addit", "Addo"):
    MANUAL_LEMMA[_f] = ("addo", "VERB", None)
for _f in ("intrusas", "intrusae", "intrusa", "intrusis"):
    MANUAL_LEMMA[_f] = ("intrudo", "VERB", None)
for _f in ("Scholasticorum", "scholasticorum", "Scholastici", "scholastici"):
    MANUAL_LEMMA[_f] = ("scholasticus", "NOUN", None)
for _f in ("suppellectilem", "supellectilem", "supellex", "supellectile"):
    MANUAL_LEMMA[_f] = ("supellex", "NOUN", None)
# Correcciones de la revisión (54 izq)
for _f, _l in (("Secundus", "secundus"), ("Tertius", "tertius"), ("Quartus", "quartus"),
               ("Quintus", "quintus"), ("Sextus", "sextus"), ("Septimus", "septimus")):
    MANUAL_LEMMA[_f] = (_l, "ADJ", None)
for _f in ("minutorum", "minutis", "minuti", "minutus"):
    MANUAL_LEMMA[_f] = ("minutus", "ADJ", None)
for _f in ("moralis", "moralium", "morales", "morali"):
    MANUAL_LEMMA[_f] = ("moralis", "ADJ", None)
MANUAL_LEMMA["Palacios"] = ("Palacios", "PROPN", None)
MANUAL_LEMMA["auctuarium"] = ("auctarium", "NOUN", None)   # grafía con u; lema clásico (LiLa 90600)
# Correcciones de la revisión (53 der)
for _f in ("apothecis", "apotheca", "apothecam", "apothecae"):
    MANUAL_LEMMA[_f] = ("apotheca", "NOUN", None)
for _f in ("fictos", "ficti", "fictis", "fictas"):
    MANUAL_LEMMA[_f] = ("fingo", "VERB", None)
for _f in ("expressa", "expressus", "expressum", "expressam"):
    MANUAL_LEMMA[_f] = ("exprimo", "VERB", None)
for _f in ("Iterum", "iterum"):
    MANUAL_LEMMA[_f] = ("iterum", "ADV", "")
for _f in ("moderatè", "moderate"):
    MANUAL_LEMMA[_f] = ("moderate", "ADV", "")
MANUAL_LEMMA["Ruden"] = ("Ruden", "PROPN", None)   # autor sin identificar (53 der; ¿errata por Medin.?)
for _f in ("aliquorum", "aliquarum"):
    MANUAL_LEMMA[_f] = ("aliqui", "DET", None)
for _f in ("licitatoribus", "licitatores", "licitator", "licitatorum", "licitatorem"):
    MANUAL_LEMMA[_f] = ("licitator", "NOUN", None)
# Correcciones de la revisión (53 izq)
MANUAL_LEMMA["EX"] = ("ex", "ADP", "")   # inicial de sección (no numeral)
MANUAL_LEMMA["Idem"] = ("idem", "PRON", None)
MANUAL_LEMMA["Despectu"] = ("despectus", "NOUN", None)
MANUAL_LEMMA["variarum"] = ("uarius", "ADJ", None)   # var. (Variarum resolutionum)
for _f in ("proxenetas", "proxeneta", "proxenetae", "proxenetis"):
    MANUAL_LEMMA[_f] = ("proxeneta", "NOUN", None)
for _f in ("Regatones", "regatones", "regatonibus", "regatonum"):
    MANUAL_LEMMA[_f] = ("regato", "NOUN", None)   # regatón, castellano latinizado
for _f in ("labeo", "Labeo"):
    MANUAL_LEMMA[_f] = ("Labeo", "PROPN", None)   # l. labeo (incipit de la ley, D. 50, 16)
# Números romanos de los títulos (SECTIO IV) → ordinales
for _r, _l in (("I", "primus"), ("II", "secundus"), ("III", "tertius"), ("IV", "quartus"), ("V", "quintus"),
               ("VI", "sextus"), ("VII", "septimus"), ("VIII", "octauus"), ("IX", "nonus"), ("X", "decimus")):
    MANUAL_LEMMA[_r] = (_l, "ADJ", "NumType=Ord")
MANUAL_LEMMA["Sà"] = ("Sa", "PROPN", None)
# Correcciones de la revisión (52 der)
for _f in ("sciens", "scientes", "scientem", "scienti"):
    MANUAL_LEMMA[_f] = ("scio", "VERB", None)
for _f in ("Subhastatio", "Subbastatio"):
    MANUAL_LEMMA[_f] = ("subhastatio", "NOUN", None)
MANUAL_LEMMA["cap"] = ("capitulum", "NOUN", None)   # cap sin punto
MANUAL_LEMMA["notatu"] = ("noto", "VERB", None)   # supino (notatu digna)
for _f in ("obsoleta", "obsoletus", "obsoletum"):
    MANUAL_LEMMA[_f] = ("obsoletus", "ADJ", None)
MANUAL_LEMMA["proposito"] = ("propositum", "NOUN", None)   # in proposito
for _f in ("Fraudes", "fraudes"):
    MANUAL_LEMMA[_f] = ("fraus", "NOUN", None)
MANUAL_LEMMA["Bonacin"] = ("Bonacina", "PROPN", None)   # sin punto en el impreso
# Correcciones de la revisión (52 izq)
for _f in ("textus", "textu", "textum"):
    MANUAL_LEMMA[_f] = ("textus", "NOUN", None)
for _f in ("consensui", "consensus", "consensum", "consensu"):
    MANUAL_LEMMA[_f] = ("consensus", "NOUN", None)
for _f in ("ficta", "fictus", "fictum", "fictam"):
    MANUAL_LEMMA[_f] = ("fingo", "VERB", None)
MANUAL_LEMMA["professo"] = ("profiteor", "VERB", None)   # ex professo
MANUAL_LEMMA["Quare"] = ("quare", "ADV", "")
MANUAL_LEMMA["intantum"] = ("intantum", "ADV", "")   # como inquantum
MANUAL_LEMMA["contract"] = ("contractus", "NOUN", None)   # «de contract» sin punto
MANUAL_LEMMA["contrahen"] = ("contraho", "VERB", None)   # «de contrahen empt.» sin punto
for _f in ("Hostiensis", "hostiensis"):
    MANUAL_LEMMA[_f] = ("Hostiensis", "PROPN", None)   # Ho¬stien. (Enrique de Susa)
MANUAL_LEMMA["plus"] = ("plus", "ADV", "")
for _f in ("fanecas", "faneca", "fanecae", "fanecis"):
    MANUAL_LEMMA[_f] = ("faneca", "NOUN", None)   # fanega (medida castellana)
for _f in ("mercator", "mercatores", "mercatorum", "mercatoribus"):
    MANUAL_LEMMA[_f] = ("mercator", "NOUN", None)
for _f in ("Tenent", "Tenet", "Tenemus"):
    MANUAL_LEMMA[_f] = ("teneo", "VERB", None)
for _f in ("spontaneè", "spontanee"):
    MANUAL_LEMMA[_f] = ("spontanee", "ADV", "")
MANUAL_LEMMA["Filliuccius"] = ("Filliucius", "PROPN", None)   # grafía con cc
for _f in ("Fatemur", "fatemur", "fatetur", "fateor", "fatentur"):
    MANUAL_LEMMA[_f] = ("fateor", "VERB", None)
for _f in ("Azorium", "Azorio", "Azorius"):
    MANUAL_LEMMA[_f] = ("Azor", "PROPN", None)
for _f in ("tractatu", "tractatus", "tractatum", "tractatui"):
    MANUAL_LEMMA[_f] = ("tractatus", "NOUN", None)   # tra., tract. (en las citas)
# Correcciones de la revisión (50 der)
for _lem, _fs in (("quinto", ("Quintò", "quintò")), ("sexto", ("Sextò", "sextò")),
                  ("septimo", ("Septimò", "septimò")), ("octauo", ("Octauò", "octauò"))):
    for _f in _fs: MANUAL_LEMMA[_f] = (_lem, "ADV", "")
for _f in ("reliqui", "reliquis", "reliquos", "reliqua", "reliquae", "reliquum"):
    MANUAL_LEMMA[_f] = ("reliquus", "ADJ", None)
for _f in ("versiculo", "versiculus", "versiculum", "versiculi"):
    MANUAL_LEMMA[_f] = ("versiculus", "NOUN", None)   # vers. (en las citas)
MANUAL_LEMMA["fine"] = ("finis", "NOUN", "Case=Abl|Number=Sing")   # in fin., vers. fin.
# Correcciones de la revisión (50 izq)
for _f in ('authoribus', 'authores', 'authore', 'authoris', 'authorem', 'author', 'authorum'):
    MANUAL_LEMMA[_f] = ("auctor", "NOUN", None)
for _f in ('vltimo', 'ultimo', 'vltima', 'vltimum', 'vltimus', 'vltimae'):
    MANUAL_LEMMA[_f] = ("ultimus", "ADJ", None)
for _f in ('claudis', 'claudus', 'claudi', 'claudum'):
    MANUAL_LEMMA[_f] = ("claudus", "ADJ", None)
for _f in ('contrario',):
    MANUAL_LEMMA[_f] = ("contrarius", "ADJ", None)
for _f in ('excellentem', 'excellens', 'excellenti', 'excellentes'):
    MANUAL_LEMMA[_f] = ("excellens", "ADJ", None)
for _f in ('praestantem', 'praestans', 'praestanti', 'praestantes', 'præstantem', 'præstans'):
    MANUAL_LEMMA[_f] = ("praestans", "ADJ", None)
for _f in ('hordeaceus', 'hordeaceum', 'hordeacei'):
    MANUAL_LEMMA[_f] = ("hordeaceus", "ADJ", None)
for _f in ('furfuraceus', 'furfuraceum', 'furfuracei'):
    MANUAL_LEMMA[_f] = ("furfuraceus", "ADJ", None)
for _f in ('finali', 'finalis', 'finale'):
    MANUAL_LEMMA[_f] = ("finalis", "ADJ", None)
for _f in ("venustam", "venustus", "venusta", "venustum", "venustae", "venusti"):
    MANUAL_LEMMA[_f] = ("venustus", "ADJ", None)
MANUAL_LEMMA["carius"] = ("care", "ADV", "Degree=Cmp")   # vendere carius
MANUAL_LEMMA["vilius"] = ("uiliter", "ADV", "Degree=Cmp")   # emere vilius
MANUAL_LEMMA["Sa"] = ("Sa", "PROPN", None)   # Manuel de Sá
for _f in ("sequenti", "sequente", "sequens", "sequentem", "sequentis", "sequentibus"):
    MANUAL_LEMMA[_f] = ("sequor", "VERB", None)   # participio (dub. seq. = sequenti)
# Correcciones de la revisión (49 izq)
for _f in ("citatis", "citati", "citatos", "citatus", "citata"):
    MANUAL_LEMMA[_f] = ("cito", "VERB", None)
for _f in ("diuitibus", "diuites", "diuitum", "diuiti", "diuitem"):
    MANUAL_LEMMA[_f] = ("diues", "ADJ", None)
for _f in ("indubitata", "indubitatus", "indubitatum", "indubitatam"):
    MANUAL_LEMMA[_f] = ("indubitatus", "ADJ", None)
for _f in ("indubiè", "indubie"):
    MANUAL_LEMMA[_f] = ("indubie", "ADV", "")
for _f in ("palliatum", "palliatū", "palliatus", "palliata"):
    MANUAL_LEMMA[_f] = ("pallio", "VERB", None)
for _f in ("plerique", "pleraque", "plerumque"):
    MANUAL_LEMMA[_f] = ("plerusque", "ADJ", None)
MANUAL_LEMMA["Valent"] = ("Valentinus", "PROPN", None)   # sin punto en el impreso
MANUAL_LEMMA["Reginald"] = ("Reginaldus", "PROPN", None)   # sin punto en el impreso
# Correcciones de la revisión (48 der)
for _f in ('venditor', 'venditoris', 'venditori', 'venditorem', 'venditore', 'venditores', 'venditorum', 'venditoribus'):
    MANUAL_LEMMA[_f] = ("venditor", "NOUN", None)
for _f in ('mercatorem', 'mercatoris', 'mercatori', 'mercatore'):
    MANUAL_LEMMA[_f] = ("mercator", "NOUN", None)
for _f in ('mutuum', 'mutuo', 'mutui'):
    MANUAL_LEMMA[_f] = ("mutuum", "NOUN", None)
for _f in ('dubium', 'dubij', 'dubii', 'dubio', 'dubia'):
    MANUAL_LEMMA[_f] = ("dubium", "NOUN", None)
for _f in ('iusto',):
    MANUAL_LEMMA[_f] = ("iustus", "ADJ", None)
for _f in ('ementi', 'emens', 'ementem', 'ementis', 'emente', 'ementes'):
    MANUAL_LEMMA[_f] = ("emo", "VERB", None)
for _f in ('bellantia', 'bellans', 'bellantes'):
    MANUAL_LEMMA[_f] = ("bello", "VERB", None)
for _f in ('præcisè', 'praecisè', 'praecise', 'præcise'):
    MANUAL_LEMMA[_f] = ("praecise", "ADV", "")
for _f in ('Tria', 'tria'):
    MANUAL_LEMMA[_f] = ("tres", "NUM", None)
for _f in ('Primò', 'primò'):
    MANUAL_LEMMA[_f] = ("primo", "ADV", "")
for _f in ('Secundò', 'secundò'):
    MANUAL_LEMMA[_f] = ("secundo", "ADV", "")
for _f in ('Tertiò', 'tertiò'):
    MANUAL_LEMMA[_f] = ("tertio", "ADV", "")
for _f in ('Quartò', 'quartò'):
    MANUAL_LEMMA[_f] = ("quarto", "ADV", "")
# Superlativo y comparativo: lema del positivo
for _f in ("formalissimam", "formalissimus", "formalissima", "formalissimum", "formalissime"):
    MANUAL_LEMMA[_f] = ("formalis", "ADJ", None)
for _f in ("peior", "peioris", "peiori", "peiorem", "peiore", "peiores", "peius"):
    MANUAL_LEMMA[_f] = ("malus", "ADJ", None)
# vendi: infinitivo pasivo de vendo (LatinCy da «uo»)
MANUAL_LEMMA["vendi"] = ("vendo", "VERB", "Tense=Pres|VerbForm=Inf|Voice=Pass")
# schola (LatinCy da «scholarus»)
for _f in ("scholarum", "scholis", "scholae", "scholas", "scholam", "schola"):
    MANUAL_LEMMA[_f] = ("schola", "NOUN", None)
# Correcciones de la revisión (48 izq)
for _f in ("Cautè", "cautè", "Caute", "caute"):
    MANUAL_LEMMA[_f] = ("caute", "ADV", "")
for _f in ("aliò", "Aliò", "alio"):
    MANUAL_LEMMA[_f] = ("alio", "ADV", "")
for _f in ("Septima", "septima", "Septimam", "septimam"):
    MANUAL_LEMMA[_f] = ("septimus", "ADJ", None)
for _f in ("Certum", "certum"):
    MANUAL_LEMMA[_f] = ("certus", "ADJ", None)
for _f in ("Ignorantia", "ignorantia", "ignorantiam", "ignorantiae"):
    MANUAL_LEMMA[_f] = ("ignorantia", "NOUN", None)
for _f in ("Emptores", "Emptor", "Emptoribus"):
    MANUAL_LEMMA[_f] = ("emptor", "NOUN", None)
for _f in ("Obijcitur", "obijcitur", "obijcit", "Obijcit", "obiicitur"):
    MANUAL_LEMMA[_f] = ("obicio", "VERB", None)
for _f in ("coniuncta", "coniunctum", "coniunctus", "coniuncti"):
    MANUAL_LEMMA[_f] = ("coniungo", "VERB", None)
# creditum «crédito, venta a plazo» (ad creditum, pro credito, in credito)
for _f in ("creditum", "credito", "crediti", "credita", "creditis"):
    MANUAL_LEMMA[_f] = ("creditum", "NOUN", None)
# Correcciones de la revisión (47 der)
for _f in ("pactum", "pacto", "pacti", "pacta", "pactis"):
    MANUAL_LEMMA[_f] = ("pactum", "NOUN", None)
for _f in ("SVMMARIVM", "SUMMARIUM", "Summarium"):
    MANUAL_LEMMA[_f] = ("summarium", "NOUN", "Case=Nom|Gender=Neut|Number=Sing")
for _f in ("SECTIO", "Sectio"):
    MANUAL_LEMMA[_f] = ("sectio", "NOUN", "Case=Nom|Gender=Fem|Number=Sing")
for _f in ("constituto", "constitutum", "constituta", "constitutae"):
    MANUAL_LEMMA[_f] = ("constituo", "VERB", None)
for _f in ("extraordinariè", "extraordinarie"):
    MANUAL_LEMMA[_f] = ("extraordinarie", "ADV", "")
MANUAL_LEMMA["Mercatoribus"] = ("mercator", "NOUN", None)
# fenus/foenus «interés, ganancia» (grafía con oe)
for _f in ("foenus", "foenoris", "foenori", "foenore", "fenus", "fenoris"):
    MANUAL_LEMMA[_f] = ("fenus", "NOUN", None)
# moderatus / proportionatus como adjetivos (LatinCy da el verbo como lema)
for _f in ("moderatus", "moderati", "moderato", "moderatum", "moderata", "moderatae", "moderatam", "moderatis"):
    MANUAL_LEMMA[_f] = ("moderatus", "ADJ", None)
for _f in ("proportionatus", "proportionati", "proportionato", "proportionatum", "proportionata", "proportionatae", "proportionatam", "proportionatis"):
    MANUAL_LEMMA[_f] = ("proportionatus", "ADJ", None)
# quartus: LatinCy da a veces el lema en femenino (quarta)
for _f in ("Quarta", "quarta", "Quartam", "quartam"):
    MANUAL_LEMMA[_f] = ("quartus", "ADJ", None)
for _f in ("Quinta", "quinta", "Quintam", "quintam"):
    MANUAL_LEMMA[_f] = ("quintus", "ADJ", None)
# Regula con mayúscula (Quinta Regula): LatinCy la toma por nombre propio
for _f in ("Regula", "Regulam", "Regulae"):
    MANUAL_LEMMA[_f] = ("regula", "NOUN", None)
# Topónimos y gentilicios (marcados como lugares por lugares.tsv)
for _f in ("Hispalis", "Hispali", "Hispalim", "Hispale"):
    MANUAL_LEMMA[_f] = ("Hispalis", "PROPN", None)
for _f in ("Peruanus", "Peruani", "Peruano", "Peruanis", "Peruanum", "Peruanorum", "Peruiani"):
    MANUAL_LEMMA[_f] = ("Peruanus", "ADJ", None)
MANUAL_LEMMA["Panama"] = ("Panama", "PROPN", None)

# emptor (3.ª decl., «comprador»): LatinCy a veces lo toma por verbo (emo).
for _f in ("emptor", "emptoris", "emptori", "emptorem", "emptore",
           "emptores", "emptorum", "emptoribus"):
    MANUAL_LEMMA[_f] = ("emptor", "NOUN", None)
MANUAL_LEMMA["inquantum"] = ("inquantum", "SCONJ", "")   # in quantum, «en cuanto que»
# Topónimos de las Indias
MANUAL_LEMMA["Potosi"] = ("Potosi", "PROPN", None)
MANUAL_LEMMA["Potossi"] = ("Potosi", "PROPN", None)   # grafía de época
MANUAL_LEMMA["Limae"]  = ("Lima", "PROPN", None)
MANUAL_LEMMA["beatus"] = ("beatus", "ADJ", None)   # B. (beatus) ante nombre de santo
# Títulos jurídicos (ad l. Falcid., ad l. Aquil., ad Trebel.): adjetivos de lex/SC.
MANUAL_LEMMA["Falcidiam"]    = ("Falcidius", "ADJ", None)
MANUAL_LEMMA["Aquiliam"]     = ("Aquilius", "ADJ", None)
MANUAL_LEMMA["Trebellianum"] = ("Trebellianus", "ADJ", None)
for _f in ("glossa", "Glossa", "glosa"):
    MANUAL_LEMMA[_f] = ("glossa", "NOUN", None)   # expansión de glos.

# contractus (4.ª decl., «contrato»): LatinCy lo toma por participio de contraho.
# No se incluye contractum/contracta, que pueden ser participio.
for _f in ("contractus", "contractu", "contractui", "contractuum", "contractibus"):
    MANUAL_LEMMA[_f] = ("contractus", "NOUN", None)

# Doctores (expansión de DD.): sustantivo común, no nombre propio.
for _f in ("Doctores", "Doctorum", "Doctoribus", "Doctor"):
    MANUAL_LEMMA[_f] = ("doctor", "NOUN", None)

# DIctis: primera palabra del capítulo tras la inicial, con I mayúscula;
# participio de dico en ablativo absoluto («Dictis quae…»).
MANUAL_LEMMA["DIctis"] = ("dico", "VERB",
    "Aspect=Perf|Case=Abl|Gender=Neut|Number=Plur|VerbForm=Part|Voice=Pass")

# "n" suelta (p. ej. «Petrus Nau. n... lib.», signo dudoso del impreso):
# sin análisis latino; "n." con punto sigue siendo la abreviatura de numero.
MANUAL_LEMMA["n"] = ("n", "X", "")

# expensa (gasto): LatinCy lo toma por participio de expendo.
for _f in ("expensa", "expensae", "expensam", "expensas", "expensis", "expensarum"):
    MANUAL_LEMMA[_f] = ("expensa", "NOUN", None)

# Effroenata: LatinCy lo toma por nombre propio por la mayúscula.
for _f in ("Effroenata", "effroenata", "Effroenatam", "effroenatam"):
    MANUAL_LEMMA[_f] = ("effroenatus", "ADJ", None)

# LatinCy lematiza mal circumstantia (circumsto, circumstantius…).
# msd=None: se conserva la morfología que da el modelo.
for _f in ("circumstantia", "circumstantiae", "circumstantiam", "circumstantiis",
           "circumstantijs", "circumstantias", "circumstantiarum"):
    MANUAL_LEMMA[_f] = ("circumstantia", "NOUN", None)
# conuentionalis (adj. escolástico, LatinCy lo toma por sustantivo)
for _f in ("conuentionalis", "conuentionale", "conuentionali", "conuentionalem",
           "conuentionales", "conuentionalia", "conuentionalium", "conuentionalibus"):
    MANUAL_LEMMA[_f] = ("conuentionalis", "ADJ", None)
TEI_NS  = "http://www.tei-c.org/ns/1.0"
TEI     = f"{{{TEI_NS}}}"

# Ancestros que excluyen la anotación
EXCLUDE_ANCESTORS = {"corr", "supplied"}  # "bibl" habilitado: se anota igual que el resto del texto

# Ancestros que excluyen solo la anotación directa
# (el <w> de <abbr> no se anota; el de <expan> sí)
ABBR_TAG   = f"{TEI}abbr"
EXPAN_TAG  = f"{TEI}expan"
ORIG_TAG   = f"{TEI}orig"
REG_TAG    = f"{TEI}reg"

# Palabras cuya ortografía diplomáticamente correcta (según la regla
# posicional del macrón: medial -> n) LatinCy lematiza mal, porque su
# vocabulario de entrenamiento solo reconoce bien la variante asimilada
# con m (más común en ediciones modernas). Se consulta al modelo con la
# forma de esta lista en vez de la real; el texto guardado en el XML
# (el que ve el lector) no se toca — igual que se hace con ſ->s para la
# consulta al modelo, sin cambiar lo que se muestra.
NLP_QUERY_OVERRIDES = {
    'quocunque': 'quocumque',
    'Quocunque': 'Quocumque',
}


def _nlp_query_text(norm: str) -> str:
    """Texto a enviar al modelo para lematizar: usa la forma que el
    modelo reconoce mejor cuando difiere de la forma diplomática real."""
    return NLP_QUERY_OVERRIDES.get(norm, norm)


def local(tag: str) -> str:
    """Devuelve el nombre local del tag sin namespace."""
    return tag.split("}")[-1] if "}" in tag else tag


def is_excluded(elem) -> bool:
    """True si el <w> tiene un ancestro que excluye la anotación."""
    for anc in elem.iterancestors():
        if local(anc.tag) in EXCLUDE_ANCESTORS:
            return True
    return False


def is_in_abbr(elem) -> bool:
    """True si el <w> está dentro de <abbr> (no se anota)."""
    for anc in elem.iterancestors():
        if anc.tag == ABBR_TAG:
            return True
    return False


def get_norm_text(w_elem) -> str:
    """
    Extrae el texto normalizado de un <w>:
    - Concatena todo el texto del elemento (incluye texto de hijos como <lb>)
    - Elimina el guion de partición al final si hay <lb break='no'>
    """
    parts = []
    for node in w_elem.iter():
        if node.text:
            parts.append(node.text)
        if node.tail and node is not w_elem:
            parts.append(node.tail)
    text = "".join(parts).strip()
    # Quitar guion final de partición
    if text.endswith("-"):
        text = text[:-1]
    return text


def morph_to_msd(token) -> str:
    """Convierte el objeto Morphology de spaCy a string pipe-separated."""
    m = token.morph
    if not m:
        return ""
    return str(m).replace("|", "|")  # ya viene en formato Feature=Val|...


def collect_w_elements(tree):
    """
    Devuelve lista de (w_elem, norm_text, reg_pair_w) donde:
    - w_elem: el elemento <w> a anotar
    - norm_text: texto normalizado para pasar al NLP
    - reg_pair_w: si w_elem es <orig><w>, el <reg><w> correspondiente
                  para copiarle los atributos; None si no aplica
    """
    results = []
    root = tree.getroot()

    for w in root.iter(f"{TEI}w"):
        # Excluir por ancestros bloqueantes
        if is_excluded(w):
            continue
        # Castellano u otra lengua (<foreign>): no se analiza como latín
        if any(a.tag.endswith("}foreign") for a in w.iterancestors()):
            continue

        # Excluir si está en <abbr>
        if is_in_abbr(w):
            continue

        parent = w.getparent()
        if parent is None:
            continue

        parent_tag = local(parent.tag)
        grandparent = parent.getparent()
        grandparent_tag = local(grandparent.tag) if grandparent is not None else ""

        # <choice><abbr><w> / <expan><w>
        if parent_tag == "expan" and grandparent_tag == "choice":
            norm = get_norm_text(w)
            if norm:
                results.append((w, norm, None))
            continue

        # <choice><sic><w> / <corr><w>
        # Usamos el texto de <corr><w> para el NLP (forma correcta);
        if parent_tag == "sic" and grandparent_tag == "choice":
            corr_w = None
            for sibling in grandparent:
                if local(sibling.tag) == "corr":
                    corr_children = list(sibling)
                    if corr_children and local(corr_children[0].tag) == "w":
                        corr_w = corr_children[0]
                    elif corr_children and local(corr_children[0].tag) == "choice":
                        # corr contiene un choice anidado (orig=diplomatico con
                        # s larga / reg=forma plana). Usar reg/w para el NLP y
                        # como destino de copia de atributos.
                        # También choice abbr/expan: corrección que es una
                        # abreviatura ({Rginald.|Reginald.} → expan Reginaldus).
                        for ch in corr_children[0]:
                            if local(ch.tag) in ("reg", "expan"):
                                reg_children = list(ch)
                                if reg_children and local(reg_children[0].tag) == "w":
                                    corr_w = reg_children[0]
                                break
                    break
            if corr_w is not None:
                norm = get_norm_text(corr_w)
                if norm:
                    # w_elem = sic/w, reg_w = corr/w (destino de copia)
                    results.append((w, norm, corr_w))
            else:
                # No hay corr: anotar con el texto del sic directamente
                norm = get_norm_text(w)
                if norm:
                    results.append((w, norm, None))
            continue

        # <choice><orig><w> / <reg><w>
        if parent_tag == "orig" and grandparent_tag == "choice":
            # Buscar el <reg><w> hermano
            reg_w = None
            for sibling in grandparent:
                if local(sibling.tag) == "reg":
                    reg_children = list(sibling)
                    if reg_children and local(reg_children[0].tag) == "w":
                        reg_w = reg_children[0]
                    break
            if reg_w is not None:
                norm = get_norm_text(reg_w)
                if norm:
                    # Anota el orig/w, con reg_w como destino de copia
                    results.append((w, norm, reg_w))
            else:
                # No hay reg, anotar directamente
                norm = get_norm_text(w)
                if norm:
                    results.append((w, norm, None))
            continue

        if parent_tag == "reg" and grandparent_tag == "choice":
            # Ya fue manejado arriba (vía orig); si hay un orig no lo procesamos de nuevo
            has_orig = any(local(s.tag) == "orig" for s in grandparent)
            if has_orig:
                continue
            # No hay orig → anotar directamente
            norm = get_norm_text(w)
            if norm:
                results.append((w, norm, None))
            continue

        # <w> suelto (sin choice especial)
        norm = get_norm_text(w)
        if norm:
            results.append((w, norm, None))

    return results


def sentence_of(w_elem):
    """La <s> que contiene a w_elem, o None."""
    for anc in w_elem.iterancestors():
        if anc.tag == f"{TEI}s":
            return anc
    return None


def analyse_in_context(nlp, items, group=sentence_of):
    """
    Analiza las palabras agrupadas por oración <s>. Devuelve una lista
    paralela a items con (token_spacy | None, n, head, deprel).
    Las palabras fuera de toda <s> se devuelven con token None.
    `group(w)` da la unidad de análisis de cada palabra (por defecto su <s>;
    onate_sentences.py agrupa las partes de una oración partida entre
    columnas para analizarla entera).
    """
    from spacy.tokens import Doc
    groups, order = {}, []
    for k, (w_elem, norm, _) in enumerate(items):
        key = group(w_elem)   # el propio elemento (no id(): lxml reutiliza ids)
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(k)

    out = [None] * len(items)
    for key in order:
        idx = groups[key]
        if key is None:
            continue
        words = ["".join(_nlp_query_text(items[k][1]).split()) or "_" for k in idx]
        # Cada palabra pasa por el tokenizador de LatinCy (que normaliza u/v,
        # i/j, acentos… igual que cuando se analizaba suelta) y luego se unen
        # en un solo Doc para que el modelo vea la oración entera.
        tdocs = [nlp.tokenizer(w) for w in words]
        doc = Doc.from_docs([td for td in tdocs if len(td)], ensure_whitespace=True)
        # from_docs marca el inicio de oración en cada palabra unida; se fija
        # explícitamente que la <s> es UNA sola oración (el analizador respeta
        # los límites ya establecidos)
        for t in doc[1:]:
            t.is_sent_start = False
        # Posición de cada palabra en el texto del Doc. La correspondencia
        # token → palabra se hace por posición en el texto (no por índice),
        # porque algún componente de LatinCy puede volver a dividir tokens
        # (enclíticos -que, -ne…) y desplazar los índices.
        starts, pos = [], 0
        for td in tdocs:
            if len(td):
                at = doc.text.find(td.text, pos)
                at = pos if at < 0 else at
                starts.append(at); pos = at + len(td.text)
            else:
                starts.append(None)
        valid = [(st, wi) for wi, st in enumerate(starts) if st is not None]
        import bisect
        keys = [st for st, _ in valid]

        for _, proc in nlp.pipeline:
            doc = proc(doc)

        def word_of(tok):
            j = bisect.bisect_right(keys, tok.idx) - 1
            return valid[j][1] if j >= 0 else None

        by_word = {}
        for tok in doc:
            wi = word_of(tok)
            if wi is not None:
                by_word.setdefault(wi, []).append(tok)
        for wi, k in enumerate(idx):
            toks = by_word.get(wi)
            if not toks:
                continue
            # rasgos: el primer token de la palabra (como cuando se analizaba
            # suelta); sintaxis: el token cuyo núcleo está fuera de la palabra
            main = next((t for t in toks if t.head.i == t.i or word_of(t.head) != wi), toks[0])
            hw = None if main.head.i == main.i else word_of(main.head)
            head = 0 if hw is None or hw == wi else hw + 1
            out[k] = (toks[0], wi + 1, head, main.dep_ or "")
    return out


def annotate(input_path: Path, output_path: Path, model_name: str, dry_run: bool,
             per_word: bool = False, cambios: str = None):
    parser = etree.XMLParser(remove_blank_text=False)
    tree   = etree.parse(str(input_path), parser)

    items = collect_w_elements(tree)
    if not items:
        print("No se encontraron <w> para anotar.", file=sys.stderr)
        return

    mode = "palabra a palabra" if per_word else "por oración"
    print(f"→ {len(items)} tokens a anotar con {model_name} ({mode})", file=sys.stderr)

    import spacy
    nlp = spacy.load(model_name)

    texts  = [_nlp_query_text(norm) for _, norm, _ in items]
    norms  = [norm for _, norm, _ in items]
    elems  = [(w, reg) for w, _, reg in items]

    # Análisis en contexto (por oración); lo que quede fuera de <s>, suelto
    ctx = [None] * len(items) if per_word else analyse_in_context(nlp, items)
    loose = [k for k, c in enumerate(ctx) if c is None]
    loose_docs = dict(zip(loose, nlp.pipe([texts[k] for k in loose], batch_size=256)))

    changed = {"lemma": 0, "pos": 0, "msd": 0}
    examples, all_changes = [], []
    annotated = with_deps = 0
    for k, ((w_elem, reg_w), norm) in enumerate(zip(elems, norms)):
        tok = ctx[k][0] if ctx[k] is not None else None
        doc = None if tok is not None else loose_docs.get(k)
        # Override manual (nombres propios que LatinCy lematiza mal)
        is_digit = norm.isdigit()
        is_manual = norm in MANUAL_LEMMA
        if is_digit:
            lemma, pos, msd = norm, "NUM", ""
        elif is_manual:
            lemma, pos, msd = MANUAL_LEMMA[norm]
            if msd is None:   # conservar la morfología de LatinCy
                _t = tok if tok is not None else (doc[0] if doc else None)
                msd = morph_to_msd(_t) if _t is not None else ""
                if pos in ("NOUN", "ADJ", "PROPN") and msd:
                    # rasgos verbales de un análisis previo como participio
                    _verb = ("Aspect=", "VerbForm=", "Voice=", "Tense=", "Mood=", "Person=")
                    msd = "|".join(f for f in msd.split("|") if not f.startswith(_verb))
        else:
            if tok is None:
                if not doc:
                    continue
                tok = doc[0]  # palabra suelta (fuera de <s>)
            lemma = tok.lemma_ or ""
            pos   = tok.pos_  or ""
            msd   = morph_to_msd(tok)

        # cuánto cambia respecto de la anotación anterior (si la había)
        for att, new in (("lemma", lemma), ("pos", pos), ("msd", msd)):
            old = w_elem.get(att)
            if old is not None and old != new:
                changed[att] += 1
                all_changes.append((norm, att, old, new))
                if len(examples) < 12 and att != "msd":
                    examples.append(f"{norm}: {att} {old} → {new}")

        deps = ctx[k][1:] if ctx[k] is not None else None
        if not dry_run:
            for target in (w_elem, reg_w):
                if target is None:
                    continue
                target.set("lemma", lemma)
                target.set("pos",   pos)
                if msd:
                    target.set("msd", msd)
                elif "msd" in target.attrib:
                    del target.attrib["msd"]
                if is_manual:
                    target.set("manual", "1")
                if deps is not None:
                    n, head, deprel = deps
                    target.set("n", str(n))
                    target.set("head", str(head))
                    if deprel:
                        target.set("deprel", deprel)
                else:
                    for att in ("n", "head", "deprel"):
                        target.attrib.pop(att, None)
        else:
            print(f"  {w_elem.text or ''!r:20} → lemma={lemma} pos={pos} msd={msd}")

        annotated += 1
        if deps is not None:
            with_deps += 1

    print(f"✓ {annotated} tokens anotados, {with_deps} con dependencias", file=sys.stderr)
    if any(changed.values()):
        print(f"  Cambios respecto de la anotación anterior: lema {changed['lemma']}, "
              f"categoría {changed['pos']}, morfología {changed['msd']}", file=sys.stderr)
        for e in examples:
            print(f"    {e}", file=sys.stderr)
    if cambios:
        Path(cambios).parent.mkdir(parents=True, exist_ok=True)
        with open(cambios, "w", encoding="utf-8") as fh:
            fh.write("palabra\tcampo\tantes\tahora\n")
            for r in all_changes:
                fh.write("\t".join(r) + "\n")
        print(f"  Todos los cambios → {cambios}", file=sys.stderr)

    if not dry_run:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        tree.write(str(output_path), encoding="UTF-8", xml_declaration=True,
                   pretty_print=True)
        print(f"✓ Guardado: {output_path}", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description="Anota morfológicamente el TEI src/ con latincy")
    ap.add_argument("input", help="Archivo src/ TEI a anotar")
    ap.add_argument("--out", default=None,
                    help="Archivo de salida (default: sobreescribe el input)")
    ap.add_argument("--model", default="la_core_web_lg",
                    help="Modelo spaCy a usar (default: la_core_web_lg)")
    ap.add_argument("--dry-run", action="store_true",
                    help="Mostrar anotaciones sin modificar el archivo")
    ap.add_argument("--cambios", metavar="TSV",
                    help="Escribir en un TSV todos los cambios respecto de la anotación anterior")
    ap.add_argument("--por-palabra", action="store_true",
                    help="Analizar cada palabra suelta, sin contexto ni dependencias (comportamiento anterior)")
    args = ap.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: no existe {input_path}", file=sys.stderr)
        sys.exit(1)

    output_path = Path(args.out) if args.out else input_path
    annotate(input_path, output_path, args.model, args.dry_run, per_word=args.por_palabra,
             cambios=args.cambios)


if __name__ == "__main__":
    main()
