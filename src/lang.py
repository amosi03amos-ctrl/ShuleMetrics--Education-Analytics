"""English to Kiswahili. To improve wording, edit the right-hand side only."""
import re
from contextvars import ContextVar

LANG = ContextVar("lang", default="en")

# "English|Kiswahili"; {} marks a number or name that changes
PAIRS = r"""Examination level|Ngazi ya mtihani
Search by|Tafuta kwa
School name|Jina la shule
Centre number|Namba ya kituo
Region|Mkoa
District|Wilaya
Choose a region|Chagua mkoa
Choose a district|Chagua wilaya
School name (type to search)|Jina la shule (andika kutafuta)
Start typing the school name|Anza kuandika jina la shule
Analyse|Changanua
New search|Utafutaji mpya
Results year|Mwaka wa matokeo
Section|Sehemu
Compare|Linganisha
School|Shule
Number of schools|Idadi ya shule
Compare up to 4 schools of the same level. School 1 is the school you analysed.|Linganisha hadi shule 4 za ngazi moja. Shule ya 1 ni ile uliyochanganua.
Choose at least one more school to compare.|Chagua angalau shule moja zaidi ya kulinganisha.
Ranking by pass rate|Mpangilio kwa ufaulu
A school with fewer than 30 graded candidates can rank high or low by chance.|Shule yenye watahiniwa chini ya 30 inaweza kuwa juu au chini kwa bahati tu.
NECTA score: for CSEE and ACSEE a lower GPA is better; for PSLE and SFNA a higher average is better.|Alama ya NECTA: kwa CSEE na ACSEE GPA ndogo ni bora; kwa PSLE na SFNA wastani mkubwa ni bora.
Pass rate by school (%)|Ufaulu kwa shule (%)
Overall results by school (%)|Matokeo ya jumla kwa shule (%)
Pass rate of girls and boys by school (%)|Ufaulu wa wasichana na wavulana kwa shule (%)
These schools have no subject in common.|Shule hizi hazina somo linalofanana.
Subject pass rate by school (%)|Ufaulu wa somo kwa shule (%)
Heatmap: subject pass rate (%), green is higher|Ufaulu wa somo (%), kijani ni juu zaidi
Best school in each shared subject|Shule bora katika kila somo linalofanana
Rank|Nafasi
A and B grades %|Alama A na B %
NECTA score|Alama ya NECTA
Highlights|Mambo muhimu
General|Jumla
Subjects|Masomo
Gender|Jinsia
History|Miaka iliyopita
Candidates|Watahiniwa
Reports|Ripoti
Listed|Walioorodheshwa
Graded|Waliopata matokeo
Girls|Wasichana
Boys|Wavulana
Pass rate %|Ufaulu %
Turning NECTA results into clear school insights|Matokeo ya NECTA kuwa taarifa wazi za shule
Choose an examination level, then find your school by its name or centre number. Get charts, subject and gender analysis, and reports in English or Kiswahili. Free, with no account.|Chagua ngazi ya mtihani, kisha tafuta shule kwa jina au namba ya kituo. Pata chati, uchambuzi wa masomo na jinsia, na ripoti kwa Kiingereza au Kiswahili. Ni bure, bila akaunti.
ShuleMetrics is a product of ZANDA GROUP.  \nData source: NECTA.  \nNot affiliated with NECTA.|ShuleMetrics ni huduma ya ZANDA GROUP.  \nChanzo cha takwimu: NECTA.  \nHaina uhusiano rasmi na NECTA.
**Contact us:** {}|**Wasiliana nasi:** {}
Choose a school or enter its centre number first.|Kwanza chagua shule au andika namba ya kituo.
Could not load results: {}|Imeshindikana kupata matokeo: {}
Overall results match NECTA's summary.|Matokeo ya jumla yanalingana na muhtasari wa NECTA.
Does not match NECTA: |Hailingani na NECTA:
Subject summary not found, so subjects were not checked.|Muhtasari wa masomo haukupatikana, hivyo masomo hayakuhakikiwa.
Overall summary not found, so it was not checked.|Muhtasari wa jumla haukupatikana, hivyo haukuhakikiwa.
Compare years|Linganisha miaka
Look at one subject|Angalia somo moja
Prepare reports|Andaa ripoti
Download Excel report|Pakua ripoti ya Excel
Download PDF report|Pakua ripoti ya PDF
Subject comparison needs both girls and boys.|Ulinganisho wa masomo unahitaji wasichana na wavulana.
This level has no points; see the General tab.|Ngazi hii haina pointi; angalia sehemu ya Jumla.
Overall results|Matokeo ya jumla
All subject grades|Alama za masomo yote
Candidates by overall result|Watahiniwa kwa daraja la jumla
Results from best to worst|Matokeo kutoka bora hadi dhaifu
Subject ranking by pass rate (%)|Mpangilio wa masomo kwa ufaulu (%)
Share of A and B grades (%)|Asilimia ya alama A na B
Grade mix in every subject (%)|Mgawanyo wa alama kwa kila somo (%)
Heatmap: % of candidates by subject and grade|Asilimia ya watahiniwa kwa somo na alama
Candidates by sex|Watahiniwa kwa jinsia
Overall results by sex (%)|Matokeo ya jumla kwa jinsia (%)
Pass rate by subject: girls and boys|Ufaulu wa masomo: wasichana na wavulana
A and B share: girls and boys|Alama A na B: wasichana na wavulana
Who leads? A and B gap, girls minus boys (points)|Nani anaongoza? Tofauti ya A na B (wasichana toa wavulana)
Result|Daraja
Percent|Asilimia
Grade|Alama
Count|Idadi
Group|Kundi
Ahead|Anayeongoza
subject|Somo
Subject|Somo
sex|Jinsia
Year|Mwaka
pass_pct|Ufaulu %
A_B_pct|A na B %
Girls %|Wasichana %
Boys %|Wavulana %
Gap|Tofauti
p value|Thamani ya p
Summary|Muhtasari
Findings|Matokeo muhimu
Finding|Jambo
Results|Madaraja
Gender results|Matokeo kijinsia
Gender subjects|Masomo kijinsia
School Examination Performance Report|Ripoti ya Ufaulu wa Mitihani ya Shule
1. Introduction|1. Utangulizi
2. Summary|2. Muhtasari
3. Overall performance|3. Ufaulu wa jumla
4. Subject performance|4. Ufaulu wa masomo
5. Gender analysis|5. Uchambuzi wa kijinsia
6. Conclusions and recommendations|6. Hitimisho na mapendekezo
This report presents the {} {} examination results of {}. It covers overall performance, performance in each subject and a comparison of girls and boys. The figures are calculated from results published by the National Examinations Council of Tanzania (NECTA).|Ripoti hii inaonyesha matokeo ya mtihani wa {} {} ya {}. Inahusu ufaulu wa jumla, ufaulu wa kila somo na ulinganisho wa wasichana na wavulana. Takwimu zimekokotolewa kutoka matokeo yaliyotolewa na Baraza la Mitihani la Tanzania (NECTA).
{} candidates were listed and {} received a result. The pass rate was {}%, where a pass means {}. The most common result was {} ({} candidates). The strongest subject was {} and the subject needing most attention was {}. NECTA performance measure: {}.|Watahiniwa {} waliorodheshwa na {} walipata matokeo. Ufaulu ulikuwa {}%, ambapo kufaulu ni {}. Daraja lililojitokeza zaidi ni {} (watahiniwa {}). Somo lililofanya vizuri zaidi ni {} na linalohitaji msisitizo zaidi ni {}. Kipimo cha NECTA: {}.
Figure {}: {}|Chati {}: {}
Table {}: {}|Jedwali {}: {}
Overall results and subject grades|Matokeo ya jumla na alama za masomo
The first chart shows candidates by overall result. The second shows all subject grades together. Green is the best and red the weakest.|Chati ya kwanza inaonyesha watahiniwa kwa daraja. Ya pili inaonyesha alama za masomo yote. Kijani ni bora na nyekundu ni dhaifu.
Result {} was the most common, and grade {} was the most frequent subject grade.|Daraja {} lilijitokeza zaidi, na alama {} ndiyo iliyopatikana mara nyingi zaidi.
This table gives the number and share of candidates in each result group.|Jedwali hili linaonyesha idadi na asilimia ya watahiniwa katika kila daraja.
Pass rate by subject|Ufaulu kwa somo
This chart ranks subjects from the highest to the lowest pass rate.|Chati hii inapanga masomo kutoka ufaulu wa juu hadi wa chini.
{} ranked first ({}%) and {} last ({}%).|{} liliongoza ({}%) na {} lilikuwa la mwisho ({}%).
Grade distribution by subject|Mgawanyo wa alama kwa somo
Each bar shows the share of candidates at each grade.|Kila mhimili unaonyesha asilimia ya watahiniwa kwa kila alama.
A larger green portion means stronger performance; a larger red portion shows where support is needed.|Sehemu kubwa ya kijani inaonyesha ufaulu mzuri; nyekundu kubwa inaonyesha panapohitaji msaada.
Top and lowest grades|Alama za juu na za chini
This chart compares the number of A, B and {} grades in each subject.|Chati hii inalinganisha idadi ya alama A, B na {} katika kila somo.
Subject results in detail|Matokeo ya masomo kwa kina
Grade counts, number of candidates (n), pass percentage and share of A and B grades.|Idadi ya alama, idadi ya watahiniwa (n), asilimia ya ufaulu na ya alama A na B.
Overall results of girls and boys|Matokeo ya jumla ya wasichana na wavulana
The school had {} girls and {} boys. The charts show the results within each group.|Shule ilikuwa na wasichana {} na wavulana {}. Chati zinaonyesha matokeo ya kila kundi.
Pass rate by subject and sex|Ufaulu kwa somo na jinsia
This chart compares the pass rates of girls and boys.|Chati hii inalinganisha ufaulu wa wasichana na wavulana.
A and B grades by sex|Alama A na B kwa jinsia
This chart compares the share of high grades.|Chati hii inalinganisha asilimia ya alama za juu.
Girls were ahead in: {}. Boys were ahead in: {}.|Wasichana waliongoza katika: {}. Wavulana waliongoza katika: {}.
Subject comparison|Ulinganisho wa masomo
Pass percentages, their gap in points and an adjusted p value. A value below 0.05 suggests the gap is unlikely to be chance; it does not explain the cause.|Asilimia za ufaulu, tofauti yake na thamani ya p iliyorekebishwa. Thamani chini ya 0.05 inaashiria tofauti si ya bahati tu; haielezi sababu.
Subjects could not be compared, because none was taken by both girls and boys.|Masomo hayakulinganishwa kwa sababu hakuna lililofanywa na wasichana na wavulana wote.
No girls candidates.|Hakuna watahiniwa wasichana.
No boys candidates.|Hakuna watahiniwa wavulana.
The school recorded a pass rate of {}%. {} was the strongest subject.|Shule ilipata ufaulu wa {}%. {} ndilo somo lililofanya vizuri zaidi.
• Give first attention to: {}.|• Yapeni kipaumbele: {}.
• Share teaching practice from {} with other subject teams.|• Walimu wa {} washirikishe mbinu zao kwa walimu wa masomo mengine.
• Review these results with subject teachers and set measurable targets for the next examination.|• Jadilini matokeo haya na walimu wa masomo na muweke malengo yanayopimika kwa mtihani ujao.
Prepared by ZANDA GROUP through ShuleMetrics.|Imeandaliwa na ZANDA GROUP kupitia ShuleMetrics.
Source: NECTA. Generated {}. ShuleMetrics is not affiliated with NECTA.|Chanzo: NECTA. Imetolewa {}. ShuleMetrics haina uhusiano rasmi na NECTA.
ShuleMetrics {} A ZANDA GROUP product|ShuleMetrics {} Huduma ya ZANDA GROUP
Page {}|Ukurasa {}
Most common overall result: {} ({} candidates, {}%).|Daraja la jumla lililojitokeza zaidi: {} (watahiniwa {}, {}%).
Most common subject grade: {} ({} grades, {}% of all).|Alama ya somo iliyojitokeza zaidi: {} (mara {}, {}% ya zote).
Most {} grades: {} ({} of {}, {}%).|Alama {} nyingi zaidi: {} ({} kati ya {}, {}%).
Most {} grades: {} ({}).|Alama {} nyingi zaidi: {} ({}).
Best subject for girls: {} (pass {}%, A and B {}%).|Somo bora kwa wasichana: {} (ufaulu {}%, A na B {}%).
Best subject for boys: {} (pass {}%, A and B {}%).|Somo bora kwa wavulana: {} (ufaulu {}%, A na B {}%).
Best subject: {} (pass {}%, A and B {}%).|Somo bora: {} (ufaulu {}%, A na B {}%).
Weakest subject: {} (pass {}%, A and B {}%).|Somo dhaifu: {} (ufaulu {}%, A na B {}%).
Girls have a higher share of A and B in: {}.|Wasichana wana asilimia kubwa ya A na B katika: {}.
Boys have a higher share of A and B in: {}.|Wavulana wana asilimia kubwa ya A na B katika: {}.
Gender comparison is not possible: subjects were not taken by both girls and boys.|Ulinganisho wa kijinsia hauwezekani: masomo hayakufanywa na wasichana na wavulana wote.
no subject|hakuna somo
{}: overall results|{}: matokeo ya jumla
{}: grades|{}: alama
Number of {} grades by subject|Idadi ya alama {} kwa somo
{}: {} ({}%)|{}: {} ({}%)"""

