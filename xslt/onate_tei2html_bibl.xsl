<?xml version="1.0" encoding="UTF-8"?>
<xsl:stylesheet version="1.0"
  xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
  xmlns:tei="http://www.tei-c.org/ns/1.0"
  exclude-result-prefixes="tei">

  <xsl:strip-space elements="*"/>
  <xsl:preserve-space elements="tei:w tei:pc tei:orig tei:reg tei:abbr tei:expan tei:sic tei:corr tei:num"/>

  <xsl:output method="html" encoding="UTF-8" indent="yes"/>

  <xsl:param name="show-tooltips" select="true()"/>

  <!-- Catálogo del teiHeader (incluido por XInclude en el ensamblado):
       obras por @xml:id y personas por @xml:id, para el tooltip de cita. -->
  <xsl:key name="bibl-by-id"   match="tei:listBibl/tei:bibl[@xml:id]"    use="@xml:id"/>
  <xsl:key name="person-by-id" match="tei:listPerson/tei:person[@xml:id]" use="@xml:id"/>

  <!-- ============================================================ -->
  <!-- RAÍZ                                                         -->
  <!-- ============================================================ -->
  <xsl:key name="obra" match="tei:listBibl/tei:bibl" use="@xml:id"/>
  <xsl:key name="persona" match="tei:person" use="@xml:id"/>
  <xsl:key name="lugar" match="tei:place" use="@xml:id"/>

  <!-- Lugares: <placeName ref> y <rs type="place" ref> (lugares.tsv) -->
  <xsl:template match="tei:placeName[@ref] | tei:rs[@type='place'][@ref]">
    <xsl:variable name="p" select="key('lugar', substring-after(@ref, '#'))"/>
    <span class="tei-place">
      <xsl:attribute name="title">
        <xsl:value-of select="($p/tei:placeName[@xml:lang='es'] | $p/tei:placeName)[1]"/>
      </xsl:attribute>
      <xsl:apply-templates/>
    </span>
  </xsl:template>

  <xsl:template match="/">
    <html lang="la">
      <head>
        <meta charset="UTF-8"/>
        <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
        <title>Oñate · De contractibus · Disp. 63</title>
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

        <!-- Una sección por página, dos columnas por sección -->
        <xsl:for-each select="//tei:div[@type='page'][
            not(@n = preceding::tei:div[@type='page']/@n)]">
          <xsl:variable name="page_n" select="@n"/>

          <!-- Cabecera de página (fw del div izquierdo) -->
          <xsl:apply-templates select="//tei:div[@type='page'][@n=$page_n][1]/tei:fw[@place='top-left']"/>

          <!-- Separador de página -->
          <div class="page-sep">
            <span class="page-sep-label">Página <xsl:value-of select="$page_n"/></span>
          </div>

          <!-- Dos columnas -->
          <div class="columns">
            <xsl:for-each select="//tei:div[@type='page'][@n=$page_n]">
              <div class="col">
                <div class="col-label">
                  <xsl:choose>
                    <xsl:when test="position()=1">Col. izq.</xsl:when>
                    <xsl:otherwise>Col. der.</xsl:otherwise>
                  </xsl:choose>
                </div>
                <xsl:apply-templates select="tei:p | tei:note | tei:head | tei:div[@type='summarium']"/>
              </div>
            </xsl:for-each>
          </div>
        </xsl:for-each>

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
      <script>
      (function () {
        function setCtrl(v) {
          document.body.classList.toggle('ctrl-down', v);
        }
        document.addEventListener('keydown', function (e) {
          if (e.key === 'Control') setCtrl(true);
        });
        document.addEventListener('keyup', function (e) {
          if (e.key === 'Control') setCtrl(false);
        });
        // Evitar que quede 'atascado' en ctrl-down si se pierde el
        // foco de la ventana mientras Ctrl está presionado (alt-tab, etc.)
        window.addEventListener('blur', function () { setCtrl(false); });
      })();
      </script>
      </body>
    </html>
  </xsl:template>

  <!-- fw top-left: construye el header completo -->
  <xsl:template match="tei:fw[@place='top-left']">
    <div class="page-header">
      <span><xsl:value-of select="."/></span>
      <span><xsl:value-of select="following-sibling::tei:fw[@place='top-center'][1]"/></span>
      <span><xsl:value-of select="following-sibling::tei:fw[@place='top-right'][1]"/></span>
    </div>
  </xsl:template>
  <xsl:template match="tei:fw"/>
  <xsl:template match="tei:cb"/>

  <!-- PÁRRAFO: el primero de cada columna no lleva sangría
       (continúa texto de la página/columna anterior) -->
  <xsl:template match="tei:p">
    <xsl:choose>
      <xsl:when test="not(preceding-sibling::tei:p)">
        <span class="tei-p tei-p-first"><xsl:apply-templates/></span>
      </xsl:when>
      <xsl:otherwise>
        <span class="tei-p"><xsl:apply-templates/></span>
      </xsl:otherwise>
    </xsl:choose>
  </xsl:template>

  <!-- ORACIÓN -->
  <!-- Oración normal -->
  <xsl:template match="tei:s[not(@part)]">
    <span class="tei-s"><xsl:apply-templates/></span>
    <xsl:text> </xsl:text>
  </xsl:template>

  <!-- Oración partida entre columnas/páginas (@part="I" o "F") -->
  <xsl:template match="tei:s[@part]">
    <span class="tei-s s-part">
      <xsl:attribute name="data-sid">
        <xsl:value-of select="@xml:id"/>
      </xsl:attribute>
      <xsl:if test="@next">
        <xsl:attribute name="data-next">
          <xsl:value-of select="substring-after(@next,'#')"/>
        </xsl:attribute>
      </xsl:if>
      <xsl:if test="@prev">
        <xsl:attribute name="data-prev">
          <xsl:value-of select="substring-after(@prev,'#')"/>
        </xsl:attribute>
      </xsl:if>
      <xsl:apply-templates/>
    </span>
    <xsl:text> </xsl:text>
  </xsl:template>

  <!-- PALABRA -->
  <xsl:template match="tei:w">
    <span class="tei-w" data-lemma="{@lemma}" data-pos="{@pos}" data-msd="{@msd}">
      <xsl:if test="$show-tooltips and normalize-space(@lemma) != ''">
        <span class="tooltip">
          <table>
            <tr>
              <td class="tip-key">lemma</td>
              <td class="tip-lemma">
                <xsl:call-template name="lemma-cell">
                  <xsl:with-param name="lemma" select="string(@lemma)"/>
                  <xsl:with-param name="ref" select="string(@lemmaRef)"/>
                </xsl:call-template>
              </td>
            </tr>
            <xsl:if test="@pos != ''">
              <tr>
                <td class="tip-key">POS</td>
                <td class="tip-pos"><xsl:value-of select="@pos"/></td>
              </tr>
            </xsl:if>
            <xsl:if test="@msd != ''">
              <xsl:call-template name="format-msd">
                <xsl:with-param name="msd" select="@msd"/>
              </xsl:call-template>
            </xsl:if>
            <xsl:if test="@manual = '1'">
              <tr>
                <td class="tip-key">nota</td>
                <td class="tip-val">lemma/pos editado manualmente</td>
              </tr>
            </xsl:if>
          </table>
        </span>
      </xsl:if>
      <xsl:if test="$show-tooltips and normalize-space(@lemma) = '' and ancestor::tei:bibl">
        <!-- Sin tooltip de lemma/POS aquí: la palabra pertenece a una cita
             bibliográfica. El tooltip real vive en el <span class="tei-bibl">
             ancestro (ver template de tei:bibl) y lo puebla JS desde el
             catálogo (data-corresp), no la estructura interna del bibl. -->
      </xsl:if>
      <!-- part="I": añadir guión al final -->
      <xsl:apply-templates/>
      <xsl:if test="@part='I'"><xsl:text>-</xsl:text></xsl:if>
    </span>
    <xsl:if test="not(following-sibling::*[1][self::tei:pc]) and
                  not(following-sibling::*[1][self::tei:lb]) and
                  not(@part='I') and
                  not(not(following-sibling::*) and
                      ancestor::*[following-sibling::*][1]/following-sibling::*[1][self::tei:pc])">
      <xsl:text> </xsl:text>
    </xsl:if>
  </xsl:template>

  <!-- Lema del tooltip: enlace a LiLa si el <w> tiene @lemmaRef
       (lila:N → lemma/N, lilah:N → hypolemma/N); si no, texto. -->
  <xsl:template name="lemma-cell">
    <xsl:param name="lemma"/>
    <xsl:param name="ref"/>
    <!-- Lugares (<placeName>/<rs type="place">): el lema enlaza con Wikidata -->
    <xsl:variable name="pl" select="(ancestor::tei:placeName[@ref] | ancestor::tei:rs[@type='place'][@ref])[1]"/>
    <xsl:variable name="qid" select="key('lugar', substring-after($pl/@ref, '#'))/tei:idno[@type='wikidata']"/>
    <!-- Autores: nombre propio dentro de una cita identificada → su ficha -->
    <xsl:variable name="esPropn" select="(@pos | .//tei:w/@pos)[. = 'PROPN']"/>
    <xsl:variable name="bib" select="ancestor::tei:bibl[@corresp][1]"/>
    <xsl:variable name="obra" select="key('obra', substring-after($bib/@corresp, '#'))"/>
    <xsl:variable name="pers" select="key('persona', substring-after($obra/tei:author/@ref, '#'))"/>
    <xsl:variable name="pwd" select="$pers/tei:idno[@type='wikidata']"/>
    <xsl:variable name="pviaf" select="$pers/tei:idno[@type='VIAF' or @type='viaf']"/>
    <xsl:choose>
      <xsl:when test="$esPropn and $pwd">
        <a class="tip-lila" target="_blank" rel="noopener" title="Ver en Wikidata"
           href="https://www.wikidata.org/wiki/{$pwd}"><xsl:value-of select="$lemma"/></a>
      </xsl:when>
      <xsl:when test="$esPropn and $pviaf">
        <a class="tip-lila" target="_blank" rel="noopener" title="Ver en VIAF"
           href="https://viaf.org/viaf/{$pviaf}"><xsl:value-of select="$lemma"/></a>
      </xsl:when>
      <xsl:when test="$qid">
        <a class="tip-lila" target="_blank" rel="noopener" title="Ver en Wikidata"
           href="https://www.wikidata.org/wiki/{$qid}">
          <xsl:value-of select="$lemma"/>
        </a>
      </xsl:when>
      <xsl:when test="starts-with($ref, 'lila:') or starts-with($ref, 'lilah:')">
        <a class="tip-lila" target="_blank" rel="noopener" title="Ver en LiLa">
          <xsl:attribute name="href">
            <xsl:text>http://lila-erc.eu/data/id/</xsl:text>
            <xsl:choose>
              <xsl:when test="starts-with($ref, 'lilah:')">hypolemma/</xsl:when>
              <xsl:otherwise>lemma/</xsl:otherwise>
            </xsl:choose>
            <xsl:value-of select="substring-after($ref, ':')"/>
          </xsl:attribute>
          <xsl:value-of select="$lemma"/>
        </a>
      </xsl:when>
      <xsl:otherwise><xsl:value-of select="$lemma"/></xsl:otherwise>
    </xsl:choose>
  </xsl:template>

  <!-- Formatea msd: una fila de tabla por rasgo -->
  <xsl:template name="format-msd">
    <xsl:param name="msd"/>
    <xsl:variable name="feat">
      <xsl:choose>
        <xsl:when test="contains($msd, '|')"><xsl:value-of select="substring-before($msd, '|')"/></xsl:when>
        <xsl:otherwise><xsl:value-of select="$msd"/></xsl:otherwise>
      </xsl:choose>
    </xsl:variable>
    <xsl:variable name="key">
      <xsl:choose>
        <xsl:when test="contains($feat, '=')"><xsl:value-of select="substring-before($feat, '=')"/></xsl:when>
        <xsl:otherwise><xsl:value-of select="$feat"/></xsl:otherwise>
      </xsl:choose>
    </xsl:variable>
    <xsl:variable name="val">
      <xsl:choose>
        <xsl:when test="contains($feat, '=')"><xsl:value-of select="substring-after($feat, '=')"/></xsl:when>
        <xsl:otherwise></xsl:otherwise>
      </xsl:choose>
    </xsl:variable>
    <tr>
      <td class="tip-key"><xsl:value-of select="$key"/></td>
      <td class="tip-val"><xsl:value-of select="$val"/></td>
    </tr>
    <xsl:if test="contains($msd, '|')">
      <xsl:call-template name="format-msd">
        <xsl:with-param name="msd" select="substring-after($msd, '|')"/>
      </xsl:call-template>
    </xsl:if>
  </xsl:template>

  <!-- PUNTUACIÓN: margin-left negativo absorbe el espacio previo -->
  <!-- PUNTUACIÓN: word joiner (U+2060) impide wrap entre palabra y punto.
       Si viene precedida de lb, emite primero el salto de línea. -->
  <!-- Hueco en blanco significativo del impreso ({_} en el staging) -->
  <xsl:template match="tei:space">
    <xsl:variable name="n">
      <xsl:choose>
        <xsl:when test="@quantity"><xsl:value-of select="number(@quantity)"/></xsl:when>
        <xsl:otherwise>3</xsl:otherwise>
      </xsl:choose>
    </xsl:variable>
    <span class="tei-space" title="Espacio en blanco en el impreso">
      <xsl:attribute name="style">
        <xsl:value-of select="concat('width:', $n * 0.6, 'em')"/>
      </xsl:attribute>
    </span>
  </xsl:template>

  <xsl:template match="tei:pc">
    <xsl:variable name="prev" select="preceding-sibling::*[1]"/>
    <!-- Puntuacion de APERTURA ( [ : se comporta al reves que el resto:
         espacio normal ANTES (sin word-joiner), pegada SIN espacio a lo
         que sigue. El resto (. , ; : ) ] etc.) se pega a la palabra
         ANTERIOR (word-joiner, sin espacio antes) y lleva espacio despues. -->
    <xsl:variable name="is_open" select=". = '(' or . = '['"/>
    <xsl:choose>
      <xsl:when test="$prev[self::tei:lb and not(@break='no') and @n]">
        <!-- lb antes del pc: el pc se encarga del salto -->
        <br/>
        <xsl:variable name="n" select="$prev/@n"/>
        <xsl:variable name="mod5" select="$n mod 5"/>
        <xsl:choose>
          <xsl:when test="$mod5 = 0">
            <span class="lb-num lb-5"><xsl:value-of select="$n"/></span>
          </xsl:when>
          <xsl:otherwise>
            <span class="lb-num"><xsl:value-of select="$n"/></span>
          </xsl:otherwise>
        </xsl:choose>
      </xsl:when>
      <xsl:when test="$is_open">
        <!-- apertura: espacio normal, sin word-joiner -->
        <xsl:text> </xsl:text>
      </xsl:when>
      <xsl:otherwise>
        <!-- word joiner: impide wrap entre la palabra anterior y el punto -->
        <xsl:text>&#x2060;</xsl:text>
      </xsl:otherwise>
    </xsl:choose>
    <span class="tei-pc"><xsl:value-of select="."/></span>
    <xsl:if test="not($is_open) and not(following-sibling::*[1][self::tei:lb])">
      <xsl:text> </xsl:text>
    </xsl:if>
  </xsl:template>

  <!-- CURSIVA -->
  <xsl:template match="tei:hi[@rend='italic']">
    <span class="tei-hi-italic"><xsl:apply-templates/></span>
  </xsl:template>

  <!-- CITA: cursiva, como en el impreso original -->
  <xsl:template match="tei:q">
    <span class="tei-q"><xsl:apply-templates/></span>
  </xsl:template>

  <!-- CITA DE AUTORIDAD -->
  <xsl:template match="tei:cit">
    <span class="tei-cit">
      <xsl:if test="@xml:id">
        <xsl:attribute name="id"><xsl:value-of select="@xml:id"/></xsl:attribute>
      </xsl:if>
      <xsl:apply-templates/></span>
  </xsl:template>

  <!-- AUTOR -->
  <xsl:template match="tei:author">
    <span class="tei-author">
      <xsl:if test="@ref">
        <xsl:attribute name="data-ref"><xsl:value-of select="@ref"/></xsl:attribute>
      </xsl:if>
      <xsl:apply-templates/></span>
  </xsl:template>

  <!-- ALCANCE BIBLIOGRÁFICO (libro, capítulo, etc.) — se muestra tal cual -->
  <xsl:template match="tei:biblScope">
    <xsl:apply-templates/>
  </xsl:template>

  <!-- REFERENCIA BIBLIOGRÁFICA inline -->
  <xsl:template match="tei:bibl | tei:ref[@type='bibl']">
    <span class="tei-bibl">
      <xsl:if test="@xml:id"><xsl:attribute name="data-bid"><xsl:value-of select="@xml:id"/></xsl:attribute></xsl:if>
      <xsl:if test="@next"><xsl:attribute name="data-bnext"><xsl:value-of select="substring-after(@next,'#')"/></xsl:attribute></xsl:if>
      <xsl:if test="@prev"><xsl:attribute name="data-bprev"><xsl:value-of select="substring-after(@prev,'#')"/></xsl:attribute></xsl:if>
      <xsl:if test="@corresp">
        <xsl:attribute name="data-corresp"><xsl:value-of select="@corresp"/></xsl:attribute>
      </xsl:if>
      <!-- El tooltip se construye desde el catálogo del teiHeader
           (listBibl → author/@ref → listPerson → idno), NO desde la
           estructura interna del <bibl>, que es frágil. Si la obra no está
           en el catálogo, queda vacío (oculto por CSS). -->
      <xsl:if test="$show-tooltips and @corresp">
        <span class="tooltip cit-tooltip">
          <xsl:call-template name="cit-content">
            <xsl:with-param name="work" select="key('bibl-by-id', substring-after(@corresp, '#'))[1]"/>
          </xsl:call-template>
        </span>
      </xsl:if>
      <xsl:apply-templates/></span>
  </xsl:template>

  <!-- Contenido del tooltip de cita: autor [Wikidata · VIAF] · obra -->
  <xsl:template name="cit-content">
    <xsl:param name="work"/>
    <xsl:if test="$work">
      <xsl:variable name="person"
        select="key('person-by-id', substring-after($work/tei:author/@ref, '#'))[1]"/>
      <xsl:if test="normalize-space($work/tei:author) != ''">
        <span class="ct-author"><xsl:value-of select="normalize-space($work/tei:author)"/></span>
      </xsl:if>
      <xsl:if test="$person/tei:idno[@type='wikidata'] or $person/tei:idno[@type='VIAF']">
        <span class="ct-ids">
          <xsl:if test="$person/tei:idno[@type='wikidata']">
            <a class="ct-link" target="_blank" rel="noopener"
               href="https://www.wikidata.org/wiki/{normalize-space($person/tei:idno[@type='wikidata'])}">Wikidata</a>
          </xsl:if>
          <xsl:if test="$person/tei:idno[@type='VIAF']">
            <a class="ct-link" target="_blank" rel="noopener"
               href="https://viaf.org/viaf/{normalize-space($person/tei:idno[@type='VIAF'])}">VIAF</a>
          </xsl:if>
        </span>
      </xsl:if>
      <xsl:if test="normalize-space($work/tei:title) != ''">
        <xsl:if test="normalize-space($work/tei:author) != ''"><xsl:text> · </xsl:text></xsl:if>
        <span class="ct-work"><xsl:value-of select="normalize-space($work/tei:title)"/></span>
      </xsl:if>
    </xsl:if>
  </xsl:template>

  <!-- NOTAS MARGINALES -->
  <xsl:template match="tei:note[@type='marginal']">
    <aside class="tei-note">
      <xsl:if test="tei:num">
        <span class="num"><xsl:value-of select="tei:num"/>. </span>
      </xsl:if>
      <xsl:apply-templates select="tei:hi"/>
    </aside>
  </xsl:template>
  <xsl:template match="tei:note/tei:num"/>
  <xsl:template match="tei:num"><xsl:value-of select="."/></xsl:template>
  <xsl:template match="comment()"/>


  <!-- SALTO DE LÍNEA: preserva la disposición tipográfica original.
       break="no" → guión visible + <br/> (palabra cortada entre líneas)
       @n presente → número de línea en margen izquierdo
       normal      → <br/> sin número -->
  <!-- lb[@break='no'] — lógica retrocompatible:
    El marcador ~ produce rend="no-hyphen"; todo lo demás muestra guion.
    p2 sic//lb[@rend='no-hyphen'] → sin guion (~ dentro de sic)
    p1 sic//lb                    → guion (¬ dentro de sic, retrocompat.)
    p1 lb[@rend='no-hyphen']      → sin guion (~)
       lb[@break='no']            → guion (¬ y archivos anteriores)
  -->
  <xsl:template match="tei:sic//tei:lb[@break='no'][@rend='no-hyphen']" priority="2">
    <br/>
    <xsl:if test="@n">
      <xsl:variable name="n"    select="@n"/>
      <xsl:variable name="mod5" select="$n mod 5"/>
      <xsl:choose>
        <xsl:when test="$mod5 = 0">
          <span class="lb-num lb-5"><xsl:value-of select="$n"/></span>
        </xsl:when>
        <xsl:otherwise>
          <span class="lb-num"><xsl:value-of select="$n"/></span>
        </xsl:otherwise>
      </xsl:choose>
    </xsl:if>
  </xsl:template>

  <xsl:template match="tei:sic//tei:lb[@break='no']" priority="1">
    <xsl:text>-</xsl:text><br/>
    <xsl:if test="@n">
      <xsl:variable name="n"    select="@n"/>
      <xsl:variable name="mod5" select="$n mod 5"/>
      <xsl:choose>
        <xsl:when test="$mod5 = 0">
          <span class="lb-num lb-5"><xsl:value-of select="$n"/></span>
        </xsl:when>
        <xsl:otherwise>
          <span class="lb-num"><xsl:value-of select="$n"/></span>
        </xsl:otherwise>
      </xsl:choose>
    </xsl:if>
  </xsl:template>

  <xsl:template match="tei:lb[@break='no'][@rend='no-hyphen']" priority="1">
    <br/>
    <xsl:if test="@n">
      <xsl:variable name="n"    select="@n"/>
      <xsl:variable name="mod5" select="$n mod 5"/>
      <xsl:choose>
        <xsl:when test="$mod5 = 0">
          <span class="lb-num lb-5"><xsl:value-of select="$n"/></span>
        </xsl:when>
        <xsl:otherwise>
          <span class="lb-num"><xsl:value-of select="$n"/></span>
        </xsl:otherwise>
      </xsl:choose>
    </xsl:if>
  </xsl:template>

  <xsl:template match="tei:lb[@break='no']">
    <xsl:text>-</xsl:text><br/>
  </xsl:template>

  <xsl:template match="tei:lb[not(@break='no') and @n]">
    <!-- Si el siguiente hermano es pc, el pc se encarga del salto -->
    <xsl:if test="not(following-sibling::*[1][self::tei:pc])">
      <!-- Suprimir <br/> en lb n=1 de párrafos no-primeros (la sangría lo marca) -->
      <xsl:if test="not(not(preceding-sibling::*) and parent::tei:s[not(preceding-sibling::*)] and ancestor::tei:p[preceding-sibling::tei:p])">
        <br/>
      </xsl:if>
      <xsl:variable name="n" select="@n"/>
      <xsl:variable name="mod5" select="$n mod 5"/>
      <xsl:choose>
        <xsl:when test="$mod5 = 0">
          <span class="lb-num lb-5"><xsl:value-of select="$n"/></span>
        </xsl:when>
        <xsl:otherwise>
          <span class="lb-num"><xsl:value-of select="$n"/></span>
        </xsl:otherwise>
      </xsl:choose>
    </xsl:if>
  </xsl:template>

  <xsl:template match="tei:lb">
    <br/>
  </xsl:template>

  <!-- CHOICE: renderiza como una sola <span> con forma original y expansión en tooltip.
       La estructura TEI es <choice><abbr|orig><w/></abbr|orig><expan|reg/></choice>.
       El <w> lleva lemma/pos/msd; <expan>/<reg> lleva la forma completa. -->
  <!-- CHOICE sic/corr: texto original con subrayado rojo, corr en tooltip -->
  <xsl:template match="tei:choice[tei:sic]">
    <span class="tei-w tei-sic"
          data-lemma="{tei:sic/tei:w/@lemma}"
          data-pos="{tei:sic/tei:w/@pos}"
          data-msd="{tei:sic/tei:w/@msd}">
      <xsl:if test="$show-tooltips">
        <span class="tooltip">
          <table>
            <xsl:if test="tei:sic/tei:w/@lemma != ''">
              <tr>
                <td class="tip-key">lemma</td>
                <td class="tip-lemma">
                  <xsl:call-template name="lemma-cell">
                    <xsl:with-param name="lemma" select="string(tei:sic/tei:w/@lemma)"/>
                    <xsl:with-param name="ref" select="string(tei:sic/tei:w/@lemmaRef)"/>
                  </xsl:call-template>
                </td>
              </tr>
            </xsl:if>
            <xsl:if test="tei:sic/tei:w/@pos != ''">
              <tr>
                <td class="tip-key">POS</td>
                <td class="tip-pos"><xsl:value-of select="tei:sic/tei:w/@pos"/></td>
              </tr>
            </xsl:if>
            <xsl:if test="tei:sic/tei:w/@msd != ''">
              <xsl:call-template name="format-msd">
                <xsl:with-param name="msd" select="tei:sic/tei:w/@msd"/>
              </xsl:call-template>
            </xsl:if>
            <xsl:if test="tei:corr/tei:choice/tei:orig/tei:w">
              <tr>
                <td class="tip-key">corr</td>
                <td class="tip-expan"><xsl:value-of select="tei:corr/tei:choice/tei:orig/tei:w"/></td>
              </tr>
            </xsl:if>
            <tr>
              <td class="tip-key">
                <xsl:choose>
                  <xsl:when test="tei:corr/tei:choice/tei:orig/tei:w">reg</xsl:when>
                  <xsl:otherwise>corr</xsl:otherwise>
                </xsl:choose>
              </td>
              <td class="tip-expan"><xsl:value-of select="tei:corr/tei:w | tei:corr/tei:choice/tei:reg/tei:w | tei:corr/tei:choice/tei:expan/tei:w"/></td>
            </tr>
          </table>
        </span>
      </xsl:if>
      <xsl:apply-templates select="tei:sic/tei:w/node()"/>
    </span>
    <xsl:if test="not(following-sibling::*[1][self::tei:pc]) and not(following-sibling::*[1][self::tei:lb])">
      <xsl:text> </xsl:text>
    </xsl:if>
  </xsl:template>

  <xsl:template match="tei:choice/tei:sic | tei:choice/tei:corr"/>
  <!-- Suprimir choice anidado dentro de abbr y todos sus descendientes -->
  <xsl:template match="tei:abbr/tei:choice | tei:abbr/tei:choice/tei:orig | tei:abbr/tei:choice/tei:reg | tei:abbr/tei:choice/tei:orig/tei:w | tei:abbr/tei:choice/tei:reg/tei:w"/>

  
  <xsl:template match="tei:choice">
    <xsl:variable name="w" select="((tei:abbr|tei:orig)//tei:w)[1]"/>
    <!-- Fallback NLP: usar expan/w o reg/w cuando abbr/orig/w no tiene @lemma -->
    <xsl:variable name="w_nlp" select="((tei:expan|tei:reg)//tei:w)[1]"/>
    <xsl:variable name="expansion">
      <xsl:choose>
        <xsl:when test="tei:expan"><xsl:value-of select="tei:expan"/></xsl:when>
        <xsl:when test="tei:reg"  ><xsl:value-of select="tei:reg"/></xsl:when>
      </xsl:choose>
    </xsl:variable>
    <xsl:variable name="kind">
      <xsl:choose>
        <xsl:when test="tei:abbr">expan</xsl:when>
        <xsl:otherwise>reg</xsl:otherwise>
      </xsl:choose>
    </xsl:variable>
    <!-- Seleccionar fuente de atributos NLP: preferir abbr/w si tiene @lemma, sino expan/w -->
    <xsl:variable name="lemma">
      <xsl:choose>
        <xsl:when test="$w/@lemma != ''"><xsl:value-of select="$w/@lemma"/></xsl:when>
        <xsl:otherwise><xsl:value-of select="$w_nlp/@lemma"/></xsl:otherwise>
      </xsl:choose>
    </xsl:variable>
    <!-- @lemmaRef (LiLa) del mismo <w> del que sale el lema -->
    <xsl:variable name="lemmaRef">
      <xsl:choose>
        <xsl:when test="$w/@lemma != ''"><xsl:value-of select="$w/@lemmaRef"/></xsl:when>
        <xsl:otherwise><xsl:value-of select="$w_nlp/@lemmaRef"/></xsl:otherwise>
      </xsl:choose>
    </xsl:variable>
    <xsl:variable name="pos">
      <xsl:choose>
        <xsl:when test="$w/@pos != ''"><xsl:value-of select="$w/@pos"/></xsl:when>
        <xsl:otherwise><xsl:value-of select="$w_nlp/@pos"/></xsl:otherwise>
      </xsl:choose>
    </xsl:variable>
    <xsl:variable name="msd">
      <xsl:choose>
        <xsl:when test="$w/@msd != ''"><xsl:value-of select="$w/@msd"/></xsl:when>
        <xsl:otherwise><xsl:value-of select="$w_nlp/@msd"/></xsl:otherwise>
      </xsl:choose>
    </xsl:variable>
    <xsl:variable name="manual" select="$w/@manual = '1' or $w_nlp/@manual = '1'"/>
    <!-- Forma con macron pero sin s larga, cuando abbr contiene un choice
         anidado (p.ej. abbr=ſecundū / expan=secundum / reg=secundū) -->
    <xsl:variable name="reg_nested" select="tei:abbr/tei:choice/tei:reg/tei:w"/>

    <span class="tei-w tei-choice-{$kind}"
          data-lemma="{$lemma}" data-pos="{$pos}" data-msd="{$msd}">
      <xsl:if test="@wpair">
        <xsl:attribute name="data-wpair"><xsl:value-of select="@wpair"/></xsl:attribute>
      </xsl:if>
      <xsl:if test="$show-tooltips and ($lemma != '' or $expansion != '')">
        <span class="tooltip">
          <table>
            <xsl:if test="$lemma != ''">
              <tr>
                <td class="tip-key">lemma</td>
                <td class="tip-lemma">
                  <xsl:call-template name="lemma-cell">
                    <xsl:with-param name="lemma" select="string($lemma)"/>
                    <xsl:with-param name="ref" select="string($lemmaRef)"/>
                  </xsl:call-template>
                </td>
              </tr>
            </xsl:if>
            <xsl:if test="$pos != ''">
              <tr>
                <td class="tip-key">POS</td>
                <td class="tip-pos"><xsl:value-of select="$pos"/></td>
              </tr>
            </xsl:if>
            <xsl:if test="$msd != ''">
              <xsl:call-template name="format-msd">
                <xsl:with-param name="msd" select="$msd"/>
              </xsl:call-template>
            </xsl:if>
            <xsl:if test="$manual">
              <tr>
                <td class="tip-key">nota</td>
                <td class="tip-val">lemma/pos editado manualmente</td>
              </tr>
            </xsl:if>
            <xsl:if test="$reg_nested != ''">
              <tr>
                <td class="tip-key">reg</td>
                <td class="tip-expan"><xsl:value-of select="$reg_nested"/></td>
              </tr>
            </xsl:if>
            <xsl:if test="$expansion != ''">
              <tr>
                <td class="tip-key"><xsl:value-of select="$kind"/></td>
                <td class="tip-expan"><xsl:value-of select="$expansion"/></td>
              </tr>
            </xsl:if>
          </table>
        </span>
      </xsl:if>
      <!-- Texto original: puede contener <lb break="no"/> -->
      <xsl:apply-templates select="$w/node()"/>
    </span>
    <xsl:if test="not(following-sibling::*[1][self::tei:pc]) and not(following-sibling::*[1][self::tei:lb])">
      <xsl:text> </xsl:text>
    </xsl:if>
  </xsl:template>

  <!-- lb break="no" de continuación en item con label (soft-hyphen entre líneas):
       guión + br + número + spacer de alineación.
       Solo aplica si hay un lb precedente en el mismo item (no es el primero). -->
  <xsl:template match="tei:item[tei:label]//tei:w/tei:lb[@break='no' and @n
      and preceding::tei:lb[
        ancestor::tei:item[generate-id(.)=
          generate-id(current()/ancestor::tei:item)]]]">
    <xsl:text>-</xsl:text><br/>
    <xsl:variable name="n"    select="@n"/>
    <xsl:variable name="mod5" select="$n mod 5"/>
    <xsl:choose>
      <xsl:when test="$mod5 = 0">
        <span class="lb-num lb-5"><xsl:value-of select="$n"/></span>
      </xsl:when>
      <xsl:otherwise>
        <span class="lb-num"><xsl:value-of select="$n"/></span>
      </xsl:otherwise>
    </xsl:choose>
    <span class="tei-item-cont">&#160;</span>
  </xsl:template>

  <!-- Suprimir abbr/orig/expan/reg — gestionados por el template de choice -->
  <xsl:template match="tei:choice/tei:abbr | tei:choice/tei:orig"/>
  <xsl:template match="tei:expan | tei:reg"/>

  <!-- ENCABEZADO principal (header/heading) -->
  <xsl:template match="tei:head[not(@type)]">
    <p class="tei-head"><xsl:apply-templates/></p>
  </xsl:template>

  <!-- SUBENCABEZADO (subheading) -->
  <xsl:template match="tei:head[@type='sub']">
    <p class="tei-subhead"><xsl:apply-templates/></p>
  </xsl:template>

  <!-- Primer lb dentro de item: solo número, sin salto (el label ocupa esa línea) -->
  <xsl:template match="tei:item//tei:lb[not(@break='no') and @n
      and not(preceding::tei:lb[
        ancestor::tei:item[generate-id(.)=
          generate-id(current()/ancestor::tei:item)]])]">
    <xsl:variable name="n"    select="@n"/>
    <xsl:variable name="mod5" select="$n mod 5"/>
    <xsl:choose>
      <xsl:when test="$mod5 = 0">
        <span class="lb-num lb-5"><xsl:value-of select="$n"/></span>
      </xsl:when>
      <xsl:otherwise>
        <span class="lb-num"><xsl:value-of select="$n"/></span>
      </xsl:otherwise>
    </xsl:choose>
  </xsl:template>

  <!-- lb de continuación en item con label: br + número + spacer de alineación -->
  <xsl:template match="tei:item[tei:label]//tei:lb[not(@break='no') and @n
      and preceding::tei:lb[
        ancestor::tei:item[generate-id(.)=
          generate-id(current()/ancestor::tei:item)]]]">
    <br/>
    <xsl:variable name="n"    select="@n"/>
    <xsl:variable name="mod5" select="$n mod 5"/>
    <xsl:choose>
      <xsl:when test="$mod5 = 0">
        <span class="lb-num lb-5"><xsl:value-of select="$n"/></span>
      </xsl:when>
      <xsl:otherwise>
        <span class="lb-num"><xsl:value-of select="$n"/></span>
      </xsl:otherwise>
    </xsl:choose>
    <span class="tei-item-cont">&#160;</span>
  </xsl:template>

  <!-- SUMMARIUM -->
  <xsl:template match="tei:div[@type='summarium']">
    <div class="tei-summarium"><xsl:apply-templates/></div>
  </xsl:template>

  <xsl:template match="tei:list">
    <ol class="tei-list"><xsl:apply-templates/></ol>
  </xsl:template>

  <xsl:template match="tei:item[not(tei:label)]">
    <li class="tei-item">
      <span class="tei-item-body"><xsl:apply-templates/></span>
    </li>
  </xsl:template>

  <xsl:template match="tei:item[tei:label]">
    <li class="tei-item">
      <xsl:apply-templates select="tei:label"/>
      <span class="tei-item-body"><xsl:apply-templates select="*[not(self::tei:label)]|text()"/></span>
    </li>
  </xsl:template>

  <xsl:template match="tei:label">
    <span class="tei-label"><xsl:apply-templates/></span>
  </xsl:template>

</xsl:stylesheet>
