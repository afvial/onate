<?xml version="1.0" encoding="UTF-8"?>
<!--
  onate_tei2html_facs.xsl — Visor de facsímil por columna.

  GENERADO AUTOMÁTICAMENTE por scripts/generate_facs_xsl.py.
  No editar a mano: regenerar si cambia el XSLT base.

  Hereda mediante <xsl:import> todos los templates de contenido del base
  (tei:w, tei:s, tei:lb, tei:choice, tei:bibl, tei:cit, etc.).
  Solo sobreescribe el template raíz para añadir:
    · data-col-id="p{N}_{izq|der}" en cada columna (ej: p35_izq, p35_der)
    · .col-wrap + .facs-panel por columna
    · botón [facs] de toggle
    · CSS del visor facsímil
    · script JS (lazy load de coords + canvas highlight)

  Vínculo texto ↔ imagen:
    data-col-id → coords/disp63/p<N>_<lado>.json → lines["N"].bbox
    lb n="N"    → .lb-num hover                → canvas highlight
-->
<xsl:stylesheet version="1.0"
  xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
  xmlns:tei="http://www.tei-c.org/ns/1.0"
  exclude-result-prefixes="tei">

  <!-- Importar base: hereda TODOS los templates de contenido -->
  <xsl:import href="onate_tei2html_bibl.xsl"/>

  <xsl:output method="html" encoding="UTF-8" indent="yes"/>
  <xsl:param name="show-tooltips" select="true()"/>

  <!-- ================================================================== -->
  <!-- TEMPLATE RAÍZ — sobreescribe el del base                           -->
  <!-- Hereda automáticamente: tei:w, tei:s, tei:lb, tei:choice,         -->
  <!--   tei:bibl, tei:cit, tei:pc, tei:head, tei:hi, tei:note, etc.    -->
  <!-- ================================================================== -->
  <xsl:template match="/">
    <html lang="la">
      <head>
        <meta charset="UTF-8"/>
        <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
        <title>Oñate · De contractibus · Disp. 63 · Facsímil</title>
        <style>
          body {
            font-family: "Palatino Linotype", Palatino, "Book Antiqua", Georgia, serif;
            font-size: 0.93rem;
            line-height: var(--lh);
            letter-spacing: 0.01em;
            max-width: 1100px;
            margin: 2rem auto;
            padding: 0 1.5rem;
            color: #222;
            background: #fafaf7;
          }
          h1 { font-size: 1.4rem; text-align: center; margin-bottom: 0.2rem; }
          h2 { font-size: 1.05rem; text-align: center; color: #555;
               font-weight: normal; margin-top: 0; }

          .page-header {
            display: flex;
            justify-content: space-between;
            border-top: 1px solid #aaa;
            border-bottom: 1px solid #aaa;
            padding: 0.2rem 0;
            margin: 1.5rem 0 1rem 0;
            font-size: 0.82rem;
            color: #555;
            
          }

          /* Cuadrícula de líneas — igual que el original impreso */
          :root { --lh: 1.55rem; }   /* altura de línea base */

          body {
            font-size: 0.93rem;
            line-height: var(--lh);
            font-family: "Palatino Linotype", Palatino, "Book Antiqua", Georgia, serif;
            letter-spacing: 0.01em;
          }

          /* Layout dos columnas — ancho fijo, centrado en la ventana */
          .columns {
            display: flex;
            flex-direction: row;
            gap: 2.5rem;
            margin-top: 0.5rem;
            align-items: start;
            width: fit-content;
            margin-left: auto;
            margin-right: auto;
          }
          .col {
            width: 19em;
            flex-shrink: 0;
            flex-grow: 0;
          }
          .col {
            border-right: 1px solid #d0c8b8;
            padding-right: 1.5rem;
            padding-left: 2.5rem;   /* espacio para números de línea */
            white-space: nowrap;    /* edición diplomática: solo &lt;br/&gt; explícitos rompen línea */
            overflow-x: visible;
          }
          .col:last-child {
            border-right: none;
            padding-right: 0;
          }
          .col-label {
          font-size: 0.72rem;
          color: #aaa;
          text-align: center;
          margin-bottom: var(--lh);
          
          letter-spacing: 0.05em;
          }

          span.tei-p {
          display: block;
          margin: 0;
          text-indent: 1.2em;
          line-height: var(--lh);
          }
          span.tei-p-first {
          display: block;
          margin: 0;
          text-indent: 0;
          }

          span.tei-s { display: inline; }
          span.tei-s:hover { background-color: #d2e2f7; border-radius: 2px; }
          span.tei-s.s-part { border-radius: 2px; transition: background 0.15s; }
          span.tei-s.s-part.s-part-active { background-color: #d2e2f7; }
          /* Palabra partida entre columnas/páginas: además del fondo celeste
             heredado de la oración, un subrayado la distingue como palabra
             concreta (no toda la oración) mientras está activo el par. */
          span.tei-w.wpair-active { background-color: #fbd9b5; border-radius: 2px; border-bottom: 1px dotted #7a9abf; }

          span.tei-w {
            display: inline;
            cursor: default;
            border-bottom: 1px dotted transparent;
            transition: border-color 0.15s;
            position: relative;
          }
          span.tei-w:hover { background-color: #fbd9b5; border-radius: 2px; border-bottom: 1px dotted #7a9abf; }
          span.tei-place { border-bottom: 1px dotted #2e7d32; }
          a.place-link { font-size: 0.7em; vertical-align: super; color: #2e7d32; text-decoration: none; margin-left: 1px; }
          span.tei-space { display: inline-block; border-bottom: 1px dotted #999; height: 0.9em; vertical-align: baseline; cursor: default; }

          span.tei-w[data-pos="VERB"]  { color: #1a4a8a; }
          span.tei-w[data-pos="NOUN"]  { color: #222; }
          span.tei-w[data-pos="ADJ"]   { color: #3a6a3a; }
          span.tei-w[data-pos="ADV"]   { color: #7a4a00; }
          span.tei-w[data-pos="ADP"]   { color: #666; }
          span.tei-w[data-pos="CCONJ"] { color: #888; }
          span.tei-w[data-pos="PRON"]  { color: #7a2a7a; }
          span.tei-w[data-pos="X"]     { color: #aaa; }

          .tooltip {
            display: none;
            position: absolute;
            bottom: 2.2em;
            left: 0;
            background: #2a2a2a;
            color: #fff;
            font-size: 0.68rem;
            font-family: monospace;
            padding: 0.3em 0.6em;
            border-radius: 4px;
            white-space: nowrap;
            width: max-content;
            min-width: 100%;
            z-index: 10;
            pointer-events: none;
            box-shadow: 0 2px 6px rgba(0,0,0,0.4);
          }
          .tooltip table { border-collapse: collapse; line-height: 1.6; font-size: 0.65rem; }
          .tooltip td { padding: 0 0.4em 0 0; vertical-align: top; }
          .tooltip .tip-key   { color: #888; }
          .tooltip .tip-lemma { color: #7ec8e3; font-weight: bold; }
          .tooltip .tip-pos   { color: #f0c060; }
          .tooltip .tip-val   { color: #aaddaa; }
          .tooltip.cit-tooltip { font-family: inherit; font-size: 0.7rem; font-style: normal; }
          .tooltip .ct-author { color: #7ec8e3; font-weight: bold; }
          .tooltip .ct-work   { color: #f0c060; font-style: italic; }
          .tooltip .ct-loc    { color: #aaddaa; }
          span.tei-w:hover .tooltip { display: block; }
          span.tei-sic:hover .tooltip { display: block; }

          /* Lema enlazado a LiLa. Solo los tooltips con enlace reciben el
             ratón; el ::after cubre el hueco entre palabra y tooltip para
             que la palabra siga en :hover mientras el ratón sube. */
          .tooltip a.tip-lila { color: inherit; text-decoration: underline dotted; }
          .tooltip a.tip-lila:hover { text-decoration: underline; }
          /* Enlaces del tooltip de cita (Wikidata, VIAF) */
          .tooltip .ct-ids { margin-left: 0.4em; }
          .tooltip a.ct-link { color: #c9b8ff; text-decoration: underline dotted; margin-left: 0.3em; font-size: 0.9em; }
          .tooltip a.ct-link:hover { text-decoration: underline; }
          .tooltip:has(a) { pointer-events: auto; }
          .tooltip:has(a)::after {
            content: "";
            position: absolute;
            left: 0; right: 0;
            top: 100%;
            height: 1.4em;
          }

          /* abbr: subrayado punteado marrón (forma abreviada) */
          span.tei-choice-abbr {
            border-bottom: 1px dotted #8a6a2a;
            cursor: default;
          }
          /* orig: subrayado punteado gris (grafía original) */
          span.tei-choice-orig {
            border-bottom: 1px dotted #999;
            cursor: default;
          }
          .tip-expan { color: #f0a060; }

          span.tei-pc {
            margin-left: 0.0em;  /* separación mínima */
          }
          span.tei-sic {
            display: inline;
            cursor: default;
            border-bottom: 1px dotted transparent;
            transition: border-color 0.15s;
            position: relative;
          }
          span.tei-sic:hover { background-color: #fbd9b5; border-radius: 2px; border-bottom: 1px dotted #7a9abf; }
          span.tei-hi-italic { font-style: italic; padding-right: 0.15em; }
          /* En el summarium (todo en cursiva), el énfasis del impreso va en redonda */
          div.tei-summarium span.tei-hi-italic { font-style: normal; }
          span.tei-q    { font-style: italic; padding-right: 0.15em; }
          span.tei-bibl { margin-right: -0.05em; position: relative; cursor: default; }
          span.tei-bibl.bibl-part-active { background: rgba(255, 200, 0, 0.30); border-radius: 2px; }
          /* Tooltip de cita bibliografica: solo con Ctrl presionado */
          body.ctrl-down span.tei-bibl:hover > .tooltip.cit-tooltip { display: block; }
          .tooltip.cit-tooltip:empty { display: none !important; }
          /* Mientras Ctrl esta presionado, ocultar el tooltip normal de
             palabra dentro de una cita para no superponer ambos */
          body.ctrl-down span.tei-bibl:hover span.tei-w > .tooltip:not(.cit-tooltip) { display: none !important; }

          /* Citas de autoridad */
          span.tei-cit {
            border-bottom: 1px dotted #c09050;
            cursor: default;
          }
          span.tei-cit:hover {
            background: #fdf5e6;
            border-radius: 2px;
          }
         
          /* Abreviaturas y grafías originales */
          span.tei-choice {
            position: relative;
            border-bottom: 1px dashed #b09060;
            cursor: help;
          }
          span.choice-tooltip {
            display: none;
            position: absolute;
            bottom: 1.4em;
            left: 0;
            background: #5a4010;
            color: #fff8e8;
            font-size: 0.65rem;
            font-family: monospace;
            padding: 0.2em 0.5em;
            border-radius: 3px;
            white-space: nowrap;
            z-index: 11;
            pointer-events: none;
          }
          span.tei-choice:hover .choice-tooltip { display: block; }

          aside.tei-note {
            font-size: 0.75rem;
            line-height: 1.4;
            color: #666;
            border-left: 2px solid #c8a96e;
            padding: 0.2rem 0 0.2rem 0.5rem;
            margin: 0.4rem 0;
            background: #fdf8ee;
          }
          aside.tei-note .num {
            font-weight: bold;
            color: #8a6a2a;
          }

          .legend {
            margin-top: 2rem;
            padding: 0.8rem 1rem;
            background: #f0f0e8;
            border-radius: 4px;
            font-size: 0.8rem;
          }
          .legend h3 { margin: 0 0 0.5rem 0; font-size: 0.88rem; }
          .legend span { margin-right: 1rem; white-space: nowrap; }

          /* Números de línea en el margen izquierdo */
          .lb-num {
            float: left;
            clear: left;
            width: 2rem;
            margin-left: -2.5rem;
            text-align: right;
            font-size: 0.65rem;
            font-family: monospace;
            color: #bbb;
            line-height: var(--lh);
            pointer-events: none;
            user-select: none;
          }

          /* Cada 5 líneas, número más destacado */
          .lb-num.lb-5 { color: #999; font-weight: bold; }

          /* Encabezados estructurales */
          p.tei-head {
            font-size: 1.05rem;
            font-style: italic;
            text-align: center;
            margin: 0.8rem 0 0.1rem 0;
            text-indent: 0;
            letter-spacing: 0.04em;
            white-space: normal;
            width: 100%;
          }
          p.tei-subhead {
            font-size: 1rem;
            text-align: center;
            margin: 0.2rem 0 0.6rem 0;
            text-indent: 0;
            letter-spacing: 0.05em;
            white-space: normal;
            width: 100%;
          }

          /* Summarium */
          div.tei-summarium {
            margin: 0.6rem 0 0.8rem 0;
          }
          ol.tei-list {
            list-style: none;
            padding: 0;
            margin: 0;
          }
          li.tei-item {
            margin: 0.25rem 0;
            line-height: var(--lh);
            font-style: italic;
            position: relative;
            padding-left: 2.5em;
          }
          li.tei-item .lb-num {
            float: left;
            clear: left;
            margin-left: -5rem;
            width: 2rem;
            text-align: right;
          }
          li.tei-item span.tei-label {
            font-style: normal;
            position: absolute;
            left: 0;
            width: 2.5em;
          }
          span.tei-item-body {
            display: block;
          }
          span.tei-item-indent { display: inline-block; width: 1.8em; }
          span.tei-item-cont   { display: none; }
          span.tei-label {
            margin-right: 0.35em;
          }

          /* Separador entre páginas */
          .page-sep {
            text-align: center;
            margin: 2rem 0 0.5rem 0;
            border-top: 1px solid #bbb;
            padding-top: 0.4rem;
          }
          .page-sep-label {
            font-size: 0.78rem;
            color: #888;
            
            letter-spacing: 0.08em;
          }

          .nav-links { display: flex; justify-content: center; gap: 0.5rem; margin: 0 0 0.8rem 0; }
          a.nav-btn {
            font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
            font-size: 0.78rem;
            letter-spacing: 0.02em;
            color: #5a4a20;
            background: #f3eddc;
            border: 1px solid #cdbf99;
            border-radius: 4px;
            padding: 0.25rem 0.75rem;
            text-decoration: none;
          }
          a.nav-btn:hover { background: #e9dfc2; border-color: #b09060; color: #3a2e10; }
          a.nav-btn:focus-visible { outline: 2px solid #b09060; outline-offset: 2px; }

          .stats {
            font-size: 0.78rem;
            color: #999;
            text-align: right;
            margin-bottom: 0.5rem;
          }
        
          /* Texto: comportamiento base (hover oración y palabra desde CSS base) */
          .tei-w.box-active, .tei-pc.box-active, .tei-space.box-active { background-color: #fbd9b5; border-radius: 2px; }

          /* Layout */
          .columns { display: block; }
          .col-wrap {
            display: flex;
            flex-direction: row;
            align-items: flex-start;
            margin-bottom: 2rem;
          }

          /* Columna de texto: ancho fijo e igual en todas las páginas, mayor
             que los 19em de la base para que las líneas largas (white-space:
             nowrap) no toquen el borde. Ajustar solo --col-w. */
          :root { --col-w: 21em; }
          .columns:not(.single-col) .col-wrap > .col {
            width: var(--col-w);
          }

          /* Panel facsímil */
          .facs-panel {
            display: block;
            width: 400px;
            min-width: 400px;
            margin-left: 0.75rem;
            background: transparent;   /* mismo color que la página */
          }
          /* Página de una sola columna: facsímil arriba, texto abajo.
             column-reverse invierte visualmente sin tocar el DOM (el
             texto sigue siendo .col, el facsímil .facs-panel). */
          .columns.single-col .col-wrap {
            flex-direction: column-reverse;
            align-items: center;
          }
          .columns.single-col .col {
            border-right: none;   /* .col nunca es :last-child aquí (le sigue .facs-panel) */
            margin-left: -10rem;   /* desplazar a la izquierda */
          }
          .columns.single-col .facs-panel {
            width: 100%;
            max-width: 45em;
            min-width: 0;
            margin-left: 0;
            margin-bottom: 0.75rem;
            border-left: none;
            border-bottom: 1px solid #d0c8b8;
          }
          .columns.single-col .facs-scroll,
          .columns.single-col .facs-img {
            width: 100%;
          }
          .facs-scroll { position: relative; width: 400px; }
          .facs-img   { display: block; width: 100%; }
          .facs-canvas {
            position: absolute;
            top: 0; left: 0;
            width: 100%;
            pointer-events: none;
          }

          /* lb-num de break=no: en DOM pero invisible */
          .lb-num.lb-break { visibility: hidden; }

          /* Destino de un enlace de la concordancia (#pg_63_N_col:línea:forma:n):
             mismo destacado que al pasar el ratón por una palabra */
          span.tei-w.search-target,
          span.tei-w.search-target-line {
            background-color: #fdeee0;
            border-radius: 2px;
            border-bottom: 1px dotted #7a9abf;
          }

          /* Botones Concordancia / Traducción: fijos arriba a la derecha,
             siempre a mano aunque la página sea larga */
          .nav-links {
            position: fixed;
            top: 0.6rem;
            right: 0.8rem;
            z-index: 50;
            margin: 0;
          }
          a.nav-btn { box-shadow: 0 1px 3px rgba(0,0,0,0.12); }

          /* Índice de páginas: botón fijo arriba a la izquierda que abre la
             lista de página-columna para saltar sin hacer scroll */
          .pg-index { position: fixed; top: 0.6rem; left: 0.8rem; z-index: 60;
            font-family: system-ui, -apple-system, "Segoe UI", sans-serif; }
          .pg-toggle { font: 600 13px system-ui, sans-serif; padding: 5px 11px; border-radius: 6px;
            border: 1px solid #c9bfa9; background: #fffdf8; color: #3b3326; cursor: pointer;
            box-shadow: 0 1px 3px rgba(0,0,0,0.12); }
          .pg-toggle:hover { border-color: #7a9abf; }
          .pg-panel { margin-top: 6px; background: #fffdf8; border: 1px solid #c9bfa9; border-radius: 8px;
            box-shadow: 0 4px 16px rgba(0,0,0,0.15); padding: 8px; max-width: min(560px, 92vw);
            max-height: 70vh; overflow-y: auto; display: grid;
            grid-template-columns: repeat(auto-fill, minmax(4.6em, 1fr)); gap: 4px; }
          .pg-panel[hidden] { display: none; }
          .pg-panel a { font: 12.5px ui-monospace, Menlo, monospace; text-decoration: none; color: #3b3326;
            border: 1px solid #e3dccb; border-radius: 5px; padding: 3px 5px; text-align: center; white-space: nowrap; }
          .pg-panel a:hover { border-color: #7a9abf; background: #f3f6fa; }
          .pg-panel a.on { background: #fdeee0; border-color: #d9a47a; font-weight: 600; }
          .col-wrap { scroll-margin-top: 3rem; }
        </style>
      </head>
      <body>
        <h1>Pedro de Oñate · <em>De contractibus</em></h1>
        <h2>Disputatio LXIII</h2>
        <p class="nav-links">
          <a class="nav-btn" href="concordancia.html">Concordancia</a>
          <a class="nav-btn" href="disp63_trad.html">Traducción</a>
          <a class="nav-btn" href="oracion.html">Análisis por oración</a>
        </p>

        <div class="stats">
          Palabras: <xsl:value-of select="count(//tei:w)"/> ·
          Oraciones: <xsl:value-of select="count(//tei:s)"/> ·
          Párrafos: <xsl:value-of select="count(//tei:p)"/>
        </div>

        

        <!-- Una sección por página, dos columnas + panel facsímil por sección -->
        <xsl:for-each select="//tei:div[@type='page'][
            not(@n = preceding::tei:div[@type='page']/@n)]">
          <xsl:variable name="page_n" select="@n"/>

          <!-- Cabecera de página -->
          <xsl:apply-templates select="//tei:div[@type='page'][@n=$page_n][1]/tei:fw[@place='top-left']"/>

          <!-- Separador de página -->
          <div class="page-sep">
            <span class="page-sep-label">Página <xsl:value-of select="$page_n"/></span>
          </div>

          <!-- Columnas con panel facsímil. ncols=1 -> layout vertical -->
          <xsl:variable name="ncols" select="count(//tei:div[@type='page'][@n=$page_n])"/>
          <div>
            <xsl:attribute name="class">
              <xsl:choose>
                <xsl:when test="$ncols = 1">columns single-col</xsl:when>
                <xsl:otherwise>columns</xsl:otherwise>
              </xsl:choose>
            </xsl:attribute>
            <xsl:for-each select="//tei:div[@type='page'][@n=$page_n]">
              <!-- col-id = nombre real del fichero fuente, tomado del
                   atributo @col grabado por onate_page2tei.py (izq, der,
                   unica, etc.). Coincide directamente con PAGE XML,
                   coords JSON e imagen. Fallback a izq/der por posición
                   solo si @col no existe (páginas procesadas antes de
                   este cambio). -->
              <xsl:variable name="col_side">
                <xsl:choose>
                  <xsl:when test="@col"><xsl:value-of select="@col"/></xsl:when>
                  <xsl:when test="position()=1">izq</xsl:when>
                  <xsl:otherwise>der</xsl:otherwise>
                </xsl:choose>
              </xsl:variable>
              <xsl:variable name="col_id">
                <xsl:value-of select="concat('pg_63_', $page_n, '_', $col_side)"/>
              </xsl:variable>
              <div class="col-wrap">
                <div class="col" data-col-id="{$col_id}">
                  <xsl:if test="$ncols &gt; 1">
                    <div class="col-label">
                      <xsl:choose>
                        <xsl:when test="$col_side='izq'">Col. izq.</xsl:when>
                        <xsl:when test="$col_side='der'">Col. der.</xsl:when>
                        <xsl:otherwise><xsl:value-of select="$col_side"/></xsl:otherwise>
                      </xsl:choose>
                    </div>
                  </xsl:if>
                  <xsl:apply-templates select="tei:p | tei:note | tei:head | tei:div[@type='summarium']"/>
                </div>
                <div class="facs-panel" data-col-id="{$col_id}">
                  <div class="facs-scroll">
                    <img class="facs-img" alt="facsímil"/>
                    <canvas class="facs-canvas"></canvas>
                  </div>
                </div>
              </div>
            </xsl:for-each>
          </div>
        </xsl:for-each>

        <!-- Leyenda POS -->
        <!-- Leyenda POS -->
        <div class="legend">
          <h3>Colores morfológicos · pasar cursor sobre palabra para ver lemma y POS</h3>
          <span style="color:#1a4a8a">■ VERB</span>
          <span style="color:#222">■ NOUN</span>
          <span style="color:#3a6a3a">■ ADJ</span>
          <span style="color:#7a4a00">■ ADV</span>
          <span style="color:#666">■ ADP</span>
          <span style="color:#888">■ CCONJ</span>
          <span style="color:#7a2a7a">■ PRON</span>
          <span style="color:#aaa">■ X</span>
        </div>

        <!-- Visor facsímil: script -->
        <script>
//<![CDATA[
(function () {
  var COORDS_BASE  = '../../coords/disp63/';
  var FACS_BASE    = '../../facsimiles/disp63/';
  var FACS_EXT     = '.png';
  var EXTRA_OFFSET = 44;
  var cache = {};
  var BIBL_CATALOG_URL = '../../bibl_catalog.json';

  function initAllPanels() {
    alignPanels();
    document.querySelectorAll('.facs-panel[data-col-id]').forEach(function (p) {
      initPanel(p, p.dataset.colId);
    });
    wireColumns();
    loadBiblCatalog();
    wireSplitSentences();
    wireSplitBibl();
    wireWordPairs();
    jumpToTarget();
  }

  function alignPanels() {
    document.querySelectorAll('.col-wrap').forEach(function (wrap) {
      var label = wrap.querySelector('.col-label');
      var panel = wrap.querySelector('.facs-panel');
      if (label && panel)
        panel.style.paddingTop =
          (label.getBoundingClientRect().height + EXTRA_OFFSET) + 'px';
    });
  }

  /* data-lb en words y pc */
  function buildLineMap(col) {
    var lbs = Array.from(col.querySelectorAll('.lb-num'));
    col.querySelectorAll('.tei-w, .tei-pc').forEach(function (el) {
      var n = null;
      for (var i = 0; i < lbs.length; i++)
        if (lbs[i].compareDocumentPosition(el) & 4)
          n = parseInt(lbs[i].textContent.trim(), 10);
      if (n !== null) el.dataset.lb = String(n);
    });
  }

  /* Línea del par en palabras cortadas:
     Caso A: lb-break DENTRO del word (un solo span)
     Caso B: lb-break como hermano del word (dos spans) */
  function getBrokenPartnerLine(wEl) {
    /* Caso A */
    var inner = wEl.querySelector('.lb-break');
    if (inner) return parseInt(inner.textContent.trim(), 10);
    /* Caso B: lb-break como siguiente hermano */
    var el = wEl.nextSibling;
    while (el && (el.nodeType === 3 ||
                  (el.nodeType === 1 && el.tagName === 'BR')))
      el = el.nextSibling;
    if (el && el.nodeType === 1 &&
        el.classList && el.classList.contains('lb-break'))
      return parseInt(el.textContent.trim(), 10);
    /* Caso B inverso: este word es la Parte F */
    el = wEl.previousSibling;
    while (el && (el.nodeType === 3 && el.textContent.trim() === ''))
      el = el.previousSibling;
    if (el && el.nodeType === 1 &&
        el.classList && el.classList.contains('lb-break'))
      return parseInt(wEl.dataset.lb, 10); /* usar su propia línea como "principal" */
    return null;
  }

  function initPanel(panel, colId) {
    if (panel.dataset.ready) return;
    panel.dataset.ready = '1';
    var img    = panel.querySelector('.facs-img');
    var canvas = panel.querySelector('.facs-canvas');

    function trySync() {
      if (img.naturalWidth > 0 && canvas.width <= 300)
        syncCanvas(panel);
    }

    img.addEventListener('load',  trySync);
    img.addEventListener('error', function () {
      console.warn('onate-facs: imagen no encontrada:', img.src);
    });
    img.src = FACS_BASE + colId + FACS_EXT;
    /* Varios intentos para imágenes en caché (onload no siempre dispara) */
    trySync();
    setTimeout(trySync,  50);
    setTimeout(trySync, 300);
    if (cache.hasOwnProperty(colId)) return;
    cache[colId] = null;
    loadCoords(colId);
  }

  /* Coordenadas: primero <colId>.js con <script> (funciona también desde
     file://, donde fetch() de archivos locales está bloqueado); si no
     existe, el .json con fetch (necesita servidor). */
  function loadCoords(colId) {
    var store = window.ONATE_COORDS || {};
    if (store[colId]) { cache[colId] = store[colId]; return; }
    var s = document.createElement('script');
    s.src = COORDS_BASE + colId + '.js';
    s.onload = function () {
      var d = (window.ONATE_COORDS || {})[colId];
      if (d) cache[colId] = d; else fetchJson(colId);
    };
    s.onerror = function () { fetchJson(colId); };
    document.head.appendChild(s);
  }
  function fetchJson(colId) {
    fetch(COORDS_BASE + colId + '.json')
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function (d) { cache[colId] = d; })
      .catch(function (e) { cache[colId] = false;
                            console.warn('onate-facs: sin coordenadas para', colId,
                                         '(' + e.message + '). Genera los .js con: '
                                         + 'python3 scripts/onate_coords.py --from-json coords/disp63/*.json'); });
  }

  /* Sincronizar canvas con la imagen: trabaja en coords de pantalla.
     Guarda los factores de escala en canvas._sx/_sy para drawWordRect. */
  function syncCanvas(panel) {
    var img    = panel.querySelector('.facs-img');
    var canvas = panel.querySelector('.facs-canvas');
    var nw     = img.naturalWidth;
    var nh     = img.naturalHeight;
    if (!nw || !nh) return;
    /* .facs-scroll tiene width fija en CSS → fiable aunque img aún no esté pintada */
    var scroll = panel.querySelector('.facs-scroll');
    var dw     = (scroll && scroll.offsetWidth > 0) ? scroll.offsetWidth
                 : (img.offsetWidth > 0 ? img.offsetWidth : 400);
    var dh     = Math.round(nh * dw / nw);
    canvas.width  = dw;
    canvas.height = dh;
    canvas.style.width  = dw + 'px';
    canvas.style.height = dh + 'px';
    canvas._sx = dw / nw;
    canvas._sy = dh / nh;
  }

  /* Normalizar texto para matching: minúsculas, ſ→s, sin puntuación */
  function norm(t) {
    return (t || '').toLowerCase()
      .replace(/ſ/g, 's')   /* long-s */
      .replace(/[.,;:!?\-()[\]{}'"]/g, '')
      .trim();
  }

  /* Extraer solo el texto visible de la palabra (sin .tooltip ni .lb-break).
     Siempre el texto tal como aparece en pantalla: Transkribus normalmente
     transcribe la forma diplomática literal (ſ, æ, ę, abreviaturas...),
     así que ese es el texto que debe compararse contra las coords en la
     inmensa mayoría de los casos. */
  function wordText(wEl) {
    if (!wEl) return '';
    var clone = wEl.cloneNode(true);
    var tip = clone.querySelector('.tooltip');
    if (tip) tip.remove();
    var hasBreak = clone.querySelector('.lb-break');
    clone.querySelectorAll('.lb-num, .lb-break').forEach(function (s) { s.remove(); });
    var fullText = clone.textContent.replace(/\s+/g, ' ').trim();
    if (hasBreak) {
      var dashIdx = fullText.indexOf('-');
      if (dashIdx > 0) return fullText.substring(0, dashIdx).trim();
    }
    return fullText;
  }

  /* Forma alternativa (normalizada/expandida) tomada del tooltip, SOLO
     como candidato de respaldo cuando el texto visible no encuentra
     coincidencia — útil en páginas procesadas con OCR de Tesseract donde
     la forma normalizada a veces matchea mejor que la diplomática con ſ.
     No se usa nunca como primer intento: para páginas con palabra a
     palabra real de Transkribus, el texto visible YA es el correcto y
     forzar aquí la forma reg/expandida rompe el matching (p. ej.
     'hęres' visible vs 'haeres' del tooltip 'reg'). */
  function wordAltText(wEl) {
    if (!wEl) return '';
    var expan = wEl.querySelector('.tip-expan');
    if (!expan) return '';
    return expan.textContent.replace(/\s+/g, ' ').trim();
  }

  /* Normalización avanzada: ſ→s, ae/oe/ę, sin puntuación */
  function normAdv(t) {
    return (t || '').toLowerCase()
      .replace(/ſ/g, 's')        /* long-s */
      .replace(/æ/g, 'ae')       /* æ */
      .replace(/ę/g, 'ae')       /* ę (e caudata, variante de æ) */
      .replace(/œ/g, 'oe')       /* œ */
      .replace(/&/g, 'et')          /* & → et */
      .replace(/[.,;:!?()\[\]{}\-]/g, '')
      .replace(/\s+/g, '')
      .trim();
  }

  /* Score de similitud textual (0 = igual, Infinity = sin relación) */
  function textScore(a, b) {
    if (!a || !b) return Infinity;
    if (a === b) return 0;
    if (a.startsWith(b)) return a.length - b.length;
    if (b.startsWith(a)) return b.length - a.length + 0.5;
    /* Prefijo común largo */
    var common = 0;
    while (common < a.length && common < b.length && a[common] === b[common])
      common++;
    if (common >= Math.min(a.length, b.length) * 0.7)
      return Math.abs(a.length - b.length) + (Math.min(a.length,b.length) - common);
    return Infinity;
  }

  /* Solo saltar la primera palabra cuando la línea empieza con continuación
     de palabra cortada (flag broken_start puesto por onate_coords.py desde ¬).
     Con coords de Transkribus no se necesita heurística. */
  function countLeadingSkip(line) {
    return line.broken_start ? 1 : 0;
  }

  /* Encontrar la mejor palabra de Tesseract para un tei-w */
  function findTessWord(line, wordEl, allToks) {
    if (!line || !line.words || !line.words.length) return null;
    var b = line.bbox;
    var lws = allToks.filter(function (el) {
      return el.classList.contains('tei-w'); });

    /* Saltar continuaciones al inicio de línea */
    var skip  = countLeadingSkip(line);
    var twords = line.words.slice(skip);
    if (!twords.length) return line.words[0];

    /* Intento 1: match por texto normalizado.
       matchByText() encapsula la lógica de un intento dado un texto TEI
       normalizado, para poder probar primero el texto visible y, solo si
       ese falla, reintentar con la forma alternativa (reg/expandida) del
       tooltip — nunca al revés, porque el texto visible es normalmente
       el que coincide con la transcripción palabra a palabra real de
       Transkribus. */
    /* Para palabras cortadas: la primera parte es siempre la última palabra de la línea */
    if (wordEl && wordEl.querySelector('.lb-break') && twords.length > 0) {
      return twords[twords.length - 1];
    }

    function matchByText(teiNorm) {
      if (teiNorm.length < 1) return null;
      var best = null, bestScore = Infinity;
      twords.forEach(function (tw) {
        var s = textScore(teiNorm, normAdv(tw.text));
        if (s < bestScore) { bestScore = s; best = tw; }
      });
      if (bestScore <= 4) {
        /* Si hay empate (varias palabras con el mismo score), usar el
           orden de ocurrencia: "la 2ª vez que aparece este texto en el
           TEI" empareja con "la 2ª vez que aparece en las coordenadas".
           Más fiable que estimar posición X por conteo de caracteres,
           que falla cuando la tokenización TEI (p.ej. '1' + <pc>.</pc>
           separados) no coincide exactamente con la de Transkribus
           ('1.' como un solo token). */
        var tied = twords.filter(function(tw) {
          return textScore(teiNorm, normAdv(tw.text)) === bestScore;
        });
        if (tied.length === 1) return tied[0];

        var occurrenceIdx = 0;
        if (wordEl && allToks.length) {
          for (var ci2 = 0; ci2 < allToks.length; ci2++) {
            if (allToks[ci2] === wordEl) break;
            if (normAdv(wordText(allToks[ci2])) === teiNorm) occurrenceIdx++;
          }
        }
        if (occurrenceIdx < tied.length) return tied[occurrenceIdx];
        return tied[tied.length - 1];
      }
      /* Fallback: buscar palabra del coords que contenga el token TEI */
      twords.forEach(function (tw) {
        var tn = normAdv(tw.text);
        var an = teiNorm;
        if (an.length >= 2 && tn.includes(an)) {
          var s = tn.length - an.length + 1;
          if (s < bestScore) { bestScore = s; best = tw; }
        }
      });
      return bestScore < Infinity ? best : null;
    }

    var teiNorm = normAdv(wordEl ? wordText(wordEl) : '');
    var m1 = matchByText(teiNorm);
    if (m1) return m1;

    /* Solo si el texto visible no encontró nada: reintentar con la forma
       alternativa (reg/expandida) del tooltip, p. ej. útil en páginas
       con OCR de Tesseract donde la forma normalizada matchea mejor. */
    var altNorm = normAdv(wordEl ? wordAltText(wordEl) : '');
    if (altNorm && altNorm !== teiNorm) {
      var m2 = matchByText(altNorm);
      if (m2) return m2;
    }

    /* Intento 2: X proporcional sobre twords (sin continuaciones) */
    var charsBefore = 0;
    if (wordEl && allToks.length) {
      for (var ci = 0; ci < allToks.length; ci++) {
        if (allToks[ci] === wordEl) break;
        charsBefore += wordText(allToks[ci]).length + 1;
      }
    }
    var wordChars  = wordEl ? wordText(wordEl).length : 3;
    var totalChars = allToks.reduce(function (s, el) {
      return s + wordText(el).length + 1; }, 0) || 1;
    var propX = b.x + ((charsBefore + wordChars * 0.5) / totalChars) * b.w;
    var nearest = null, nearDist = Infinity;
    twords.forEach(function (tw) {
      var d = Math.abs(tw.bbox.x + tw.bbox.w * 0.5 - propX);
      if (d < nearDist) { nearDist = d; nearest = tw; }
    });
    return nearest || twords[0];
  }

  /* Dibujar rectángulo ámbar de palabra en el canvas */
  function drawWordRect(ctx, data, lineN, wordEl, col, alpha) {
    var line = data.lines[String(lineN)];
    if (!line) return;
    var allToks = col ? Array.from(
      col.querySelectorAll('.tei-w[data-lb="' + lineN + '"],' +
                           '.tei-pc[data-lb="' + lineN + '"]')) : [];
    var best = findTessWord(line, wordEl, allToks);
    if (!best) return;
    /* Extender bbox para incluir puntuación inmediatamente siguiente */
    var wb = {x: best.bbox.x, y: best.bbox.y, w: best.bbox.w, h: best.bbox.h};
    var bestIdx = line.words.indexOf(best);
    if (bestIdx >= 0 && bestIdx < line.words.length - 1) {
      var nextW = line.words[bestIdx + 1];
      if (normAdv(nextW.text || '').length === 0 && nextW.bbox.x <= wb.x + wb.w + 12)
        wb.w = (nextW.bbox.x + nextW.bbox.w) - wb.x;
    }
    /* Asegurar que el canvas esté sincronizado antes de dibujar */
    var canvas = ctx.canvas;
    var panel  = canvas.closest ? canvas.closest('.facs-panel') : null;
    if (panel) {
      var img = panel.querySelector('.facs-img');
      if (img && img.offsetWidth > 0 && canvas._sx === undefined) syncCanvas(panel);
    }
    var sx = canvas._sx || 1;
    var sy = canvas._sy || 1;
    ctx.fillStyle   = 'rgba(186,117,23,' + (alpha || 0.18) + ')';
    ctx.fillRect  (wb.x*sx - 2, wb.y*sy - 2, wb.w*sx + 4, wb.h*sy + 4);
    ctx.strokeStyle = '#BA7517';
    ctx.lineWidth   = alpha < 0.3 ? 1 : 1.5;
    ctx.strokeRect(wb.x*sx - 2, wb.y*sy - 2, wb.w*sx + 4, wb.h*sy + 4);
  }

  function drawOnCanvas(colId, lineN, wordEl, col, partnerLineN) {
    var data = cache[colId];
    if (!data || !data.lines || !lineN) return;
    document.querySelectorAll('.facs-panel[data-col-id="' + colId + '"]')
      .forEach(function (panel) {
        var canvas = panel.querySelector('.facs-canvas');
        var ctx    = canvas.getContext('2d');
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        /* Palabra principal */
        drawWordRect(ctx, data, lineN, wordEl, col, 0.38);
        /* Segunda mitad de palabra cortada: directamente words[0]
           (la continuación es siempre la primera palabra de esa línea;
           no pasar por findTessWord/countLeadingSkip que la saltaría) */
        if (partnerLineN && partnerLineN !== lineN) {
          var pl = data.lines[String(partnerLineN)];
          if (pl && pl.words && pl.words.length) {
            var pw = pl.words[0].bbox;
            var sx = canvas._sx || 1, sy = canvas._sy || 1;
            ctx.fillStyle   = 'rgba(186,117,23,0.22)';
            ctx.fillRect  (pw.x*sx-2, pw.y*sy-2, pw.w*sx+4, pw.h*sy+4);
            ctx.strokeStyle = '#BA7517';
            ctx.lineWidth   = 1.5;
            ctx.strokeRect(pw.x*sx-2, pw.y*sy-2, pw.w*sx+4, pw.h*sy+4);
          }
        }
      });
  }

  function clearCanvas(colId) {
    document.querySelectorAll(
      '.facs-panel[data-col-id="' + colId + '"] .facs-canvas')
      .forEach(function (c) {
        c.getContext('2d').clearRect(0, 0, c.width, c.height); });
  }

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;',
               '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function loadBiblCatalog() {
    fetch(BIBL_CATALOG_URL)
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function (catalog) { populateCitTooltips(catalog); })
      .catch(function (e) {
        /* Sin catálogo disponible: las citas simplemente no muestran
           tooltip. No es un error fatal para el resto del visor. */
        console.warn('bibl_catalog.json no disponible:', e);
      });
  }

  function populateCitTooltips(catalog) {
    document.querySelectorAll('.tei-bibl[data-corresp]').forEach(function (span) {
      var id = span.dataset.corresp.replace(/^#/, '');
      var entry = catalog[id];
      var tip = span.querySelector(':scope > .tooltip.cit-tooltip');
      // El XSLT ya rellena el tooltip desde el teiHeader; el JSON solo
      // sirve de respaldo para citas cuyo tooltip quedó vacío.
      if (!entry || !tip || tip.innerHTML.trim() !== '') return;

      var html = '';
      if (entry.author) html += '<span class="ct-author">' + escapeHtml(entry.author) + '</span>';
      if (entry.title) {
        if (html) html += ' · ';
        html += '<span class="ct-work">' + escapeHtml(entry.title) + '</span>';
      }
      tip.innerHTML = html;
    });
  }

  function wireSplitSentences() {
    document.querySelectorAll('.s-part[data-sid]').forEach(function (el) {
      var linkedId = el.dataset.next || el.dataset.prev || '';
      el.addEventListener('mouseenter', function () {
        el.classList.add('s-part-active');
        if (linkedId) {
          var linked = document.querySelector('.s-part[data-sid="' + linkedId + '"]');
          if (linked) linked.classList.add('s-part-active');
        }
      });
      el.addEventListener('mouseleave', function () {
        document.querySelectorAll('.s-part-active').forEach(function (e) {
          e.classList.remove('s-part-active');
        });
      });
    });
  }

  function wireSplitBibl() {
    document.querySelectorAll('.tei-bibl[data-bid]').forEach(function (el) {
      if (!(el.dataset.bnext || el.dataset.bprev)) return;
      el.addEventListener('mouseenter', function () {
        var queue = [el], seen = {};
        while (queue.length) {
          var cur = queue.pop();
          if (seen[cur.dataset.bid]) continue;
          seen[cur.dataset.bid] = true;
          cur.classList.add('bibl-part-active');
          ['bnext', 'bprev'].forEach(function (k) {
            var id = cur.dataset[k];
            if (id) {
              var n = document.querySelector('.tei-bibl[data-bid="' + id + '"]');
              if (n) queue.push(n);
            }
          });
        }
      });
      el.addEventListener('mouseleave', function () {
        document.querySelectorAll('.bibl-part-active').forEach(function (e) {
          e.classList.remove('bibl-part-active');
        });
      });
    });
  }

  function wireWordPairs() {
    document.querySelectorAll('[data-wpair]').forEach(function (el) {
      el.addEventListener('mouseenter', function () {
        var pid = el.dataset.wpair;
        document.querySelectorAll('[data-wpair="' + pid + '"]').forEach(function (halfEl) {
          halfEl.classList.add('wpair-active');
          var halfCol = halfEl.closest('.col[data-col-id]');
          if (!halfCol) return;
          var lineN = parseInt(halfEl.dataset.lb, 10) || null;
          drawOnCanvas(halfCol.dataset.colId, lineN, halfEl, halfCol, null);
        });
      });
      el.addEventListener('mouseleave', function () {
        var pid = el.dataset.wpair;
        document.querySelectorAll('[data-wpair="' + pid + '"]').forEach(function (halfEl) {
          halfEl.classList.remove('wpair-active');
          var halfCol = halfEl.closest('.col[data-col-id]');
          if (halfCol) clearCanvas(halfCol.dataset.colId);
        });
      });
    });
  }

  /* ── Resaltado en el texto por caja del PAGE XML ────────────────────
     Cada <Word> del PAGE XML puede contener palabra + puntuación
     ("[Pretia", "textus,"). Al pasar el ratón se resaltan en el texto
     todos los tokens (tei-w y tei-pc) que caen en la misma caja. */
  /* ¿Va el signo justo después de un hueco del impreso (<space>)? */
  function precededBySpace(col, el) {
    var toks = Array.prototype.slice.call(col.querySelectorAll('.tei-w, .tei-space, .tei-pc'));
    var i = toks.indexOf(el);
    return i > 0 && toks[i - 1].classList.contains('tei-space');
  }

  function ownerWordOfPc(pcEl, col) {
    var lb = pcEl.dataset.lb;
    var toks = Array.from(col.querySelectorAll(
      '.tei-w[data-lb="' + lb + '"],.tei-pc[data-lb="' + lb + '"]'));
    var i = toks.indexOf(pcEl);
    if (precededBySpace(col, pcEl)) return null;   /* tras un hueco: signo suelto */
    var opening = /^[\[\(]$/.test((pcEl.textContent || '').trim());
    var step = opening ? 1 : -1;            /* [ ( → siguiente; resto → anterior */
    for (var j = i + step; j >= 0 && j < toks.length; j += step)
      if (toks[j].classList.contains('tei-w')) return toks[j];
    return null;
  }

  function clearBox(col) {
    col.querySelectorAll('.box-active').forEach(function (e) {
      e.classList.remove('box-active'); });
  }

  function markBox(col, colId, lineN, ownerW) {
    clearBox(col);
    var data = (window.ONATE_COORDS || {})[colId];
    if (!data || !lineN) return;
    var line = data.lines[String(lineN)];
    if (!line) return;
    var toks = Array.from(col.querySelectorAll(
      '.tei-w[data-lb="' + lineN + '"],.tei-pc[data-lb="' + lineN + '"]'));
    var target = findTessWord(line, ownerW, toks);
    if (!target) return;
    toks.forEach(function (t) {
      var w = t.classList.contains('tei-w') ? t : ownerWordOfPc(t, col);
      if (w && findTessWord(line, w, toks) === target) t.classList.add('box-active');
    });
  }

  /* ── Huecos del impreso (<space>) y puntuación suelta tras un hueco ── */
  function drawBbox(colId, r) {
    document.querySelectorAll('.facs-panel[data-col-id="' + colId + '"]').forEach(function (panel) {
      var canvas = panel.querySelector('.facs-canvas');
      var ctx = canvas.getContext('2d');
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      var sx = canvas._sx || 1, sy = canvas._sy || 1;
      ctx.fillStyle = 'rgba(186,117,23,0.22)';
      ctx.fillRect(r.x*sx-2, r.y*sy-2, r.w*sx+4, r.h*sy+4);
      ctx.strokeStyle = '#BA7517';
      ctx.lineWidth = 1.5;
      ctx.strokeRect(r.x*sx-2, r.y*sy-2, r.w*sx+4, r.h*sy+4);
    });
  }

  /* Caja (en las coordenadas) de la última palabra anterior a el */
  function gapContext(col, colId, el) {
    var data = cache[colId];
    if (!data || !data.lines) return null;
    var toks = Array.prototype.slice.call(col.querySelectorAll('.tei-w, .tei-space, .tei-pc'));
    var i = toks.indexOf(el), pw = null;
    for (var k = i - 1; k >= 0; k--) {
      if (toks[k].classList.contains('tei-w')) { pw = toks[k]; break; }
    }
    if (!pw) return null;
    var line = data.lines[String(parseInt(pw.dataset.lb, 10))];
    if (!line || !line.words) return null;
    var c = pw.cloneNode(true), t = c.querySelector('.tooltip');
    if (t) t.remove();
    var vis = normAdv(c.textContent.replace(/\s+/g, ' ').trim());
    for (var j = line.words.length - 1; j >= 0; j--) {
      if (normAdv(line.words[j].text) === vis) return { line: line, idx: j, lineN: parseInt(pw.dataset.lb, 10) };
    }
    return null;
  }

  /* Siguiente token (palabra, hueco o signo) tras el, en orden del texto */
  function nextTok(col, el) {
    var toks = Array.prototype.slice.call(col.querySelectorAll('.tei-w, .tei-space, .tei-pc'));
    var i = toks.indexOf(el);
    return (i >= 0 && i + 1 < toks.length) ? toks[i + 1] : null;
  }

  /* Hueco: la zona vacía entre la palabra anterior y la siguiente. Si el
     hueco abre una línea (la palabra anterior está en otra línea), la zona
     va del margen izquierdo de esa línea hasta su primera caja. */
  function drawGap(col, colId, spEl) {
    var data = cache[colId];
    var nt = nextTok(col, spEl);
    var g = gapContext(col, colId, spEl);
    if (data && data.lines && nt && nt.dataset.lb && (!g || String(nt.dataset.lb) !== String(g.lineN))) {
      var ln = data.lines[String(parseInt(nt.dataset.lb, 10))];
      if (ln && ln.words && ln.words.length) {
        var f = ln.words[0].bbox;
        var x0 = Math.min(ln.bbox ? ln.bbox.x : f.x, f.x - 30);
        drawBbox(colId, { x: x0, y: f.y, w: Math.max(f.x - x0, 4), h: f.h });
        return true;
      }
    }
    if (!g) return false;
    var a = g.line.words[g.idx].bbox, nx = g.line.words[g.idx + 1];
    var x = a.x + a.w;
    var w = nx ? nx.bbox.x - x : Math.round(a.w / 2);
    drawBbox(colId, { x: x, y: a.y, w: Math.max(w, 4), h: a.h });
    return true;
  }

  /* Puntuación precedida de un hueco: usa su propia caja (la siguiente a la
     palabra anterior en la misma línea, o la primera de su línea) */
  function drawFreePc(col, colId, pcEl) {
    if (!precededBySpace(col, pcEl)) return false;
    var data = cache[colId];
    var g = gapContext(col, colId, pcEl);
    var txt = pcEl.textContent.trim();
    if (g && String(pcEl.dataset.lb) === String(g.lineN)) {
      var nx = g.line.words[g.idx + 1];
      if (nx && nx.text.trim() === txt) { drawBbox(colId, nx.bbox); return true; }
    }
    if (data && data.lines && pcEl.dataset.lb) {
      var ln = data.lines[String(parseInt(pcEl.dataset.lb, 10))];
      if (ln && ln.words && ln.words.length && ln.words[0].text.trim() === txt) {
        drawBbox(colId, ln.words[0].bbox); return true;
      }
    }
    return false;
  }

  function wireColumns() {
    document.querySelectorAll('.col[data-col-id]').forEach(function (col) {
      var colId = col.dataset.colId;
      buildLineMap(col);

      col.querySelectorAll('.tei-w').forEach(function (wEl) {
        wEl.addEventListener('mouseenter', function () {
          /* Saltar tokens cuyo texto visible normaliza a vacío (& etc.) */
          var _clone = wEl.cloneNode(true);
          var _tip = _clone.querySelector('.tooltip');
          if (_tip) _tip.remove();
          var _vis = _clone.textContent.replace(/\s+/g, ' ').trim();
          if (!normAdv(_vis)) return;
          var lineN       = parseInt(wEl.dataset.lb, 10) || null;
          var partnerLine = getBrokenPartnerLine(wEl);
          drawOnCanvas(colId, lineN, wEl, col, partnerLine);
          markBox(col, colId, lineN, wEl);
        });
        wEl.addEventListener('mouseleave', function (e) {
          clearBox(col);
          var to = e.relatedTarget;
          if (to && to.classList && to.classList.contains('tei-w')) return;
          clearCanvas(colId);
        });
      });

      /* Puntuación: delega en la palabra de su misma caja */
      col.querySelectorAll('.tei-pc').forEach(function (pcEl) {
        pcEl.addEventListener('mouseenter', function () {
          if (drawFreePc(col, colId, pcEl)) { clearBox(col); pcEl.classList.add('box-active'); return; }
          var w = ownerWordOfPc(pcEl, col);
          if (w) w.dispatchEvent(new Event('mouseenter'));
        });
        pcEl.addEventListener('mouseleave', function () {
          clearBox(col); clearCanvas(colId);
        });
      });

      col.querySelectorAll('.tei-space').forEach(function (spEl) {
        spEl.addEventListener('mouseenter', function () { clearBox(col); spEl.classList.add('box-active'); drawGap(col, colId, spEl); });
        spEl.addEventListener('mouseleave', function () { clearBox(col); clearCanvas(colId); });
      });

      col.addEventListener('mouseleave', function () { clearBox(col); clearCanvas(colId); });
    });
  }

  /* ── Salto desde la concordancia ─────────────────────────────────────
     Hash: #pg_63_48_izq:2:forma:0  (columna : línea : forma diplomática :
     número de aparición de esa forma en la línea). Sin forma, o si no se
     encuentra, se marca la línea entera. */
  function parseTarget() {
    var h;
    try { h = decodeURIComponent(location.hash.replace(/^#/, '')); }
    catch (e) { return null; }
    var m = h.match(/^(pg_[^:]+):(\d+)(?::([^:]*):(\d+))?$/);
    if (!m) return null;
    return { colId: m[1], line: m[2], form: m[3] || '',
             occ: parseInt(m[4] || '0', 10) };
  }

  function findTargetWord(col, t) {
    if (!t.form) return null;
    var target = normAdv(t.form);
    var spans = Array.from(col.querySelectorAll('.tei-w[data-lb="' + t.line + '"]'));
    var exact = [], prefix = [];
    spans.forEach(function (s) {
      var v = normAdv(wordText(s));
      if (!v) return;
      if (v === target) exact.push(s);
      /* primera mitad de una palabra partida: el visible es un prefijo */
      else if (v.length >= 2 && target.indexOf(v) === 0) prefix.push(s);
    });
    if (exact.length > t.occ) return exact[t.occ];
    return exact[0] || prefix[0] || null;
  }

  function drawLineRect(colId, lineN) {
    var data = cache[colId];
    var line = data && data.lines && data.lines[String(lineN)];
    if (!line || !line.bbox) return;
    document.querySelectorAll('.facs-panel[data-col-id="' + colId + '"] .facs-canvas')
      .forEach(function (canvas) {
        var ctx = canvas.getContext('2d'), b = line.bbox;
        var sx = canvas._sx || 1, sy = canvas._sy || 1;
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        ctx.fillStyle = 'rgba(186,117,23,0.18)';
        ctx.fillRect(b.x*sx - 2, b.y*sy - 2, b.w*sx + 4, b.h*sy + 4);
        ctx.strokeStyle = '#BA7517';
        ctx.lineWidth = 1.5;
        ctx.strokeRect(b.x*sx - 2, b.y*sy - 2, b.w*sx + 4, b.h*sy + 4);
      });
  }

  function jumpToTarget() {
    var t = parseTarget();
    if (!t) return;
    var col = document.querySelector('.col[data-col-id="' + t.colId + '"]');
    if (!col) { console.warn('onate-facs: columna no encontrada:', t.colId); return; }
    document.querySelectorAll('.search-target, .search-target-line').forEach(function (e) {
      e.classList.remove('search-target', 'search-target-line');
    });
    var w = findTargetWord(col, t);
    var anchor = w;
    if (w) {
      w.classList.add('search-target');
    } else {
      col.querySelectorAll('.tei-w[data-lb="' + t.line + '"]').forEach(function (e) {
        e.classList.add('search-target-line');
        if (!anchor) anchor = e;
      });
    }
    (anchor || col).scrollIntoView({ block: 'center' });

    /* Rectángulo en el facsímil cuando lleguen la imagen y las coords */
    var tries = 0;
    (function draw() {
      var panel = document.querySelector('.facs-panel[data-col-id="' + t.colId + '"]');
      var img = panel && panel.querySelector('.facs-img');
      var data = cache[t.colId];
      if (data === false || !panel) return;
      if (data && img && img.naturalWidth > 0) {
        var canvas = panel.querySelector('.facs-canvas');
        if (canvas._sx === undefined || canvas.width <= 300) syncCanvas(panel);
        if (w) drawOnCanvas(t.colId, parseInt(t.line, 10), w, col, getBrokenPartnerLine(w));
        else drawLineRect(t.colId, t.line);
        return;
      }
      if (++tries < 60) setTimeout(draw, 150);
    })();
  }

  /* ── Índice de páginas ──────────────────────────────────────────────
     Lista de página-columna construida desde las propias columnas (id =
     data-col-id). Un clic salta a la columna; el botón indica en qué
     página-columna se está leyendo. */
  function buildPageIndex() {
    var cols = Array.prototype.slice.call(document.querySelectorAll('.col[data-col-id]'));
    if (!cols.length || document.querySelector('.pg-index')) return;
    var nav = document.createElement('nav'); nav.className = 'pg-index';
    var btn = document.createElement('button'); btn.type = 'button'; btn.className = 'pg-toggle';
    btn.textContent = 'Páginas ▾';
    var panel = document.createElement('div'); panel.className = 'pg-panel'; panel.hidden = true;
    var links = {};
    cols.forEach(function (col) {
      var id = col.getAttribute('data-col-id');
      var wrap = col.closest('.col-wrap') || col;
      if (!wrap.id) wrap.id = id;
      var m = id.match(/_(\d+)_([^_]+)$/);
      var a = document.createElement('a');
      a.href = '#' + id;
      a.textContent = m ? (m[1] + (m[2] === 'unica' ? '' : ' ' + m[2])) : id;
      a.title = id;
      a.addEventListener('click', function () { panel.hidden = true; });
      panel.appendChild(a); links[id] = a;
    });
    btn.addEventListener('click', function (e) { e.stopPropagation(); panel.hidden = !panel.hidden; });
    document.addEventListener('click', function (e) { if (!nav.contains(e.target)) panel.hidden = true; });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') panel.hidden = true; });
    nav.appendChild(btn); nav.appendChild(panel);
    document.body.appendChild(nav);

    /* página-columna visible: la más alta cuyo borde superior ya pasó
       el primer tercio de la ventana */
    var current = null, ticking = false;
    function update() {
      ticking = false;
      var y = window.innerHeight / 3, best = null;
      cols.forEach(function (col) {
        var r = (col.closest('.col-wrap') || col).getBoundingClientRect();
        if (r.top <= y) best = col.getAttribute('data-col-id');
      });
      best = best || cols[0].getAttribute('data-col-id');
      if (best === current) return;
      if (current && links[current]) links[current].classList.remove('on');
      current = best;
      if (links[current]) links[current].classList.add('on');
      btn.textContent = links[current].textContent.replace(/^(\d+)/, 'p. $1') + ' ▾';
    }
    window.addEventListener('scroll', function () {
      if (!ticking) { ticking = true; requestAnimationFrame(update); }
    }, { passive: true });
    update();
  }
  if (document.readyState === 'loading')
    document.addEventListener('DOMContentLoaded', buildPageIndex);
  else
    buildPageIndex();
  /* #pg_63_41_izq: las imágenes anteriores cambian la altura al cargar;
     volver a la columna cuando ya están todas */
  window.addEventListener('load', function () {
    var h = decodeURIComponent(location.hash.replace(/^#/, ''));
    var el = h && h.indexOf(':') < 0 ? document.getElementById(h) : null;
    if (el) el.scrollIntoView();
  });

  window.addEventListener('hashchange', jumpToTarget);
  /* Las imágenes de páginas anteriores cambian la altura al cargar:
     volver a centrar el destino cuando ya están todas. */
  window.addEventListener('load', function () { if (parseTarget()) jumpToTarget(); });

  if (document.readyState === 'loading')
    document.addEventListener('DOMContentLoaded', initAllPanels);
  else
    initAllPanels();

  // Toggle Ctrl: hover normal = lemma/pos; Ctrl+hover en cita = referencia
  function setCtrl(v) {
    document.body.classList.toggle('ctrl-down', v);
  }
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Control') setCtrl(true);
  });
  document.addEventListener('keyup', function (e) {
    if (e.key === 'Control') setCtrl(false);
  });
  window.addEventListener('blur', function () { setCtrl(false); });
})();
//]]>
        </script>
      </body>
    </html>
  </xsl:template>

  <!-- ================================================================== -->
  <!-- OVERRIDE tei:lb[@break='no']                                       -->
  <!-- El base solo genera guión + <br/> sin lb-num. Aquí añadimos un    -->
  <!-- lb-num invisible para que buildLineMap detecte el cambio de línea. -->
  <!-- ================================================================== -->
  <xsl:template match="tei:lb[@break='no'][@rend='no-hyphen']" priority="2">
    <br/>
    <xsl:if test="@n">
      <xsl:variable name="n"    select="@n"/>
      <xsl:variable name="mod5" select="$n mod 5"/>
      <xsl:choose>
        <xsl:when test="$mod5 = 0">
          <span class="lb-num lb-5 lb-break"><xsl:value-of select="$n"/></span>
        </xsl:when>
        <xsl:otherwise>
          <span class="lb-num lb-break"><xsl:value-of select="$n"/></span>
        </xsl:otherwise>
      </xsl:choose>
    </xsl:if>
  </xsl:template>
  <xsl:template match="tei:lb[@break='no']" priority="1">
    <xsl:text>-</xsl:text><br/>
    <xsl:if test="@n">
      <xsl:variable name="n"    select="@n"/>
      <xsl:variable name="mod5" select="$n mod 5"/>
      <xsl:choose>
        <xsl:when test="$mod5 = 0">
          <span class="lb-num lb-5 lb-break"><xsl:value-of select="$n"/></span>
        </xsl:when>
        <xsl:otherwise>
          <span class="lb-num lb-break"><xsl:value-of select="$n"/></span>
        </xsl:otherwise>
      </xsl:choose>
    </xsl:if>
  </xsl:template>

</xsl:stylesheet>