EXACT, PATTERNS = {}, []
for line in PAIRS.split("\n"):
    en, sw = (x.replace("\\n", "\n") for x in line.split("|"))
    if "{}" in en:
        PATTERNS.append((re.compile(re.escape(en).replace(r"\{\}", "(.*?)"), re.S), sw))
    else:
        EXACT[en.strip()] = sw

def tr(text):
    if LANG.get() != "sw" or not isinstance(text, str):
        return text
    if text.strip() in EXACT:
        return EXACT[text.strip()]
    for pattern, sw in PATTERNS:
        hit = pattern.fullmatch(text)
        if hit:
            return sw.format(*(tr(g) for g in hit.groups()))
    return text

def trdf(df):
    if LANG.get() != "sw":
        return df
    return df.rename(columns=tr).apply(lambda col: col.map(tr) if col.dtype == object else col)

def trfig(fig):
    if LANG.get() != "sw":
        return fig
    lay = fig.layout
    for item in (lay.title, lay.xaxis.title, lay.yaxis.title, lay.legend.title):
        if item.text:
            item.text = tr(item.text)
    for trace in fig.data:
        if trace.name:
            trace.name = tr(trace.name)
        for key in ("x", "y", "labels"):
            values = getattr(trace, key, None)
            if values is not None:
                setattr(trace, key, [tr(v) for v in values])
    return fig
