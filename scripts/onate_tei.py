import re
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
onate_tei.py
────────────
Construcción del árbol TEI XML a partir de tokens normalizados.
Importa de onate_tokens y onate_bibl.
"""

from lxml import etree
from onate_tokens import (
    TEI_NS, XI_NS, PC_TYPES,
    ABBREV_EXPAN, ABBREV_SEMICOLON_EXPAN, ABBREV_NO_DOT, ORIG_REG, MACRON_MAP, LONG_S, ORIG_CHARS,
    _apply_long_s_roots, apply_abbrev_tags, tokenize, classify_tag,
)
from onate_bibl import join_split_words, group_bibl_tokens, group_legal_tokens

# ── Overrides de s larga por línea de staging ────────────────────────────────
# Notación en staging: [-palabra] suprime s larga; [+palabra] la fuerza.
# Se actualiza por bloque antes de emitir sus tokens.
_LONG_S_OVERRIDES: dict = {}   # palabra.lower() → True (forzar) | False (suprimir)

_LS_COUNT: dict = {}           # apariciones ya emitidas de cada palabra marcada

def set_long_s_overrides(overrides: dict) -> None:
    global _LONG_S_OVERRIDES, _LS_COUNT
    _LONG_S_OVERRIDES = overrides or {}
    _LS_COUNT = {}


def _ls_override_for(key: str):
    """Override de s larga para ESTA aparición de key (o None); avanza el contador.
    Formato nuevo: {clave: {n: valor}}; formato antiguo (por párrafo): {clave: valor}."""
    entry = _LONG_S_OVERRIDES.get(key)
    if entry is None:
        return None
    if not isinstance(entry, dict):
        return entry
    n = _LS_COUNT.get(key, 0)
    _LS_COUNT[key] = n + 1
    return entry.get(n, entry.get("all"))


def _ls_override_peek(key: str):
    """Override válido para todo el párrafo (palabras partidas): no avanza el contador."""
    entry = _LONG_S_OVERRIDES.get(key)
    return entry.get("all") if isinstance(entry, dict) else entry


def _collect_ls_overrides(lines: list) -> dict:
    """Convierte las marcas por línea en {clave: {n_en_el_párrafo: valor}}."""
    import re as _re
    out, seen = {}, {}
    for line in lines:
        for k, v in line.get("long_s_overrides", {}).items():   # formato antiguo
            out[k] = {"all": v}
        for key, val, occ in line.get("long_s_marks", []):
            if occ == "split":                       # palabra partida entre líneas
                out["split:" + key] = {"all": val}
                continue
            out.setdefault(key, {})[seen.get(key.rstrip("."), 0) + occ] = val
        for w in _re.findall(r"\w+", line.get("text", "")):
            w = w.lower()
            seen[w] = seen.get(w, 0) + 1
    return out

# ── Mapa de macrones por posición
# Final → sustituye vocal+m; medial → sustituye vocal+n
_MACRON_FINAL = {"ā": "am", "ē": "em", "ī": "im", "ō": "om", "ô": "on", "ū": "um",
                 "Ā": "Am", "Ē": "Em", "Ī": "Im", "Ō": "Om", "Ū": "Um"}
_MACRON_MEDIAL = {"ā": "an", "ē": "en", "ī": "in", "ō": "on", "ô": "on", "ū": "un",
                  "Ā": "An", "Ē": "En", "Ī": "In", "Ō": "On", "Ū": "Un"}
# Tilde (~) del impreso: misma función que el macrón (pretiũ = pretium).
_TILDE = {"ã": "ā", "ẽ": "ē", "ĩ": "ī", "õ": "ō", "ũ": "ū", "Ã": "Ā", "Ẽ": "Ē", "Ĩ": "Ī", "Õ": "Ō", "Ũ": "Ū"}
for _t, _m in _TILDE.items():
    _MACRON_FINAL[_t] = _MACRON_FINAL[_m]; _MACRON_MEDIAL[_t] = _MACRON_MEDIAL[_m]
_MACRON_CHARS  = set(_MACRON_FINAL)

# Palabras en que el macrón final NO vale m (excepciones a la regla de
# posición). Equivale a escribir ô en el staging, pero sin tener que
# recordarlo: nō = non.
_MACRON_WORDS = {"nō": "non", "Nō": "Non", "NŌ": "NON"}


_STAGING_TO_DISPLAY = str.maketrans({"ô": "ō"})

def _to_display(t: str) -> str:
    return t.translate(_STAGING_TO_DISPLAY)

def _diplomatic_sic(text: str) -> str:
    """Forma diplomática de la errata impresa (<sic>): s larga y æ/œ."""
    ls = LONG_S.get(text.lower()) or _apply_long_s_roots(text) or text
    if text[:1].isupper():
        ls = ls[:1].upper() + ls[1:]
    return (ls.replace("ae", "æ").replace("Ae", "Æ")
              .replace("oe", "œ").replace("Oe", "Œ"))


def _diplomatic_split(left: str, right: str):
    """_diplomatic_sic sobre la palabra entera, repartida entre las dos mitades."""
    full = _diplomatic_sic(left + right)
    i = len(left) - (left.lower().count("ae") + left.lower().count("oe"))
    return full[:i], full[i:]



_OE_HIATO = re.compile(r"(?i)^(poe[mt]|coe[mprtu])")   # poeta, poema, coemptio, coepi, coerceo…

def _oe_lig(t: str) -> str:
    """oe → œ, salvo en palabras con hiato (po-eta, co-emptio), que no llevan ligadura."""
    if _OE_HIATO.match(t.lstrip("[*@")):
        return t
    return t.replace("oe", "œ").replace("Oe", "Œ")

def _emit_corr_w(corr_el, corr_text: str):
    """<w> de <corr>, con choice orig/reg si la forma corregida lleva s larga,
    o choice abbr/expan si es una abreviatura conocida ({Rginald.|Reginald.})."""
    from onate_tokens import ABBREV_WITH_DOT as _AWD, ABBREV_EXPAN as _AEX
    if corr_text in _AWD or corr_text.lower() in _AWD:
        exp = _AEX.get(corr_text) or _AEX.get(corr_text.lower())
        if exp:
            inner = etree.SubElement(corr_el, f"{{{TEI_NS}}}choice")
            etree.SubElement(etree.SubElement(inner, f"{{{TEI_NS}}}abbr"), f"{{{TEI_NS}}}w").text = corr_text
            etree.SubElement(etree.SubElement(inner, f"{{{TEI_NS}}}expan"), f"{{{TEI_NS}}}w").text = exp
            return
    ls = LONG_S.get(corr_text.lower()) or _apply_long_s_roots(corr_text)
    if ls and ls != corr_text:
        if corr_text[:1].isupper():
            ls = ls[:1].upper() + ls[1:]
        inner = etree.SubElement(corr_el, f"{{{TEI_NS}}}choice")
        w_o = etree.SubElement(etree.SubElement(inner, f"{{{TEI_NS}}}orig"), f"{{{TEI_NS}}}w")
        w_o.text = ls
        w_r = etree.SubElement(etree.SubElement(inner, f"{{{TEI_NS}}}reg"), f"{{{TEI_NS}}}w")
        w_r.text = corr_text
    else:
        etree.SubElement(corr_el, f"{{{TEI_NS}}}w").text = corr_text

def _norm_expan(t: str) -> str:
    """Forma expandida regularizada: sin s larga ni ligaduras."""
    return (_reg_e(t).replace("ſ", "s").replace("æ", "ae").replace("Æ", "Ae")
             .replace("œ", "oe").replace("Œ", "Oe"))


def _reg_e(t: str) -> str:
    """Forma regularizada: e caudata (ę) = ae."""
    return t.replace("ę", "ae").replace("Ę", "Ae")


def _expand_macrons(text: str) -> str | None:
    """
    Expande macrones según la LETRA que sigue inmediatamente (no solo
    la posición dentro de la palabra):
      sigue labial (b, p, m)      → vocal + m  (asimilación: cōp→comp)
      sigue cualquier otra letra  → vocal + n  (cōs→cons, cūq→cunq)
      sigue ¬ (palabra continúa
        en línea/col. siguiente,
        letra real desconocida)   → vocal + n  (cō¬→con¬, como siempre)
      no sigue nada (puntuación,
        espacio, fin real)        → vocal + m  (quidē→quidem, sequendū,→sequendum,)
    Devuelve la forma expandida o None si no hay macrones.
    """
    if not any(c in text for c in _MACRON_CHARS):
        return None
    if text in _MACRON_WORDS:
        return _MACRON_WORDS[text]
    result = []
    n = len(text)
    for idx, ch in enumerate(text):
        if ch not in _MACRON_CHARS:
            result.append(ch); continue
        nxt = text[idx + 1] if idx + 1 < n else ''
        if nxt.isalpha() and nxt.lower() in "bpm":
            expansion = _MACRON_FINAL[ch]
        elif nxt.isalpha() or nxt == '¬':
            expansion = _MACRON_MEDIAL[ch]
        else:
            expansion = _MACRON_FINAL[ch]
        result.append(expansion)
    return "".join(result)


def add_w(parent, text: str, expansion: str = None, is_abbrev: bool = False):
    """
    Añade <w> al parent con el encoding correcto:
      - <choice><abbr><w/><expan> si es abreviatura
      - <choice><orig><w/><reg>  si es grafía original (ORIG_REG o ae→æ)
      - <w> simple si no hay choice
    """
    # ORIG_REG manual tiene prioridad absoluta
    reg = ORIG_REG.get(text) or ORIG_REG.get(text.replace("ſ", "s"))

    # s larga: lookup en LONG_S (case-insensitive, preserva mayúscula inicial)
    long_s_orig = None
    _ls_override = _ls_override_for(text.lower().replace('\u2060', ''))  # True=forzar, False=suprimir, str=forma exacta
    if isinstance(_ls_override, str):
        orig_form = _ls_override
        if text and text.isupper():
            orig_form = orig_form.upper()
        elif text and text[0].isupper():
            orig_form = orig_form[0].upper() + orig_form[1:]
        if orig_form != text:
            long_s_orig = orig_form
    elif _ls_override is not False:  # None (sin override) o True (forzar) -> proceder
        key = text.lower()
        if key in LONG_S:
            orig_form = LONG_S[key]
            # Preservar mayúscula inicial si la tiene
            if text and text.isupper():
                orig_form = orig_form.upper()
            elif text and text[0].isupper():
                orig_form = orig_form[0].upper() + orig_form[1:]
            if orig_form != text:
                long_s_orig = orig_form
        elif not reg:
            long_s_orig = _apply_long_s_roots(text)

    # Detección automática ae→æ, oe→œ y ę→ae (solo si no hay ya un choice)
    # Aplicar æ/œ sobre long_s_orig si contiene dígrafos ae/oe sin convertir
    if long_s_orig:
        if "ae" in long_s_orig:
            long_s_orig = long_s_orig.replace("ae", "æ").replace("Ae", "Æ")
        if "oe" in long_s_orig:
            long_s_orig = _oe_lig(long_s_orig)
        if long_s_orig == text:
            long_s_orig = None
    # Aplicar æ/œ sobre long_s_orig si contiene dígrafos ae/oe sin convertir
    if long_s_orig:
        if "ae" in long_s_orig:
            long_s_orig = long_s_orig.replace("ae", "æ").replace("Ae", "Æ")
        if "oe" in long_s_orig:
            long_s_orig = _oe_lig(long_s_orig)
        if long_s_orig == text:
            long_s_orig = None
    ae_orig = None
    ae_reg  = None
    if not reg and not long_s_orig and not is_abbrev:
        if "ae" in text:
            ae_orig = text.replace("ae", "æ")
            if ae_orig == text:
                ae_orig = None
        elif ("oe" in text or "Oe" in text) and _oe_lig(text) != text:
            ae_orig = _oe_lig(text)
            if ae_orig == text:
                ae_orig = None
        elif "ę" in text or "Ę" in text:
            ae_reg  = text.replace("ę", "ae").replace("Ę", "Ae")
            if ae_reg == text:
                ae_orig = ae_reg = None
            else:
                ls = LONG_S.get(ae_reg) or LONG_S.get(ae_reg.lower()) or _apply_long_s_roots(ae_reg) or ae_reg
                ae_orig = ls.replace("ae", "ę").replace("æ", "ę").replace("Ae", "Ę").replace("Æ", "Ę")

    if is_abbrev and expansion:
        tag_type = classify_tag(text, expansion)

        choice = etree.SubElement(parent, f"{{{TEI_NS}}}choice")
        if tag_type == "abbr":
            inner  = etree.SubElement(choice, f"{{{TEI_NS}}}abbr")
            if long_s_orig:
                # choice anidado dentro de abbr: diſp. / disp.
                ic     = etree.SubElement(inner, f"{{{TEI_NS}}}choice")
                io     = etree.SubElement(ic,    f"{{{TEI_NS}}}orig")
                w      = etree.SubElement(io,    f"{{{TEI_NS}}}w")
                w.text = long_s_orig
                ir     = etree.SubElement(ic,    f"{{{TEI_NS}}}reg")
                w_r    = etree.SubElement(ir,    f"{{{TEI_NS}}}w")
                w_r.text = text
            else:
                w      = etree.SubElement(inner, f"{{{TEI_NS}}}w")
                w.text = text
            expan  = etree.SubElement(choice, f"{{{TEI_NS}}}expan")
            w_exp  = etree.SubElement(expan,  f"{{{TEI_NS}}}w")
            w_exp.text = expansion
        else:  # orig
            inner  = etree.SubElement(choice, f"{{{TEI_NS}}}orig")
            w      = etree.SubElement(inner,  f"{{{TEI_NS}}}w")
            w.text = text
            reg_el = etree.SubElement(choice, f"{{{TEI_NS}}}reg")
            w_reg  = etree.SubElement(reg_el, f"{{{TEI_NS}}}w")
            w_reg.text = expansion
    elif reg:
        choice = etree.SubElement(parent, f"{{{TEI_NS}}}choice")
        orig   = etree.SubElement(choice, f"{{{TEI_NS}}}orig")
        if long_s_orig:
            # choice anidado: orig=diplomático(vſu) / reg=grafía-v(vsu)
            inner      = etree.SubElement(orig,  f"{{{TEI_NS}}}choice")
            inner_orig = etree.SubElement(inner, f"{{{TEI_NS}}}orig")
            w          = etree.SubElement(inner_orig, f"{{{TEI_NS}}}w")
            w.text     = long_s_orig
            inner_reg  = etree.SubElement(inner, f"{{{TEI_NS}}}reg")
            w_inner    = etree.SubElement(inner_reg,  f"{{{TEI_NS}}}w")
            w_inner.text = text
        else:
            w      = etree.SubElement(orig, f"{{{TEI_NS}}}w")
            # forma diplomática con ligaduras (praetij → prætij)
            w.text = (text.replace("ae", "æ").replace("Ae", "Æ")
                          .replace("oe", "œ").replace("Oe", "Œ"))
        reg_el = etree.SubElement(choice, f"{{{TEI_NS}}}reg")
        w_reg  = etree.SubElement(reg_el, f"{{{TEI_NS}}}w")
        w_reg.text = reg
    elif long_s_orig:
        macron_exp = _expand_macrons(long_s_orig) if any(c in long_s_orig for c in MACRON_MAP) else None
        if macron_exp and macron_exp != long_s_orig:
            outer  = etree.SubElement(parent, f"{{{TEI_NS}}}choice")
            abbr   = etree.SubElement(outer,  f"{{{TEI_NS}}}abbr")
            inner  = etree.SubElement(abbr,   f"{{{TEI_NS}}}choice")
            orig   = etree.SubElement(inner,  f"{{{TEI_NS}}}orig")
            w      = etree.SubElement(orig,   f"{{{TEI_NS}}}w")
            w.text = long_s_orig
            reg_el = etree.SubElement(inner,  f"{{{TEI_NS}}}reg")
            w_reg  = etree.SubElement(reg_el, f"{{{TEI_NS}}}w")
            w_reg.text = _reg_e(text)
            expan  = etree.SubElement(outer,  f"{{{TEI_NS}}}expan")
            w_exp  = etree.SubElement(expan,  f"{{{TEI_NS}}}w")
            w_exp.text = _norm_expan(macron_exp)
        else:
            choice = etree.SubElement(parent, f"{{{TEI_NS}}}choice")
            orig   = etree.SubElement(choice, f"{{{TEI_NS}}}orig")
            w      = etree.SubElement(orig,   f"{{{TEI_NS}}}w")
            w.text = long_s_orig
            reg_el = etree.SubElement(choice, f"{{{TEI_NS}}}reg")
            w_reg  = etree.SubElement(reg_el, f"{{{TEI_NS}}}w")
            w_reg.text = _reg_e(text)
    elif ae_orig:
        macron_exp = _expand_macrons(text) if any(c in text for c in MACRON_MAP) else None
        if macron_exp and macron_exp != text:
            outer  = etree.SubElement(parent, f"{{{TEI_NS}}}choice")
            abbr   = etree.SubElement(outer,  f"{{{TEI_NS}}}abbr")
            inner  = etree.SubElement(abbr,   f"{{{TEI_NS}}}choice")
            orig   = etree.SubElement(inner,  f"{{{TEI_NS}}}orig")
            w      = etree.SubElement(orig,   f"{{{TEI_NS}}}w")
            w.text = _to_display(ae_orig)
            reg_el = etree.SubElement(inner,  f"{{{TEI_NS}}}reg")
            w_reg  = etree.SubElement(reg_el, f"{{{TEI_NS}}}w")
            w_reg.text = _to_display(ae_reg if ae_reg else text)
            expan  = etree.SubElement(outer,  f"{{{TEI_NS}}}expan")
            w_exp  = etree.SubElement(expan,  f"{{{TEI_NS}}}w")
            w_exp.text = _norm_expan(macron_exp)
        else:
            choice = etree.SubElement(parent, f"{{{TEI_NS}}}choice")
            orig   = etree.SubElement(choice, f"{{{TEI_NS}}}orig")
            w      = etree.SubElement(orig,   f"{{{TEI_NS}}}w")
            w.text = ae_orig
            reg_el = etree.SubElement(choice, f"{{{TEI_NS}}}reg")
            w_reg  = etree.SubElement(reg_el, f"{{{TEI_NS}}}w")
            w_reg.text = ae_reg if ae_reg else text
    else:
        # Macrones en texto plano (no marcado como abbrev por Transkribus)
        macron_exp = _expand_macrons(text) if not is_abbrev else None
        if macron_exp and macron_exp != text:
            choice = etree.SubElement(parent, f"{{{TEI_NS}}}choice")
            abbr   = etree.SubElement(choice, f"{{{TEI_NS}}}abbr")
            w      = etree.SubElement(abbr,   f"{{{TEI_NS}}}w")
            w.text = _to_display(text)
            expan  = etree.SubElement(choice, f"{{{TEI_NS}}}expan")
            w_exp  = etree.SubElement(expan,  f"{{{TEI_NS}}}w")
            w_exp.text = _norm_expan(macron_exp)
        else:
            w = etree.SubElement(parent, f"{{{TEI_NS}}}w")
            w.text = text


def apply_long_s_to_split(left: str, right: str):
    """
    Aplica LONG_S (y como fallback LONG_S_ROOTS) a una palabra partida por lb.
    Reconstruye la palabra completa, busca la forma diplomática y distribuye
    las grafías entre left y right según la longitud original.
    Devuelve (orig_left, orig_right) o (None, None) si no aplica.
    """
    full = left + right
    key = full.lower()
    # Respetar override [-palabra] del staging
    if _ls_override_peek(key) is False or _ls_override_peek("split:" + key) is False:
        return None, None
    if key in LONG_S:
        orig_full = LONG_S[key]
    else:
        orig_full = _apply_long_s_roots(full)
        if orig_full is None:
            return None, None
    # Preservar mayúscula inicial
    if full and full.isupper():
        orig_full = orig_full.upper()
    elif full and full[0].isupper():
        orig_full = orig_full[0].upper() + orig_full[1:]
    if orig_full == full:
        return None, None
    # Punto de corte en la forma diplomática: recorrerla contando æ/œ como dos
    # letras del original, hasta cubrir la primera mitad. Así vale tanto si
    # orig_full lleva la ligadura (præ) como si no (ſaepius: antes se restaba
    # siempre y el corte salía desplazado: ſa / epius).
    _plain, _idx = 0, 0
    while _idx < len(orig_full) and _plain < len(left):
        _plain += 2 if orig_full[_idx] in "æœÆŒ" else 1
        _idx += 1
    orig_left  = orig_full[:_idx]
    orig_right = orig_full[_idx:]
    return orig_left, orig_right


def add_w_lb(parent, left: str, right: str, expansion: str = None, lb_n: int = None,
             no_hyphen: bool = False):
    """
    Añade una palabra partida por salto de línea:
      <w>left<lb break="no"/>right</w>
    no_hyphen=True (marcado ~) → rend="no-hyphen"; False → sin rend (muestra guion)
    """
    # Texto completo reconstruido para classify_tag
    full_text = left + right
    reg_full = ORIG_REG.get(full_text) or ORIG_REG.get(full_text.replace("ſ","s"))

    # LONG_S para palabras partidas
    long_s_left, long_s_right = apply_long_s_to_split(left, right)
    # Palabras partidas con s larga y ae: aplicar también la ligadura
    # (circun¬ſtantiae → circun¬ſtantiæ); antes la rama ae solo actuaba sin ſ.
    if long_s_left:
        long_s_left  = long_s_left.replace("ae", "æ").replace("Ae", "Æ")
        long_s_right = long_s_right.replace("ae", "æ").replace("Ae", "Æ")

    # ae→æ y ę→ae para palabras partidas
    ae_full = None
    ae_ę_reg = None
    if not reg_full and not long_s_left:
        if "ae" in full_text:
            ae_full = full_text.replace("ae", "æ")
            if ae_full == full_text:
                ae_full = None
        elif "oe" in full_text or "Oe" in full_text:
            ae_full = _oe_lig(full_text)
            if ae_full == full_text:
                ae_full = None
        elif "ę" in full_text or "Ę" in full_text:
            ae_reg_text = full_text.replace("ę", "ae").replace("Ę", "Ae")
            if ae_reg_text != full_text:
                ae_full  = full_text
                ae_ę_reg = ae_reg_text

    def _make_w_lb(parent_el, w_left, w_right):
        w = etree.SubElement(parent_el, f"{{{TEI_NS}}}w")
        w.text = _to_display(w_left)
        lb = etree.SubElement(w, f"{{{TEI_NS}}}lb")
        lb.set("break", "no")
        if no_hyphen:
            lb.set("rend", "no-hyphen")
        if lb_n: lb.set("n", str(lb_n))
        lb.tail = _to_display(w_right)
        return w

    if expansion:
        tag_type = classify_tag(full_text, expansion)
        choice = etree.SubElement(parent, f"{{{TEI_NS}}}choice")
        inner  = etree.SubElement(choice,
                     f"{{{TEI_NS}}}abbr" if tag_type == "abbr"
                     else f"{{{TEI_NS}}}orig")
        # s larga también en la forma abreviada partida (o¬puſc.)
        _ls_l, _ls_r = long_s_left, long_s_right
        _make_w_lb(inner, _ls_l if _ls_l is not None else left,
                   _ls_r if _ls_r is not None else right)
        outer_tag = f"{{{TEI_NS}}}expan" if tag_type == "abbr" else f"{{{TEI_NS}}}reg"
        outer  = etree.SubElement(choice, outer_tag)
        w_out  = etree.SubElement(outer, f"{{{TEI_NS}}}w")
        w_out.text = expansion
    elif reg_full:
        # Aplicar LONG_S a left/right si corresponde
        ls_l, ls_r = apply_long_s_to_split(left, right)
        w_left  = ls_l if ls_l is not None else left
        w_right = ls_r if ls_r is not None else right
        choice = etree.SubElement(parent, f"{{{TEI_NS}}}choice")
        orig   = etree.SubElement(choice, f"{{{TEI_NS}}}orig")
        _make_w_lb(orig, w_left, w_right)
        reg_el = etree.SubElement(choice, f"{{{TEI_NS}}}reg")
        w_reg  = etree.SubElement(reg_el, f"{{{TEI_NS}}}w")
        w_reg.text = reg_full
    elif long_s_left:
        ls_full = long_s_left + long_s_right
        macron_exp = _expand_macrons(ls_full) if any(c in ls_full for c in MACRON_MAP) else None
        if macron_exp and macron_exp != ls_full:
            outer  = etree.SubElement(parent, f"{{{TEI_NS}}}choice")
            abbr   = etree.SubElement(outer,  f"{{{TEI_NS}}}abbr")
            inner  = etree.SubElement(abbr,   f"{{{TEI_NS}}}choice")
            orig   = etree.SubElement(inner,  f"{{{TEI_NS}}}orig")
            _make_w_lb(orig, long_s_left, long_s_right)
            reg_el = etree.SubElement(inner,  f"{{{TEI_NS}}}reg")
            w_reg  = etree.SubElement(reg_el, f"{{{TEI_NS}}}w")
            w_reg.text = _reg_e(full_text)
            expan  = etree.SubElement(outer,  f"{{{TEI_NS}}}expan")
            w_exp  = etree.SubElement(expan,  f"{{{TEI_NS}}}w")
            w_exp.text = _norm_expan(macron_exp)
        else:
            choice = etree.SubElement(parent, f"{{{TEI_NS}}}choice")
            orig   = etree.SubElement(choice, f"{{{TEI_NS}}}orig")
            _make_w_lb(orig, long_s_left, long_s_right)
            reg_el = etree.SubElement(choice, f"{{{TEI_NS}}}reg")
            w_reg  = etree.SubElement(reg_el, f"{{{TEI_NS}}}w")
            w_reg.text = _reg_e(full_text)
    elif any(c in full_text for c in MACRON_MAP):
        macron_exp = _expand_macrons(full_text)
        if macron_exp and macron_exp != full_text:
            ls_exp = _apply_long_s_roots(macron_exp) or macron_exp
            macron_reverse = {v: k for k, v in MACRON_MAP.items()}
            orig_ls = ls_exp
            for letters, macron_char in sorted(macron_reverse.items(), key=lambda x: -len(x[0])):
                orig_ls = orig_ls.replace(letters, macron_char, 1)
            w_left  = left
            w_right = right
            choice = etree.SubElement(parent, f"{{{TEI_NS}}}choice")
            abbr   = etree.SubElement(choice, f"{{{TEI_NS}}}abbr")
            _make_w_lb(abbr, w_left, w_right)
            expan  = etree.SubElement(choice, f"{{{TEI_NS}}}expan")
            w_exp  = etree.SubElement(expan,  f"{{{TEI_NS}}}w")
            w_exp.text = _norm_expan(macron_exp)
        else:
            _make_w_lb(parent, left, right)
    elif ae_full:
        _n_lig   = left.lower().count("ae") + left.lower().count("oe")
        _idx     = len(left) - _n_lig
        ae_left  = ae_full[:_idx]
        ae_right = ae_full[_idx:]
        choice = etree.SubElement(parent, f"{{{TEI_NS}}}choice")
        orig   = etree.SubElement(choice, f"{{{TEI_NS}}}orig")
        _make_w_lb(orig, ae_left, ae_right)
        reg_el = etree.SubElement(choice, f"{{{TEI_NS}}}reg")
        w_reg  = etree.SubElement(reg_el, f"{{{TEI_NS}}}w")
        w_reg.text = ae_ę_reg if ae_ę_reg else full_text
    else:
        _make_w_lb(parent, left, right)


def add_pc(parent, text: str):
    pc = etree.SubElement(parent, f"{{{TEI_NS}}}pc")
    pc.set("type", PC_TYPES.get(text, "other"))
    if text in ("[", "("): pc.set("subtype", "open")
    elif text in ("]", ")"): pc.set("subtype", "close")
    pc.text = text


def emit_legal_bibl(parent, legal_tok: dict):
    """Emite <bibl type="legal"> para una cita jurídica."""
    bibl = etree.SubElement(parent, f"{{{TEI_NS}}}bibl")
    bibl.set("type", "legal")
    for tok in legal_tok["toks"]:
        emit_token(bibl, tok)


def emit_hi_bibl(parent, hi_tok: dict):
    """Emite bloques bibliográficos como <bibl> directo al padre.
    La itálica viene exclusivamente de las marcas *…* del staging.
    """
    groups = hi_tok["groups"]
    if not groups:
        return
    for group in groups:
        if group["kind"] == "bibl":
            bibl = etree.SubElement(parent, f"{{{TEI_NS}}}bibl")
            for tok in group["toks"]:
                emit_token(bibl, tok)
        else:
            for tok in group["toks"]:
                emit_token(parent, tok)


def emit_token(parent, tok: dict):
    """Emite un token normalizado como elemento TEI."""
    kind = tok["kind"]
    if kind == "sol":
        lb = etree.SubElement(parent, f"{{{TEI_NS}}}lb")
        lb.set("n", tok["text"])
    elif kind == "word_lb":
        add_w_lb(parent, tok["left"], tok["right"],
                 expansion=tok["expansion"], lb_n=tok.get("lb_n"),
                 no_hyphen=tok.get("no_hyphen", False))
    elif kind == "word":
        exp = tok["expansion"]
        if exp is None:
            exp = ABBREV_NO_DOT.get(tok["text"])   # reip, (abreviatura sin punto)
        add_w(parent, tok["text"], expansion=exp, is_abbrev=(exp is not None))
    elif kind == "abbrev_dot":
        expan_text = (ABBREV_EXPAN.get(tok["text"], ABBREV_EXPAN.get(tok["text"].lower(), ""))
                     or ABBREV_SEMICOLON_EXPAN.get(tok["text"], ABBREV_SEMICOLON_EXPAN.get(tok["text"].lower(), "")))
        add_w(parent, tok["text"], expansion=expan_text or None, is_abbrev=True)
    elif kind == "sic":
        choice  = etree.SubElement(parent, f"{{{TEI_NS}}}choice")
        sic_el  = etree.SubElement(choice, f"{{{TEI_NS}}}sic")
        w_sic   = etree.SubElement(sic_el, f"{{{TEI_NS}}}w")
        w_sic.text = _diplomatic_sic(tok["text"])
        corr_text = tok.get("expansion") or ""
        corr_el = etree.SubElement(choice, f"{{{TEI_NS}}}corr")
        # Corrección que es una abreviatura conocida ({Rginald.|Reginald.}):
        # <corr><choice><abbr>…</abbr><expan>…</expan></choice></corr>
        from onate_tokens import ABBREV_WITH_DOT as _AWD
        if corr_text in _AWD or corr_text.lower() in _AWD:
            if ABBREV_EXPAN.get(corr_text) or ABBREV_EXPAN.get(corr_text.lower()):
                _emit_corr_w(corr_el, corr_text)
                return
        # Si la forma corregida tiene variante diplomatica propia (s larga,
        # ss->ſſ, etc.), anidar choice orig/reg dentro de <corr>, igual que
        # se hace con abreviaturas + s larga.
        _corr_key = corr_text.lower()
        _corr_ls  = LONG_S.get(_corr_key) or _apply_long_s_roots(corr_text)
        if _corr_ls and _corr_ls != corr_text:
            if corr_text and corr_text.isupper():
                _corr_ls = _corr_ls.upper()
            elif corr_text and corr_text[0].isupper():
                _corr_ls = _corr_ls[0].upper() + _corr_ls[1:]
            inner      = etree.SubElement(corr_el, f"{{{TEI_NS}}}choice")
            inner_orig = etree.SubElement(inner, f"{{{TEI_NS}}}orig")
            w_io       = etree.SubElement(inner_orig, f"{{{TEI_NS}}}w")
            w_io.text  = _corr_ls
            inner_reg  = etree.SubElement(inner, f"{{{TEI_NS}}}reg")
            w_ir       = etree.SubElement(inner_reg, f"{{{TEI_NS}}}w")
            w_ir.text  = corr_text
        else:
            w_corr     = etree.SubElement(corr_el, f"{{{TEI_NS}}}w")
            w_corr.text = corr_text
    elif kind == "sic_lb":
        # <choice>
        #   <sic><w>left<lb break="no" n="N"/>right</w></sic>   ← diplomático
        #   <corr><w>palabra corregida</w></corr>               ← NLP
        # </choice>
        # corr_full: errata en la 2.ª mitad; el <corr> trae la palabra entera.
        choice  = etree.SubElement(parent, f"{{{TEI_NS}}}choice")
        no_hyph = tok.get("no_hyphen", False)
        sic_l, sic_r = _diplomatic_split(tok["left"], tok["right"])
        sic_el      = etree.SubElement(choice, f"{{{TEI_NS}}}sic")
        w_sic       = etree.SubElement(sic_el, f"{{{TEI_NS}}}w")
        w_sic.text  = sic_l
        lb_sic      = etree.SubElement(w_sic, f"{{{TEI_NS}}}lb")
        lb_sic.set("break", "no")
        if no_hyph:
            lb_sic.set("rend", "no-hyphen")
        if tok.get("lb_n"):
            lb_sic.set("n", str(tok["lb_n"]))
        lb_sic.tail = sic_r
        corr_text = tok.get("corr_full") or ((tok.get("expansion") or tok["left"]) + tok["right"])
        corr_el   = etree.SubElement(choice, f"{{{TEI_NS}}}corr")
        _emit_corr_w(corr_el, corr_text)
    elif kind == "amp":
        choice = etree.SubElement(parent, f"{{{TEI_NS}}}choice")
        abbr   = etree.SubElement(choice, f"{{{TEI_NS}}}abbr")
        w      = etree.SubElement(abbr,   f"{{{TEI_NS}}}w")
        w.text = "&"
        expan  = etree.SubElement(choice, f"{{{TEI_NS}}}expan")
        w_exp  = etree.SubElement(expan,  f"{{{TEI_NS}}}w")
        w_exp.text = "et"
    elif kind in ("pc", "dot"):
        add_pc(parent, tok["text"])
    if tok.get("eol"):
        lb = etree.SubElement(parent, f"{{{TEI_NS}}}lb")
        lb.set("n", str(tok["eol"]))


def _flatten_lines_to_raw_tokens(lines: list, first_lb_ref: list) -> list:
    """
    Aplana una lista de líneas en raw_tokens (5-tuplas).
    first_lb_ref es una lista de un elemento usada como referencia mutable
    para saber si ya se emitió el primer 'sol'.
    """
    raw_tokens = []
    for li, line in enumerate(lines):
        is_last = (li == len(lines) - 1)
        next_n  = lines[li + 1]["line_n"] if not is_last else None
        segments = apply_abbrev_tags(line["text"], line["abbrevs"], line.get("sic_spans", []))
        line_toks = []
        if not first_lb_ref[0]:
            line_toks.append(("sol", str(line["line_n"]), None, False, False))
            first_lb_ref[0] = True
        for seg in segments:
            exp = seg["expansion"] if seg["is_abbrev"] else None
            is_sic = seg.get("is_sic", False)
            sic_corr = seg.get("corr", None)
            for ttype, ttext in tokenize(seg["text"]):
                if is_sic and ttype == "word":
                    line_toks.append(("sic", ttext, sic_corr, False, False))
                else:
                    tok_exp = exp if (ttype == "word" and seg["is_abbrev"]) else None
                    line_toks.append((ttype, ttext, tok_exp, False, False))
        if line.get("printed_hyphen") and line_toks:
            line_toks.append(("pc", "-", None, False, False))
        if line_toks and not is_last:
            last = line_toks[-1]
            if line["soft_hyphen"]:
                line_toks[-1] = (last[0], last[1], last[2], False, next_n)
            elif line.get("no_hyphen_break"):
                line_toks[-1] = (last[0], last[1], last[2], False, -next_n)
            else:
                line_toks[-1] = (last[0], last[1], last[2], next_n, False)
        raw_tokens.extend(line_toks)
    return raw_tokens


def _offset_is_italic(offset: int, italic_spans: list) -> bool:
    """True si offset cae dentro de algún italic_span con italic:True."""
    return any(s.get("italic", True) and
               s["offset"] <= offset < s["offset"] + s["length"]
               for s in italic_spans)


def _get_bibl_id(offset: int, bibl_spans: list, line_len: int = 99999) -> int:
    """Devuelve el global_id del bibl_span al que pertenece offset, o 0."""
    for s in bibl_spans:
        length = s["length"] if s["length"] != float("inf") else line_len
        if s["offset"] <= offset < s["offset"] + length:
            return s.get("global_id", 1)
    return 0


def _tokenize_with_italic(span_text: str, span_offset: int,
                           span_abbrevs: list, italic_spans: list,
                           sic_spans: list = None,
                           bibl_spans: list = None,
                           line_len: int = 99999) -> list:
    """
    Tokeniza span_text y asigna italic y is_bibl por token según su posición real
    en la línea original (span_offset + posición dentro del span).
    Busca cada token en el texto para obtener su posición exacta,
    evitando desfases causados por espacios que tokenize() descarta.
    """
    toks = []
    segs = apply_abbrev_tags(span_text, span_abbrevs, sic_spans or [])
    search_from = 0  # posición de búsqueda dentro de span_text
    for seg in segs:
        exp = seg["expansion"] if seg["is_abbrev"] else None
        is_sic = seg.get("is_sic", False)
        sic_corr = seg.get("corr", None)
        for ttype, ttext in tokenize(seg["text"]):
            idx = span_text.find(ttext, search_from)
            if idx == -1:
                idx = search_from
            char_pos_in_line = span_offset + idx
            italic   = _offset_is_italic(char_pos_in_line, italic_spans)
            bibl_id  = _get_bibl_id(char_pos_in_line, bibl_spans or [], line_len)
            if is_sic and ttype == "word":
                toks.append(("sic", ttext, sic_corr, False, False, italic, bibl_id))
            else:
                tok_exp = exp if (ttype == "word" and seg["is_abbrev"]) else None
                toks.append((ttype, ttext, tok_exp, False, False, italic, bibl_id))
            search_from = idx + len(ttext)
    return toks


def _assign_global_bibl_ids(lines: list) -> None:
    """
    Asigna global_id a cada bibl_span para que bibls que cruzan líneas
    compartan el mismo ID. Modifica los dicts in-place.
    Un bibl con length=inf continúa en el primer span (offset=0) de la línea siguiente.
    """
    global_id  = 0
    open_bibl  = False  # True si el último span de la línea anterior era inf

    for line in lines:
        bibl_spans = line.get("bibl_spans", [])
        if not bibl_spans:
            open_bibl = False
            continue

        for i, span in enumerate(bibl_spans):
            is_continuation = open_bibl and i == 0 and span["offset"] == 0
            if not is_continuation:
                global_id += 1
            span["global_id"] = global_id
            open_bibl = (span["length"] == float("inf"))


def _flatten_spans(lines: list) -> list:
    """
    Devuelve lista de (raw_7tuples, is_sent_end) por SPAN.
    7-tupla: (ttype, ttext, tok_exp, eol, split, is_italic, bibl_id)
    El italic y bibl_id se determinan por la posición exacta de cada token.
    """
    _assign_global_bibl_ids(lines)
    result   = []
    first_lb = [False]

    for li, line in enumerate(lines):
        if not line["text"].strip():
            continue
        is_last_line = (li == len(lines) - 1)
        next_n       = lines[li + 1]["line_n"] if not is_last_line else None
        text         = line["text"]
        abbrevs      = line["abbrevs"]
        sent_spans   = line.get("sentence_spans", [])
        italic_spans = line.get("italic_spans", [])
        bibl_spans   = line.get("bibl_spans", [])

        lb_tok = None
        if not first_lb[0]:
            lb_tok = ("sol", str(line["line_n"]), None, False, False, False, 0)
            first_lb[0] = True

        if not sent_spans:
            # Sin sentence_spans: toda la línea como un span continuo
            span_abbrevs = abbrevs
            toks = []
            if lb_tok:
                toks.append(lb_tok)
            toks.extend(_tokenize_with_italic(text, 0, span_abbrevs, italic_spans,
                                              line.get("sic_spans", []), bibl_spans,
                                              line_len=len(text)))
            if line.get("printed_hyphen") and toks:
                toks.append(("pc", "-", None, False, False, toks[-1][5], toks[-1][6]))
            if toks and not is_last_line:
                last = toks[-1]
                if line["soft_hyphen"]:
                    toks[-1] = (last[0], last[1], last[2], False, next_n, last[5], last[6])
                elif line.get("no_hyphen_break"):
                    toks[-1] = (last[0], last[1], last[2], False, -next_n, last[5], last[6])
                else:
                    toks[-1] = (last[0], last[1], last[2], next_n, False, last[5], last[6])
            result.append((toks, False))
        else:
            for si, span in enumerate(sent_spans):
                is_last_span = (si == len(sent_spans) - 1)
                span_offset  = span["offset"]
                span_text    = text[span_offset: span_offset + span["length"]]

                span_abbrevs = [
                    {**a, "offset": a["offset"] - span_offset}
                    for a in abbrevs
                    if span_offset <= a["offset"] < span_offset + span["length"]
                ]

                toks = []
                if lb_tok and si == 0:
                    toks.append(lb_tok)
                span_sic = [
                    {**s, "offset": s["offset"] - span_offset}
                    for s in line.get("sic_spans", [])
                    if span_offset <= s["offset"] < span_offset + span["length"]
                ]
                toks.extend(_tokenize_with_italic(
                    span_text, span_offset, span_abbrevs, italic_spans, span_sic, bibl_spans,
                    line_len=len(text)))

                if is_last_span and line.get("printed_hyphen") and toks:
                    toks.append(("pc", "-", None, False, False, toks[-1][5], toks[-1][6]))

                if is_last_span and toks and not is_last_line:
                    last = toks[-1]
                    if line["soft_hyphen"]:
                        toks[-1] = (last[0], last[1], last[2], False, next_n, last[5], last[6])
                    elif line.get("no_hyphen_break"):
                        toks[-1] = (last[0], last[1], last[2], False, -next_n, last[5], last[6])
                    else:
                        toks[-1] = (last[0], last[1], last[2], next_n, False, last[5], last[6])

                if not is_last_span:
                    is_sent_end = True
                elif not is_last_line:
                    next_line  = lines[li + 1]
                    next_spans = next_line.get("sentence_spans", [])
                    next_continued = bool(next_spans and next_spans[0].get("continued"))
                    is_sent_end = not next_continued
                else:
                    is_sent_end = True
                result.append((toks, is_sent_end))

    return result


def _group_spans_into_sentences(spans: list) -> list:
    """
    Agrupa spans en oraciones según is_sent_end.
    Devuelve lista de listas de raw_6tuples (una lista de spans por oración).
    """
    sentences, current = [], []
    for raw, is_sent_end in spans:
        current.append(raw)
        if is_sent_end:
            sentences.append(current)
            current = []
    if current:
        sentences.append(current)
    return sentences



def _emit_bibl_content(container, tokens: list, staging: bool = False):
    """Emite tokens con detección bibl/legal SIN añadir <hi> envolvente."""
    grouped = tokens if staging else group_legal_tokens(group_bibl_tokens(tokens))
    for tok in grouped:
        if tok["kind"] == "hi_bibl":
            for group in tok["groups"]:
                if group["kind"] == "bibl":
                    bibl = etree.SubElement(container, f"{{{TEI_NS}}}bibl")
                    for t in group["toks"]:
                        emit_token(bibl, t)
                else:
                    for t in group["toks"]:
                        emit_token(container, t)
        elif tok["kind"] == "legal_bibl":
            bibl = etree.SubElement(container, f"{{{TEI_NS}}}bibl")
            bibl.set("type", "legal")
            for t in tok["toks"]:
                emit_token(bibl, t)
        else:
            emit_token(container, tok)


def _join_split_words_6(raw6: list) -> list:
    """
    Llama a join_split_words con 5-tuplas y asigna italic e is_bibl a cada token
    resultante consumiendo una cola ordenada de (text, italic, is_bibl) extraída
    de raw6/raw7. Esto es más robusto que el mapeo por índice cuando
    join_split_words fusiona tokens (soft-hyphen) o los reordena.
    """
    from collections import deque

    # Cola de (text, italic, is_bibl) en el orden en que aparecen en raw6/7
    # (excluyendo sol que no produce tokens en el output)
    queue = deque()
    for tok in raw6:
        ttype = tok[0]
        if ttype == "sol":
            continue
        ttext   = tok[1]
        italic  = tok[5] if len(tok) > 5 else False
        bibl_id = tok[6] if len(tok) > 6 else 0
        queue.append((ttext, italic, bibl_id))

    def _pop_attrs(text: str):
        """Consume la cola hasta encontrar `text` y devuelve (italic, bibl_id)."""
        for _ in range(len(queue)):
            t, i, b = queue.popleft()
            if t == text:
                return i, b
            queue.append((t, i, b))
        return False, 0           # fallback

    raw5   = [t[:5] for t in raw6]

    # Detectar tokens con quiebre sin guion (~): next_n negativo en posición 4
    no_hyphen_texts = set()
    for tok in raw6:
        if len(tok) > 4 and isinstance(tok[4], int) and tok[4] < 0:
            no_hyphen_texts.add(tok[1])

    # Normalizar next_n negativo a positivo para join_split_words
    raw5 = [(t[0], t[1], t[2], t[3], abs(t[4]) if isinstance(t[4], int) else t[4])
            for t in raw5]

    # {sic|corr} en la 2.ª mitad de una palabra partida (cir¬ / {cumstantij|cumstantijs}):
    # join_split_words no une word+sic, así que el par se sustituye por un
    # marcador y luego por un token sic_lb.
    _sic_right = {}
    _tmp, _k = [], 0
    while _k < len(raw5):
        _t = raw5[_k]
        if (_t[0] == "word" and _t[4] and _k + 1 < len(raw5)
                and raw5[_k + 1][0] == "sic"):
            _s = raw5[_k + 1]
            _key = f"\ue000{len(_sic_right)}"
            _sic_right[_key] = {"left": _t[1], "right": _s[1],
                                "corr": _t[1] + (_s[2] or ""), "lb_n": _t[4]}
            _tmp.append(("word", _key, None, _s[3], _s[4]))
            _k += 2
            continue
        _tmp.append(_t); _k += 1
    raw5 = _tmp

    tokens = join_split_words(raw5)

    for _i, _tok in enumerate(tokens):
        if _tok.get("text") in _sic_right:
            _d = _sic_right[_tok["text"]]
            tokens[_i] = {"kind": "sic_lb", "left": _d["left"], "right": _d["right"],
                          "expansion": None, "corr_full": _d["corr"],
                          "lb_n": _d["lb_n"], "eol": _tok.get("eol", False)}

    # Abreviatura partida entre líneas (Na¬ / uarr.): las mitades se unen aquí,
    # después de tokenizar, así que el punto ha quedado suelto. Si la palabra
    # completa con punto es una abreviatura conocida, se convierte en word_lb
    # con expansión (el bucle de atributos ya maneja right que acaba en ".").
    _merged = []
    for _tok in tokens:
        if (_merged and _tok.get("kind") in ("dot", "pc") and _tok.get("text") == "."
                and _merged[-1].get("kind") == "word_lb"
                and not _merged[-1].get("expansion")):
            _prev = _merged[-1]
            _full = _prev["left"] + _prev["right"] + "."
            _exp = ABBREV_EXPAN.get(_full) or ABBREV_EXPAN.get(_full.lower())
            if _exp:
                _prev["right"] += "."
                _prev["expansion"] = _exp
                if _tok.get("eol"):
                    _prev["eol"] = _tok["eol"]
                continue
        _merged.append(_tok)
    tokens = _merged

    for tok in tokens:
        kind = tok["kind"]
        if kind == "sol":
            tok["italic"]   = False
            tok["bibl_id"]  = 0
        elif kind == "sic_lb":
            italic, bibl_id = _pop_attrs(tok.get("left", ""))
            tok["italic"]    = italic
            tok["bibl_id"]   = bibl_id
            tok["no_hyphen"] = tok.get("left", "") in no_hyphen_texts
            _pop_attrs(tok.get("right", ""))
        elif kind == "word_lb":
            italic, bibl_id = _pop_attrs(tok.get("left", ""))
            tok["italic"]    = italic
            tok["bibl_id"]   = bibl_id
            tok["no_hyphen"] = tok.get("left", "") in no_hyphen_texts
            right = tok.get("right", "")
            # Abreviatura partida: la segunda mitad llega como dos piezas
            # ("pusc" + ".") salvo que sea por sí sola una abreviatura conocida
            # ("tract."), que el tokenizador entrega como una sola pieza.
            from onate_tokens import ABBREV_WITH_DOT as _AWD
            if (right.endswith(".") and len(right) > 1
                    and right not in _AWD and right.lower() not in _AWD):
                _pop_attrs(right[:-1]); _pop_attrs(".")
            else:
                _pop_attrs(right)
        else:
            italic, bibl_id = _pop_attrs(tok.get("text", ""))
            tok["italic"]  = italic
            tok["bibl_id"] = bibl_id

    return tokens


def _emit_sentence_spans(s_el, all_raw6: list, staging: bool = False):
    """
    Emite una oración abriendo/cerrando <hi rend="italic"> cuando cambia
    el italic entre tokens consecutivos. Acepta lista plana de 6/7-tuplas.
    En modo staging, además agrupa tokens con is_bibl=True en <bibl>.
    """
    from itertools import groupby
    tokens = _join_split_words_6(all_raw6)
    if not any(t["kind"] in ("word","word_lb","amp","pc","dot","abbrev_dot","sic","sic_lb")
               for t in tokens):
        return

    if staging:
        for is_italic, outer_grp in groupby(tokens, key=lambda t: t.get("italic", False)):
            outer_grp = list(outer_grp)
            if not any(t["kind"] in ("word","word_lb","amp","pc","dot","abbrev_dot","sic","sic_lb")
                       for t in outer_grp):
                for tok in outer_grp:
                    emit_token(s_el, tok)
                continue
            container = s_el
            if is_italic:
                container = etree.SubElement(s_el, f"{{{TEI_NS}}}hi")
                container.set("rend", "italic")
            for bibl_id, inner_grp in groupby(outer_grp, key=lambda t: t.get("bibl_id", 0)):
                inner_grp = list(inner_grp)
                if bibl_id:
                    bibl_el = etree.SubElement(container, f"{{{TEI_NS}}}bibl")
                    for tok in inner_grp:
                        emit_token(bibl_el, tok)
                else:
                    for tok in inner_grp:
                        emit_token(container, tok)
    else:
        for is_italic, grp in groupby(tokens, key=lambda t: t.get("italic", False)):
            grp = list(grp)
            if not any(t["kind"] in ("word","word_lb","amp","pc","dot","abbrev_dot","sic","sic_lb")
                       for t in grp):
                for tok in grp:
                    emit_token(s_el, tok)
                continue
            container = s_el
            if is_italic:
                container = etree.SubElement(s_el, f"{{{TEI_NS}}}hi")
                container.set("rend", "italic")
            _emit_bibl_content(container, grp, staging=staging)


def _emit_sentences(parent, sentence_list: list, staging: bool = False):
    """Emite oraciones como <s>, respetando italic por token."""
    for span_raws in sentence_list:
        all_raw6 = []
        for raw in span_raws:
            all_raw6.extend(raw)
        if not any(t[0] in ("word","abbrev_dot","amp","pc","dot")
                   for t in all_raw6):
            continue
        s_el = etree.SubElement(parent, f"{{{TEI_NS}}}s")
        _emit_sentence_spans(s_el, all_raw6, staging=staging)


def _last_diplomatic_w(s_el):
    """Último <w> diplomático del <s>: ignora los de <expan>, <reg> y <corr>,
    para que el <lb break="no"/> de fin de columna caiga en la forma impresa."""
    skip = {f"{{{TEI_NS}}}expan", f"{{{TEI_NS}}}reg", f"{{{TEI_NS}}}corr"}
    ws = [w for w in s_el.iter(f"{{{TEI_NS}}}w")
          if not any(a.tag in skip for a in w.iterancestors())]
    return ws[-1] if ws else None


def _emit_para_block(parent, para_lines: list, join_left: str = None,
                     is_first_block: bool = False, staging: bool = False):
    """
    Agrupa líneas en párrafos por sangría y emite <p><s>...</s></p>.
    El italic se rastrea por posición exacta de carácter en la línea,
    resolviendo correctamente soft hyphens que cruzan fronteras italic.
    """
    INDENT_THRESHOLD = 60
    paragraphs, current = [], []
    for i, line in enumerate(para_lines):
        if not line["text"].strip():
            continue
        last_has_hyphen = bool(current and current[-1]["soft_hyphen"])
        # Nueva <p> por sangría (Transkribus) o por marca ¶ (staging)
        indent_break    = i > 0 and line["first_x"] > INDENT_THRESHOLD and not last_has_hyphen
        editorial_break = line.get("paragraph_break", False) and current
        if (indent_break or editorial_break) and current:
            paragraphs.append(current)
            current = []
        current.append(line)
    if current:
        paragraphs.append(current)

    for pi, para in enumerate(paragraphs):
        p_el      = etree.SubElement(parent, f"{{{TEI_NS}}}p")
        # Activar overrides de s larga para este párrafo
        set_long_s_overrides(_collect_ls_overrides(para))
        spans     = _flatten_spans(para)
        sentences = _group_spans_into_sentences(spans)

        # join_left: fusionar fragmento de columna anterior con primer token
        if join_left and is_first_block and pi == 0 and sentences:
            first_raws = sentences[0]
            all6 = [t for raw in first_raws for t in raw]
            toks = _join_split_words_6(all6)
            for idx, tok in enumerate(toks):
                if tok["kind"] == "word":
                    toks[idx] = {
                        "kind":      "word_lb",
                        "left":      join_left,
                        "right":     tok["text"],
                        "expansion": tok.get("expansion"),
                        "eol":       tok.get("eol", False),
                        "lb_n":      None,
                        "italic":    tok.get("italic", False),
                    }
                    break
            if any(t["kind"] in ("word","word_lb","amp","pc","dot","abbrev_dot","sic","sic_lb")
                   for t in toks):
                from itertools import groupby
                s_el = etree.SubElement(p_el, f"{{{TEI_NS}}}s")
                for is_ital, grp in groupby(toks, key=lambda t: t.get("italic", False)):
                    grp = list(grp)
                    cont = s_el
                    if is_ital:
                        cont = etree.SubElement(s_el, f"{{{TEI_NS}}}hi")
                        cont.set("rend", "italic")
                    _emit_bibl_content(cont, grp, staging=staging)
            _emit_sentences(p_el, sentences[1:], staging=staging)
        else:
            _emit_sentences(p_el, sentences, staging=staging)

        # Si es el último párrafo y su última línea termina en ¬ (palabra
        # cortada que continúa en la columna siguiente), añadir
        # <lb break="no"/> dentro del último <w> del último <s>.
        # Esto se hace directamente sobre el árbol para evitar que el token
        # pase por join_split_words / group_bibl_tokens (que no lo conocen).
        if (pi == len(paragraphs) - 1 and para
                and (para[-1]["soft_hyphen"] or para[-1].get("no_hyphen_break"))):
            all_s = p_el.findall(f"{{{TEI_NS}}}s")
            if all_s:
                _lw = _last_diplomatic_w(all_s[-1])
                if _lw is not None:
                    lb = etree.SubElement(_lw, f"{{{TEI_NS}}}lb")
                    lb.set("break", "no")
                    if not para[-1]["soft_hyphen"]:      # corte sin guion (~)
                        lb.set("rend", "no-hyphen")
    set_long_s_overrides({})  # limpiar overrides al salir del bloque







def _emit_head(parent, lines: list, head_type: str = None):
    """
    Emite líneas de heading como <head> o <head type="sub">.
    Procesa línea a línea pero fusiona palabras partidas con soft hyphen
    pasando el primer token de la línea siguiente cuando hay ¬.
    """
    attrib = {"type": head_type} if head_type else {}
    head_el = etree.SubElement(parent, f"{{{TEI_NS}}}head", attrib)

    # Pre-tokenizar todas las líneas
    line_raws = []
    for line in lines:
        if not line["text"].strip():
            line_raws.append([])
            continue
        segments = apply_abbrev_tags(line["text"], line["abbrevs"], line.get("sic_spans", []))
        raw = []
        for seg in segments:
            exp = seg["expansion"] if seg["is_abbrev"] else None
            for ttype, ttext in tokenize(seg["text"]):
                tok_exp = exp if (ttype == "word" and seg["is_abbrev"]) else None
                raw.append((ttype, ttext, tok_exp, False, False))
        line_raws.append(raw)

    skip_lb = set()  # line indices whose lb was already emitted via soft-hyphen
    for li, line in enumerate(lines):
        if not line["text"].strip():
            continue
        is_last = (li == len(lines) - 1)

        # <lb n="X"> — omitir si esta línea fue consumida por soft-hyphen anterior
        if li not in skip_lb:
            lb = etree.SubElement(head_el, f"{{{TEI_NS}}}lb")
            lb.set("n", str(line["line_n"]))

        # ¿Toda la línea es itálica?
        italic_spans = line.get("italic_spans", [])
        line_len     = len(line["text"].rstrip())
        full_italic  = any(
            s["offset"] == 0 and s["length"] >= line_len * 0.8
            for s in italic_spans
        )
        container = etree.SubElement(head_el, f"{{{TEI_NS}}}hi") if full_italic else head_el
        if full_italic:
            container.set("rend", "italic")

        raw = list(line_raws[li])
        if not raw:
            continue  # línea consumida por soft hyphen anterior

        if line["soft_hyphen"] and not is_last:
            # Añadir primer token de la línea siguiente para fusión
            next_raw = line_raws[li + 1]
            next_n   = lines[li + 1]["line_n"]
            if raw and next_raw:
                last = raw[-1]
                raw[-1] = (last[0], last[1], last[2], False, next_n)
                raw.append(next_raw[0])  # primer token de la siguiente línea
        
        for tok in join_split_words(raw):
            emit_token(container, tok)
        
        # Si hubo soft hyphen, la siguiente línea empieza desde el token 1
        if line["soft_hyphen"] and not is_last:
            line_raws[li + 1] = line_raws[li + 1][1:]
            skip_lb.add(li + 1)


def _trim_line_by_offset(line: dict, start_offset: int) -> dict:
    """
    Devuelve una copia del line con text e abbrevs recortados desde start_offset.
    Ajusta los offsets de abbrevs al nuevo origen.
    """
    raw      = line["text"][start_offset:]
    stripped = raw.lstrip()
    actual   = start_offset + (len(raw) - len(stripped))
    new_abbrevs = [
        {**a, "offset": a["offset"] - actual}
        for a in line.get("abbrevs", [])
        if a["offset"] >= actual
    ]
    new_italic = [
        {**s, "offset": max(0, s["offset"] - actual),
         "length": s["length"] - max(0, actual - s["offset"])}
        for s in line.get("italic_spans", [])
        if s["offset"] + s["length"] > actual
    ]
    return {**line, "text": stripped, "abbrevs": new_abbrevs,
            "italic_spans": new_italic}


def _apply_italic_after(container, lines: list):
    """
    Envuelve en <hi rend="italic"> las palabras ya emitidas en `container` que
    caen dentro de los italic_spans de `lines` (marcas *…* del staging), en orden.
    Se usa en el summarium, que emite las palabras sin agruparlas por cursiva.
    """
    ital = []
    for ln in lines:
        t = ln.get("text", "")
        for sp in ln.get("italic_spans", []):
            if not sp.get("italic", True):
                continue
            o = int(sp["offset"]); L = sp["length"]
            e = len(t) if L == float("inf") else o + int(L)
            for ttype, ttext in tokenize(t[o:e]):
                if ttype in ("word", "abbrev_dot", "amp"):
                    ital.append(ttext)
    if not ital:
        return
    norm = lambda x: x.replace("ſ", "s").replace("¬", "").strip().lower()
    kids = list(container)
    marks = [False] * len(kids)
    j = 0
    for k, el in enumerate(kids):
        if j >= len(ital):
            break
        tag = etree.QName(el).localname
        if tag not in ("w", "choice"):
            continue
        w = el if tag == "w" else el.find(f".//{{{TEI_NS}}}w")
        if w is not None and norm("".join(w.itertext())) == norm(ital[j]):
            marks[k] = True; j += 1
    for k in range(1, len(kids) - 1):
        if not marks[k] and etree.QName(kids[k]).localname == "pc" and marks[k - 1] and marks[k + 1]:
            marks[k] = True
    k = 0
    while k < len(kids):
        if marks[k]:
            m = k
            while m < len(kids) and marks[m]:
                m += 1
            hi = etree.Element(f"{{{TEI_NS}}}hi"); hi.set("rend", "italic")
            kids[k].addprevious(hi)
            for el in kids[k:m]:
                hi.append(el)
            k = m
        else:
            k += 1


def _wrap_italic_spans(parent, lines: list, emit_fn):
    """
    Emite tokens sin envolver en <hi> automáticamente.
    La itálica viene exclusivamente de las marcas *…* del staging.
    """
    container = parent

    raw    = _flatten_lines_to_raw_tokens(lines, [False])
    # Corte sin guion (~): next_n negativo → normalizar y marcar no_hyphen,
    # igual que _join_split_words_6 en el texto corrido.
    _no_hyph_sum = {t[1] for t in raw
                    if isinstance(t[4], int) and not isinstance(t[4], bool) and t[4] < 0}
    raw = [(t[0], t[1], t[2], t[3],
            abs(t[4]) if isinstance(t[4], int) and not isinstance(t[4], bool) else t[4])
           for t in raw]
    tokens = join_split_words(raw)
    for _tok in tokens:
        if _tok.get("kind") in ("word_lb", "sic_lb") and _tok.get("left") in _no_hyph_sum:
            _tok["no_hyphen"] = True
    for tok in tokens:
        emit_fn(container, tok)
    _apply_italic_after(container, lines)


def _emit_summarium(parent, lines: list):
    """
    Emite el bloque summarium como:
      <div type="summarium"><list>
        <item n="21"><label>21</label><s>...</s></item>
        <item><s>...</s></item>
        ...
      </list></div>

    Agrupa líneas en items usando:
      - index_entry_spans → inicio de item numerado
      - sentence_spans sin continued → fin de item
    """
    div_sum = etree.SubElement(parent, f"{{{TEI_NS}}}div", {"type": "summarium"})
    lst     = etree.SubElement(div_sum, f"{{{TEI_NS}}}list")

    # ── Agrupar líneas en items ───────────────────────────────────────────────
    # Nuevo item cuando:
    #   - la línea tiene index_entry_spans (entrada numerada), o
    #   - el primer sentence_span de la línea NO tiene continued:true
    #     (lo que indica que esta línea inicia una nueva oración, no continúa la anterior)
    item_groups: list = []
    current:     list = []

    for line in lines:
        if not line["text"].strip():
            continue
        has_label = bool(line.get("index_entry_spans"))
        sents     = line.get("sentence_spans", [])
        # Si el primer span no tiene continued → esta línea inicia oración nueva
        first_sent_is_new = sents and not sents[0]["continued"]
        is_item_start = line.get("item_start", False)
        starts_new = is_item_start or has_label or (bool(current) and first_sent_is_new)

        if starts_new and current:
            item_groups.append(current)
            current = []

        current.append(line)

    if current:
        item_groups.append(current)

    # ── Emitir cada item ──────────────────────────────────────────────────────
    for item_lines in item_groups:
        item_el = etree.SubElement(lst, f"{{{TEI_NS}}}item")

        first_line = item_lines[0]
        idx_spans  = first_line.get("index_entry_spans", [])
        content_lines = list(item_lines)

        import re as _re
        m = _re.match(r"^(\d+)\s", first_line["text"].strip())
        if m:
            label_text = m.group(1)
            item_el.set("n", label_text)
            lbl = etree.SubElement(item_el, f"{{{TEI_NS}}}label")
            lbl.text = label_text
            content_lines[0] = _trim_line_by_offset(first_line, len(label_text))

        # Activar overrides de s larga para este item
        set_long_s_overrides(_collect_ls_overrides(item_lines))
        # Emitir contenido del item respetando italic_spans
        s_el = etree.SubElement(item_el, f"{{{TEI_NS}}}s")
        _wrap_italic_spans(s_el, content_lines, emit_token)
    set_long_s_overrides({})

    # Si la ÚLTIMA línea del summarium completo termina en ¬, la palabra
    # continúa fuera de este bloque (párrafo siguiente, o incluso columna
    # siguiente) — join_split_words() no puede detectarlo, porque solo ve
    # las líneas del summarium, nunca lo que viene después. Se marca aquí
    # a mano el <lb break="no"/> en el último <w> emitido, igual que hace
    # _emit_para_block() para el mismo caso dentro del cuerpo del texto,
    # así onate_sentences.py puede reconstruir la palabra si el corte cae
    # justo en el límite de columna/página.
    if (item_groups and item_groups[-1]
            and (item_groups[-1][-1].get("soft_hyphen") or item_groups[-1][-1].get("no_hyphen_break"))):
        all_s = lst.findall(f".//{{{TEI_NS}}}s")
        if all_s:
            last_w = _last_diplomatic_w(all_s[-1])
            if last_w is not None:
                if not last_w.findall(f"{{{TEI_NS}}}lb"):
                    lb = etree.SubElement(last_w, f"{{{TEI_NS}}}lb")
                    lb.set("break", "no")
                    if not item_groups[-1][-1].get("soft_hyphen"):   # corte sin guion (~)
                        lb.set("rend", "no-hyphen")


_CHOICE_PARTS = None

def _wrap_foreign(div, lang: str = "es") -> int:
    """
    Envuelve en <foreign xml:lang="es"> las palabras marcadas en el staging con
    %…% (castellano dentro del texto latino) y quita las marcas. Si la frase no
    comparte contenedor (cruza una cita o una cursiva), envuelve cada palabra.
    """
    T = lambda n: f"{{{TEI_NS}}}{n}"
    wrap_tags = {T(n) for n in ("choice", "orig", "reg", "abbr", "expan", "sic", "corr")}
    def top(w):
        el = w
        while el.getparent() is not None and el.getparent().tag in wrap_tags:
            el = el.getparent()
        return el
    def strip_marks(el):
        for w in el.iter(T("w")):
            if w.text:
                w.text = w.text.replace("%", "")
            for ch in w:
                if ch.tail:
                    ch.tail = ch.tail.replace("%", "")
    import re as _re, sys as _sys
    _LANG_PREFIX = _re.compile(r"^%([a-z]{2,3})\|")
    def wrap(elems):
        par = elems[0].getparent()
        f = etree.Element(T("foreign"))
        _lg = None
        for _w in elems[0].iter(T("w")):        # %it|palabra → xml:lang="it"
            _m = _LANG_PREFIX.match(_w.text or "")
            if _m:
                _lg = _m.group(1); _w.text = "%" + _w.text[_m.end():]
        if _lg is None:
            _lg = lang
            _first = "".join(elems[0].itertext()).strip()
            print(f"  ⚠ marca %…% sin prefijo de lengua («{_first}»): se usa "
                  f"xml:lang=\"{lang}\"; escribe %{lang}|…% en el staging",
                  file=_sys.stderr)
        f.set("{http://www.w3.org/XML/1998/namespace}lang", _lg)
        par.insert(par.index(elems[0]), f)
        f.tail = elems[-1].tail
        for e in elems:
            e.tail = e.tail if e is not elems[-1] else None
            f.append(e)
        strip_marks(f)

    tops, seen = [], set()
    for w in div.iter(T("w")):
        t = top(w)
        if id(t) not in seen:
            seen.add(id(t)); tops.append(t)
    def txt(el):
        return "".join(el.itertext())
    n, i = 0, 0
    while i < len(tops):
        if not txt(tops[i]).lstrip().startswith("%"):
            i += 1; continue
        j = i
        while j < len(tops) and not txt(tops[j]).rstrip().endswith("%"):
            j += 1
        if j == len(tops):
            j = i                                    # sin cierre: solo esta palabra
        run = tops[i:j + 1]
        par = run[0].getparent()
        if all(e.getparent() is par for e in run):
            sibs = list(par)
            a, b = sibs.index(run[0]), sibs.index(run[-1])
            wrap(sibs[a:b + 1]); n += 1
        else:
            for e in run:
                wrap([e]); n += 1
        i = j + 1
    return n


def _emit_spaces(div) -> int:
    """Sustituye el marcador de hueco ({_} / {_N} en el staging) por <space/>:
    espacio en blanco significativo del impreso (p. ej. un número que el
    cajista no llegó a componer). Con N: unit="chars" quantity="N"."""
    T = lambda n: f"{{{TEI_NS}}}{n}"
    wrap = {T(n) for n in ("choice", "orig", "reg", "abbr", "expan", "sic", "corr")}
    n = 0
    for w in list(div.iter(T("w"))):
        t = w.text or ""
        if not t.startswith("\ue010"):
            continue
        top = w
        while top.getparent() is not None and top.getparent().tag in wrap:
            top = top.getparent()
        sp = etree.Element(T("space"))
        q = t[1:]
        if q.isdigit():
            sp.set("unit", "chars"); sp.set("quantity", q)
        sp.tail = top.tail
        top.getparent().replace(top, sp)
        n += 1
    return n


def _mark_bibl_parts(div) -> int:
    """
    «^» en el staging entre dos citas (@Aug.@ ^ retulimus @lib. 8…@) indica que
    son partes de una misma referencia discontinua. Se marcan con un atributo
    provisional (_part="k:I" / "k:F") que bibl_enricher.py convierte en
    xml:id + next/prev tras la identificación, y se elimina el «^».
    """
    T = lambda n: f"{{{TEI_NS}}}{n}"
    order = {el: i for i, el in enumerate(div.iter())}
    bibls = list(div.iter(T("bibl")))
    n = 0
    for w in [w for w in div.iter(T("w")) if (w.text or "").strip() == "^"]:
        pos = order[w]
        prev = [b for b in bibls if order[b] < pos and w not in b.iter()]
        nxt  = [b for b in bibls if order[b] > pos]
        if prev and nxt:
            n += 1
            prev[-1].set("_part", f"{n}:I"); nxt[0].set("_part", f"{n}:F")
        par, before = w.getparent(), w.getprevious()
        if w.tail:
            if before is not None:
                before.tail = (before.tail or "") + w.tail
            else:
                par.text = (par.text or "") + w.tail
        par.remove(w)
    return n


def lines_to_tei(lines: list, page_n: int, join_left: str = None, staging: bool = False, col: str = None) -> etree._Element:
    _attrib = {"type": "page", "n": str(page_n)}
    if col:
        _attrib["col"] = col
    div = etree.Element(
        f"{{{TEI_NS}}}div",
        attrib=_attrib,
        nsmap={None: TEI_NS, "xi": XI_NS}
    )

    # ── Agrupar líneas por structure_type consecutivo ─────────────────────────
    struct_blocks: list = []   # [(struct_type, [lines])]
    for line in lines:
        if not line["text"].strip():
            continue
        st = line.get("structure_type")
        if struct_blocks and struct_blocks[-1][0] == st:
            struct_blocks[-1][1].append(line)
        else:
            struct_blocks.append([st, [line]])

    # ── Fusionar bloques summarium adyacentes ────────────────────────────────
    merged_blocks: list = []
    for st, bl in struct_blocks:
        if st == "summarium" and merged_blocks and merged_blocks[-1][0] == "summarium":
            merged_blocks[-1][1].extend(bl)
        else:
            merged_blocks.append([st, list(bl)])
    struct_blocks = merged_blocks
    # ── Emitir cada bloque según su tipo ──────────────────────────────────────
    first_para = True
    for struct_type, block_lines in struct_blocks:
        if struct_type in ("heading", "header", "main"):
            _emit_head(div, block_lines)
        elif struct_type in ("subheading", "sub"):
            _emit_head(div, block_lines, head_type="sub")
        elif struct_type == "summarium":
            _emit_summarium(div, block_lines)
        else:
            # paragraph o None → lógica original con sangría
            _emit_para_block(div, block_lines,
                             join_left=join_left,
                             is_first_block=first_para,
                             staging=staging)
            first_para = False

    _wrap_foreign(div)
    _emit_spaces(div)
    _mark_bibl_parts(div)
    return div



def build_clean_txt(lines: list) -> str:
    out = []
    prev_region = None
    for line in lines:
        if prev_region and line["region_id"] != prev_region:
            out.append("")
        prev_region = line["region_id"]
        suffix = "¬" if line["soft_hyphen"] else ""
        out.append(line["text"] + suffix)
    return "\n".join(out)


