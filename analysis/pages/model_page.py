"""Tab 1 of the report: « Le monde et ses règles ».

Describes the starting situation, a character (genome of 16 genes), a life, a day, the influence
diagram, the equations (MODEL.md Part A, A1-A14), the founding decisions (D-002 ... D-013), what the
simulation has shown so far (findings F-001 ... F-006) and the demographic waves (Leslie analysis).
Values are read from the run's own config.yaml, so the page always matches the run; keys missing in
an old run fall back to config/default.yaml and the page says which mechanisms the run did not have.
Returns an HTML fragment (the report provides the CSS classes .eq .note .grid2 table.data).
"""
from __future__ import annotations

import base64
import io
import sys
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from load import Run  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

DEFAULT_CFG = Path(__file__).resolve().parents[2] / "config" / "default.yaml"
GITHUB_FINDINGS = "https://github.com/LucRobey/life_simulation/blob/main/findings/"


def _fmt(v):
    if isinstance(v, bool):
        return "oui" if v else "non"
    if isinstance(v, float):
        return f"{v:g}".replace(".", ",")
    return str(v)


def _img(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    return f'<img src="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}" style="max-width:100%">'


# --------------------------------------------------------------------------- influence diagram
def _sub(base: str, s: str) -> str:
    return f'{base}<tspan baseline-shift="sub" font-size="75%">{s}</tspan>'


def _box(x, y, cls, title, lines=(), w=180, h=80) -> str:
    out = [f'<g class="{cls}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></g>',
           f'<text x="{x + 10}" y="{y + 22}" font-weight="600">{title}</text>']
    for i, t in enumerate(lines):
        out.append(f'<text x="{x + 10}" y="{y + 41 + 16 * i}" class="s">{t}</text>')
    return "\n".join(out)


def _diagram() -> str:
    # grid: columns A..E (x), rows 0..4 (y); boxes 180 x 80, gaps of 50 used as arrow channels
    A, B, C, D, E = 20, 250, 480, 710, 940
    r0, r1, r2, r3, r4 = 0, 130, 260, 390, 520
    kS, kE = _sub("κ", "S"), _sub("κ", "E")
    p0 = _sub("p", "0")
    boxes = [
        # row 0: education chain
        _box(B, r0, "d", "ÉCOLE (les parents)", ["décident à 15 puis 18 ans",
                                                 "frais contre salaire futur",
                                                 f"proba σ(ΔU{_sub('', 'E')} / s)"]),
        _box(C, r0, "h", "Réussite de l'année", [f"hasard : σ((I − I{_sub('', 'th')}) / s)",
                                                 "échec = fin des études"]),
        _box(D, r0, "n", "Diplôme E = 0, 1, 2", [f"+{kE}·E au salaire, à vie",
                                                 "+ avance de compétence"]),
        # row 1: work and money
        _box(B, r1, "d", "EFFORT e", ["décision chaque jour",
                                      "λ·salaire + compétence",
                                      "+ joie − fatigue"]),
        _box(C, r1, "n", "Compétence S", ["monte si l'on force,", "baisse sinon"]),
        _box(D, r1, "n", "Salaire w", [f"w{_sub('', '0')}·(1 + {kS}·S + {kE}·E)",
                                       "× (0,5 + 0,5e)"]),
        _box(E, r1, "n", "Argent du ménage", ["argent m + objets K",
                                              "salaires, pension indexée,",
                                              "héritages, cadeaux"]),
        # row 2
        _box(B, r2, "n", "Fatigue F", ["F* = k·(e + t)", "t = part des soins",
                                       "F* &lt; 1 : limite l'effort"]),
        _box(D, r2, "n", "Prix de la nourriture",
             [f"p = {p0}·(N / N{_sub('', 'ref')})<tspan baseline-shift='super' font-size='75%'>η</tspan>",
              "monte avec la population"]),
        _box(E, r2, "d", "DÉPENSES", ["décision chaque jour",
                                      "nourriture, objets, épargne",
                                      "arbitrées par λ"]),
        # row 3
        _box(B, r3, "d", "CHOIX DU COUPLE", ["attirance (gènes β)",
                                             "+ « chimie » (hasard)",
                                             "il faut le oui des deux"]),
        _box(C, r3, "d", "PARTAGE DES SOINS", [f"c{_sub('', '0')} par enfant de &lt; 13 ans",
                                               "réparti entre les parents",
                                               "au moindre coût"]),
        _box(D, r3, "n", "Population N", ["+ naissances − décès"]),
        _box(E, r3, "o", "BONHEUR H", ["faim, repos, confort,", "sécurité, famille"]),
        # row 4: family
        _box(B, r4, "d", "NAISSANCE (le couple)", ["joie (δ) − nourriture − soins",
                                                   "en valeur actuelle",
                                                   f"proba σ(ΔU / s{_sub('', 'b')})"]),
        _box(C, r4, "n", "Enfants du ménage", ["bouches à nourrir,", "à garder, à instruire"]),
        _box(D, r4, "h", "Décès", ["hasard : Gompertz",
                                   f"+ famine si h ≥ h{_sub('', 'starve')}"]),
        _box(E, r4, "n", "Héritage et cadeau", ["cadeau au départ : α × part",
                                                "héritage au dernier décès",
                                                "→ argent des enfants"]),
    ]
    genes = [
        (22, "ADN : 16 gènes", 'font-weight="600"'),
        (44, "Caractère, trait = σ(gène)", 'class="t"'),
        (62, "I intelligence", ""), (78, "D discipline", ""), (94, "A ambition", ""),
        (110, "P patience", ""), (126, "G goût du travail", ""),
        (142, "W, C : dormants", 'class="s"'),
        (172, "Amour, gènes bruts", 'class="t"'),
        (190, "β âge", ""), (206, "β écart d'âge", ""), (222, "β richesse", ""),
        (238, "β salaire", ""), (254, "β bonheur", ""), (270, "β ressemblance", ""),
        (286, "θ exigence", ""),
        (314, "Famille, trait = σ(gène)", 'class="t"'),
        (332, "δ désir d'enfant", ""), (348, "α altruisme", ""),
        (380, "chaque gène est copié", 'class="s"'),
        (396, "du père ou de la mère", 'class="s"'),
        (412, "(+ mutation rare)", 'class="s"'),
    ]
    gtxt = "\n".join(f'<text x="{A + 10}" y="{y}" {a}>{t}</text>' for y, t, a in genes)
    arrows = [
        # genes -> decisions (with the genes that matter as small labels)
        ("a", "M200,40 L248,40"), ("a", "M200,170 L248,170"), ("a", "M200,430 L248,430"),
        ("a", "M200,462 L248,540"),
        # education chain
        ("a", "M430,40 L478,40"), ("a", "M660,40 L708,40"), ("a", "M800,80 L800,128"),
        ("a", "M1060,130 L1060,-25 L340,-25 L340,-2"),           # parents' money -> tuition
        # work and money
        ("a", "M430,170 L478,170"), ("a", "M660,170 L708,170"),
        ("a", "M400,130 L400,105 L760,105 L760,128"),            # effort -> wage
        ("a", "M890,170 L938,170"), ("a", "M1030,210 L1030,258"),
        ("a2", "M300,213 L300,257"),                             # effort <-> fatigue
        ("av", "M960,258 L960,245 L400,245 L400,212"),           # lambda feedback
        ("a", "M890,300 L938,300"), ("a", "M1030,340 L1030,388"),
        ("a", "M800,390 L800,342"),                              # population -> price
        ("a", "M500,390 L433,342"),                              # care -> fatigue
        # family
        ("a", "M340,470 L340,518"), ("a", "M430,560 L478,560"), ("a", "M570,520 L570,472"),
        ("a", "M660,530 L720,472"), ("a", "M800,520 L800,472"),
        ("a", "M890,560 L938,560"),
        ("a", "M1120,560 L1145,560 L1145,170 L1122,170"),        # inheritance -> money
        ("av", "M570,600 L570,625 L110,625 L110,472"),           # selection -> genes
    ]
    paths = "\n".join(f'<path class="{c}" d="{d}"/>' for c, d in arrows)
    labels = f"""
<text x="221" y="33" class="l">α</text>
<text x="203" y="162" class="l">I D P G</text>
<text x="209" y="422" class="l">β, θ</text>
<text x="203" y="533" class="l">δ, P</text>
<text x="470" y="-32" class="s">frais de scolarité, payés avec l'argent des parents (pas de crédit)</text>
<text x="470" y="236" fill="#5b4fd6" font-size="11px">λ élevé (ménage serré) → on travaille plus</text>
<text x="667" y="502" class="s">+</text><text x="808" y="502" class="s">−</text>
<text x="125" y="645" fill="#5b4fd6" font-size="11px">sélection : les gènes de ceux qui ont le plus d'enfants se répandent</text>
"""
    legend = """
<g class="d"><rect x="20" y="668" width="18" height="14"/></g><text x="44" y="680">décision (calculée)</text>
<g class="h"><rect x="200" y="668" width="18" height="14"/></g><text x="224" y="680">hasard</text>
<g class="o"><rect x="300" y="668" width="18" height="14"/></g><text x="324" y="680">ce qu'on mesure</text>
<g class="n"><rect x="460" y="668" width="18" height="14"/></g><text x="484" y="680">état</text>
<path class="av" d="M545,675 L585,675"/><text x="593" y="680">rétroaction</text>
"""
    return f"""
<svg viewBox="0 0 1160 745" width="100%" role="img" aria-label="Qui influence quoi dans la simulation"
     style="font-family:system-ui,sans-serif;font-size:13px;max-width:1160px">
  <defs>
    <marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0,0 L10,5 L0,10 z" fill="#666"/></marker>
    <marker id="arv" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0,0 L10,5 L0,10 z" fill="#5b4fd6"/></marker>
  </defs>
  <style>
    .n rect{{fill:#f5f5f8;stroke:#888;stroke-width:1.2;rx:8}}
    .d rect{{fill:#eeecfd;stroke:#5b4fd6;stroke-width:2;rx:8}}
    .h rect{{fill:#fff4e8;stroke:#d9822b;stroke-width:1.6;stroke-dasharray:5 3;rx:8}}
    .o rect{{fill:#e9f6ee;stroke:#2f9e5b;stroke-width:2;rx:8}}
    text{{fill:#222}} .s{{fill:#666;font-size:11px}} .t{{fill:#444;font-size:11px;font-weight:600}}
    .l{{fill:#5b4fd6;font-size:10px;font-weight:600}}
    .a{{stroke:#666;stroke-width:1.4;fill:none;marker-end:url(#ar)}}
    .a2{{stroke:#666;stroke-width:1.4;fill:none;marker-end:url(#ar);marker-start:url(#ar)}}
    .av{{stroke:#5b4fd6;stroke-width:1.6;fill:none;stroke-dasharray:6 4;marker-end:url(#arv)}}
  </style>
  <g transform="translate(0,50)">
  <g class="n"><rect x="{A}" y="0" width="180" height="470"/></g>
  {gtxt}
  {"".join(boxes)}
  {paths}
  {labels}
  {legend}
  </g>
</svg>
"""


DIAGRAM = _diagram()


# --------------------------------------------------------------------------- Leslie (section 8)
def demography_section(run_path: str, n0=1000) -> str:
    try:
        from leslie import leslie, observed_period
        r = Run(run_path)
        L = leslie(r, 30)
        O = observed_period(r)
    except Exception as exc:  # pragma: no cover
        return f'<p class="note">Analyse de Leslie indisponible : {exc}</p>'
    d = r.daily
    yrs = np.floor(d["year"]).astype(int)
    births = np.bincount(yrs, weights=d["births"])[:-1]
    fig, ax = plt.subplots(figsize=(9, 3.2))
    ax.bar(np.arange(births.size), births, color="#9a93e6", width=1.0)
    ax.set_xlabel("année")
    ax.set_ylabel("naissances par an")
    ax.set_title(f"Naissances par an : les vagues reviennent tous les ~{L['period_years']:.0f} ans et s'atténuent",
                 loc="left", fontweight="bold", fontsize=11)
    first_peak = int(np.argmax(births[:30]))
    for k in range(6):
        x = first_peak + k * L["period_years"]
        if x < births.size:
            ax.axvline(x, color="#d9822b", ls="--", lw=1)
    ax.spines[["top", "right"]].set_visible(False)
    return f"""
<p>Beaucoup de courbes du tableau de bord ondulent. Ce n'est <b>pas</b> un défaut d'équilibrage : c'est
un phénomène démographique réel, et on peut le <b>prédire</b>.</p>
<p>Les {n0} fondateurs ont tous entre 18 et 40 ans au départ. Ils ont leurs enfants à peu près en même temps
(un baby-boom). Ces enfants ont à leur tour leurs enfants une génération plus tard, et ainsi de suite :
le boom revient en écho à chaque génération, de plus en plus étalé.</p>
<div class="eq">n(t+1) = L · n(t)   avec   L[0,a] = f<sub>a</sub>·s<sub>0</sub>   et   L[a+1,a] = s<sub>a</sub></div>
<p>n(t) = nombre de femmes de chaque âge, f<sub>a</sub> = filles nées par femme d'âge a et par an (mesuré dans la
simulation), s<sub>a</sub> = probabilité de survivre un an (loi de Gompertz). C'est la <b>matrice de Leslie</b>.
Sa plus grande valeur propre λ<sub>1</sub> donne la croissance ; la suivante, complexe, λ<sub>2</sub> = |λ<sub>2</sub>|·e<sup>iθ</sup>,
donne des vagues de période 2π/θ qui diminuent d'un facteur |λ<sub>2</sub>|/λ<sub>1</sub> chaque année.
(Ce λ-là n'a rien à voir avec le prix fictif de l'argent : c'est une valeur propre.)</p>
<table class="data"><tr><th></th><th>Prédit par la matrice</th><th>Observé dans la simulation</th></tr>
<tr><td>Période des vagues</td><td><b>{L['period_years']:.1f} ans</b></td><td><b>{O['observed_period_years']} ans</b></td></tr>
<tr><td>Les vagues diminuent de moitié en</td><td>{L['half_life_years']:.0f} ans</td><td>visible : chaque vague est plus petite</td></tr>
<tr><td>Croissance de la population</td><td>{L['growth_pct_per_year']:+.2f} % par an</td><td>—</td></tr>
<tr><td>Enfants par femme (indice de fécondité)</td><td>{L['TFR']:.2f}</td><td>—</td></tr>
<tr><td>Âge moyen des mères à la naissance</td><td>{L['mean_age_at_birth']:.1f} ans</td><td>—</td></tr></table>
{_img(fig)}
<p class="note">Pourquoi l'effort et le bonheur ondulent aussi : quand beaucoup de ménages ont de jeunes enfants,
il y a plus de bouches à nourrir avec les mêmes salaires, et plus de soins à donner. Le prix fictif de l'argent λ
monte, la fatigue des parents aussi : les gens travaillent autrement et sont un peu moins heureux. Les ondulations
de l'effort sont la conséquence des vagues de naissances. Pour les supprimer, on pourrait faire partir les
fondateurs de la pyramide des âges stable (le vecteur propre de la matrice de Leslie).</p>"""


# --------------------------------------------------------------------------- findings (section 9)
FINDINGS = [
    ("F-001", "F-001-first-runs-v1.md", "Premiers pas (v1)",
     "Les pauvres travaillent plus (λ élevé), la loi d'Engel apparaît (la nourriture pèse 61 % des dépenses "
     "quand le travail paie peu, 43 % quand il paie bien), mais la richesse ne se transmet presque pas "
     "des parents aux enfants (corrélation des rangs ≈ 0,03)."),
    ("F-002", "F-002-genome-baseline.md", "Le génome, expérience témoin",
     "Avec l'ADN mendélien mais sans choix lié aux gènes, aucun gène n'est sélectionné : pure dérive au hasard, "
     "exactement comme la théorie le prédit."),
    ("F-003", "F-003-malthus.md", "La limite de Malthus",
     "Le prix qui monte provoque des famines, mais pas d'équilibre : rien ne relance les naissances quand la "
     "nourriture est bon marché (régulation à sens unique). Avec des naissances liées à l'épargne, la population "
     "se stabilise : petite, riche et heureuse."),
    ("F-004", "F-004-love-market.md", "Le marché amoureux",
     "L'attirance pour les partenaires jeunes est fortement sélectionnée (Z ≈ −10, surtout via les hommes) ; "
     "le goût pour la richesse et le bonheur est sélectionné <i>contre</i> (ils signalent l'âge)."),
    ("F-005", "F-005-family-altruism.md", "Enfants décidés et altruisme",
     "Le désir d'enfant est sélectionné (Z ≈ +13) et ramène le piège malthusien (famines) ; l'altruisme envers "
     "les enfants est sélectionné <i>contre</i> (règle de Hamilton) ; toujours pas d'homogamie."),
    ("F-006", "F-006-education.md", "L'éducation achetée par les parents",
     "Les enfants riches sont 2,4 fois plus instruits et environ la moitié des talents pauvres sont gâchés ; "
     "mais toujours pas de dynasties, car la richesse ne rapporte rien (pas d'intérêts, pas de terre). "
     "Piste suivante : la terre."),
]


def findings_section() -> str:
    rows = "\n".join(
        f'<tr><td><a href="{GITHUB_FINDINGS}{f}">{k}</a></td><td><b>{t}</b><br>{s}</td></tr>'
        for k, f, t, s in FINDINGS)
    return f"""
<p>Chaque expérience suit la même méthode : <b>prédiction écrite avant de lancer la simulation</b>, puis ce qui
s'est passé, puis pourquoi (les maths). Résumé en une ou deux lignes ; le détail est dans chaque fichier.</p>
<table class="data"><tr><th>#</th><th>Ce qu'on a appris</th></tr>
{rows}
</table>
<p class="note"><b>Fil rouge :</b> à chaque étape on ajoute un mécanisme qui <i>pourrait</i> faire apparaître des
lignées riches et des couples assortis (« on se marie dans son milieu »), et on regarde si ça émerge.
Jusqu'ici, non : la richesse se dépense en une génération. Lire un Z : |Z| &gt; 3 = sélection réelle,
|Z| &lt; 2 = compatible avec le hasard.</p>"""


# --------------------------------------------------------------------------- the page
def render(run_path: str) -> str:
    cfg = yaml.safe_load(open(Path(run_path) / "config.yaml", encoding="utf-8")) or {}
    try:
        dflt = yaml.safe_load(open(DEFAULT_CFG, encoding="utf-8")) or {}
    except OSError:
        dflt = {}
    # parameters of the current model that this (older) run does not have
    missing = {f"{sec}.{k}" for sec, d in dflt.items() if isinstance(d, dict)
               for k in d if k not in (cfg.get(sec) or {})}

    def raw(sec, k, default=None):
        if k in (cfg.get(sec) or {}):
            return cfg[sec][k]
        return (dflt.get(sec) or {}).get(k, default)

    def c(sec, k):
        return _fmt(raw(sec, k, "?"))

    def run_has(sec, k, old):
        """Value in the run itself; `old` = what the model did before the key existed."""
        return (cfg.get(sec) or {}).get(k, old)

    # mechanisms switched on in this run (an absent key = the run predates the mechanism)
    eta_run = float(run_has("malthus", "eta", 0.0))
    love_market = run_has("love", "mode", "random") == "market"
    births_decided = run_has("family", "birth_mode", "random") == "decision"
    care_on = "care" in cfg and births_decided
    alt_on = bool(run_has("altruism", "enabled", False))
    edu_on = bool(run_has("education", "enabled", False))
    indexed = bool(run_has("economy", "pension_indexed", False))
    yes = "<b>oui</b>"
    status = [
        ("Prix de la nourriture qui monte avec la population (A10, D-010)",
         f"{yes} (η = {_fmt(eta_run)})" if eta_run > 0 else "non : prix fixe"),
        ("Marché amoureux avec gènes de préférence (A11, D-012)",
         yes if love_market else "non : couples formés au hasard"),
        ("Naissances décidées par le couple (A12)", yes if births_decided else "non : naissances au hasard"),
        ("Soins aux enfants et fatigue (A12)", yes if care_on else "non"),
        ("Altruisme α : sacrifice, cadeau, héritage (A13)", yes if alt_on else "non"),
        ("Éducation achetée par les parents (A14)", yes if edu_on else "non"),
        ("Pension indexée sur le prix de la nourriture (D-013)", yes if indexed else "non : fixe en pièces"),
    ]
    status_rows = "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in status)

    phi = float(raw("economy", "Phi", 2.0))
    p0 = float(raw("prices", "p_food", 1.0))
    w0 = phi * p0
    kS = float(raw("economy", "kappa_S", 1.0))
    kE = float(raw("education", "kappa_E", 0.0)) if edu_on else 0.0
    w_lo, w_hi = 0.5 * w0, w0 * (1 + kS + 2 * kE)
    dK = float(raw("needs", "delta_K", 0.002))
    pen_days = float(raw("economy", "pension", 0.6)) * phi
    n0 = raw("sim", "n0", 1000)

    price_note = "" if eta_run > 0 else " (dans ce run : η = 0, le prix reste fixe)"
    pension_note = ("La pension des retraités, elle, suit le prix (D-013)." if indexed else
                    "Dans ce run, la pension est fixe en pièces (avant D-013).")
    old_note = ""
    if missing:
        old_note = (f'<p class="note"><b>Run d\'une version plus ancienne du modèle.</b> Son fichier config.yaml ne '
                    f'contient pas {len(missing)} paramètres du modèle actuel. Les mécanismes marqués « non » '
                    f'ci-dessus n\'y existaient pas (ou y étaient éteints) ; quand un paramètre manque, la page cite '
                    f'la valeur de <code>config/default.yaml</code>. Le reste de la page décrit le modèle actuel.</p>')

    sec_depart = f"""
<h2 id="m-depart">1. La situation de départ</h2>
<p>Au jour 0, <b>{c('sim', 'n0')} fondateurs</b> arrivent sur une « île » vide. Ils sont tous <b>égaux</b> :
même argent ({c('economy', 'm0')} pièces, soit {c('economy', 'm0')} jours de nourriture), même compétence
(S = {c('skill', 'S0')}), aucun diplôme, célibataires, sans enfant, chacun dans son propre ménage, âgés de 18 à 40 ans
(au hasard). Seuls leurs <b>gènes</b> diffèrent, tirés au hasard (section 2). Toute inégalité qu'on observe ensuite
est donc <b>produite</b> par les règles, pas mise au départ.</p>
<p class="note">Choix fondateur (décision D-002) : il n'y a <b>pas d'agriculteurs</b>. Tout emploi est payé en argent par
« l'extérieur », et la nourriture s'achète à un prix qui <b>monte avec la population</b> (limite malthusienne,
décision D-010) : p<sub>food</sub> = {c('prices', 'p_food')} × (N / {c('malthus', 'N_ref')})<sup>{c('malthus', 'eta')}</sup>
pièce par jour de nourriture{price_note}. Les salaires, eux, restent ancrés au prix de base : plus on est nombreux, plus chacun
est pauvre en nourriture. {pension_note} Le paramètre clé est
<b>Φ = {_fmt(phi)}</b> : un jour de travail à plein effort, sans compétence ni diplôme, rapporte Φ jours de
nourriture au prix de base.</p>
<h3>Les mécanismes présents dans ce run</h3>
<table class="data"><tr><th>Mécanisme (MODEL.md, décision)</th><th>Dans ce run</th></tr>{status_rows}</table>
{old_note}"""

    sec_perso = f"""
<h2 id="m-perso">2. Un personnage</h2>
<h3>Son ADN : 16 gènes</h3>
<p>Chaque personne porte <b>16 gènes</b>, des nombres réels. Pour les 7 traits de caractère et les 2 gènes de famille,
le trait visible est la sigmoïde du gène, σ(g) = 1/(1 + e<sup>−g</sup>), un nombre entre 0 et 1 (g = 0 donne 0,5).
Les 7 gènes d'amour sont utilisés <b>bruts</b>, centrés sur 0 : ce sont des poids, positifs (« j'aime »), négatifs
(« je fuis ») ou nuls (« ça m'est égal »). Au départ, gènes de caractère ~ N(0, {c('genetics', 'sigma_founder')}²), gènes de famille
δ ~ N({c('genetics', 'g0_delta')}, {c('genetics', 'sigma_founder')}²) et α ~ N({c('genetics', 'g0_alpha')}, {c('genetics', 'sigma_founder')}²),
gènes d'amour ~ N(0, {c('genetics', 'sigma_pref')}²), exigence θ ~ N({c('genetics', 'theta0')}, {c('genetics', 'sigma_pref')}²) :
<b>en moyenne, au départ, personne ne se soucie de rien</b> chez un partenaire. C'est l'évolution qui décidera
(décision D-009 : « on code la perception, pas l'opinion »).</p>
<table class="data"><tr><th>Gène</th><th>Forme</th><th>Ce qu'il change</th></tr>
<tr><td>I intelligence</td><td>σ(g)</td><td>vitesse d'apprentissage L = L₀·(0,5 + I) ; chance de réussir une année d'études</td></tr>
<tr><td>D discipline</td><td>σ(g)</td><td>coût de l'effort k = k₀·(1,5 − D) — peu discipliné = se fatigue vite</td></tr>
<tr><td>A ambition</td><td>σ(g)</td><td>poids du confort w<sub>c</sub> = w<sub>c0</sub>·(0,5 + A), et vitesse à laquelle on s'habitue à ce qu'on a</td></tr>
<tr><td>P patience</td><td>σ(g)</td><td>γ = γ<sub>min</sub> + (γ<sub>max</sub> − γ<sub>min</sub>)·P : combien compte le futur (compétence, objets, épargne, enfants, études)</td></tr>
<tr><td>G goût du travail</td><td>σ(g)</td><td>joie de travailler : le bonheur est multiplié par (1 + j·e), j = j₀·G</td></tr>
<tr><td>W chaleur, C contentement</td><td>σ(g)</td><td>hérités mais <i>dormants</i> : servent de gènes témoins (ils ne devraient que dériver)</td></tr>
<tr><td>β<sub>âge</sub></td><td>brut</td><td>attirance pour l'âge du candidat (négatif = préfère les jeunes)</td></tr>
<tr><td>β<sub>écart</sub></td><td>brut</td><td>attirance pour l'écart d'âge avec soi (négatif = préfère quelqu'un de son âge)</td></tr>
<tr><td>β<sub>richesse</sub></td><td>brut</td><td>attirance pour la richesse du ménage du candidat (argent + objets)</td></tr>
<tr><td>β<sub>salaire</sub></td><td>brut</td><td>attirance pour le salaire du candidat</td></tr>
<tr><td>β<sub>bonheur</sub></td><td>brut</td><td>attirance pour le bonheur du candidat</td></tr>
<tr><td>β<sub>ressemblance</sub></td><td>brut</td><td>attirance pour un caractère semblable au sien</td></tr>
<tr><td>θ exigence</td><td>brut</td><td>seuil d'attirance au-dessous duquel on dit non</td></tr>
<tr><td>δ désir d'enfant</td><td>σ(g)</td><td>poids du besoin de famille w<sub>fam</sub> = w<sub>f0</sub>·δ : la joie d'avoir des enfants</td></tr>
<tr><td>α altruisme</td><td>σ(g)</td><td>combien comptent ses enfants : nourriture partagée, cadeau au départ, épargne pour l'héritage, valeur des études</td></tr>
</table>
<h3>Son état, jour après jour</h3>
<table class="data"><tr><th>Variable</th><th>Sens</th><th>Valeurs</th></tr>
<tr><td>âge, sexe</td><td>le sexe sert à former des couples et à savoir qui porte les enfants</td><td></td></tr>
<tr><td>faim h</td><td>0 = rassasié, 1 = affamé ; monte de {c('needs', 'r_h')} par jour ; au-delà de 1 = jours de nourriture manqués</td><td>[0, {c('needs', 'h_max')}]</td></tr>
<tr><td>fatigue F</td><td>monte quand on travaille fort ou qu'on garde des enfants, redescend au repos</td><td>[0, 1]</td></tr>
<tr><td>compétence S</td><td>augmente le salaire ; s'apprend en travaillant, se perd sinon</td><td>[0, 1]</td></tr>
<tr><td>charge de soins t</td><td>part des soins aux enfants de moins de {c('care', 'a_care')} ans portée aujourd'hui</td><td>≥ 0</td></tr>
<tr><td>niveau d'études E</td><td>diplôme obtenu : 0 aucun, 1 secondaire, 2 supérieur ; et le niveau en cours si élève</td><td>0, 1, 2</td></tr>
<tr><td>vit chez ses parents</td><td>oui jusqu'à la fin des études (18 ou 22 ans) ; ensuite son propre ménage</td><td>oui / non</td></tr>
<tr><td>ménage</td><td>partage l'argent m, les objets de confort K, une « habitude de confort » a, et un prix fictif de l'argent λ</td><td></td></tr>
</table>
<p><b>Hommes et femmes :</b> le modèle ne code <b>aucune</b> différence de salaire, de santé, de caractère ou de bonheur.
Deux seules asymétries : il faut un homme et une femme pour former un couple, et les naissances dépendent de l'âge de
la femme (20–42 ans). Qui garde les enfants n'est pas écrit : c'est le partage qui coûte le moins au couple. (En v1,
avant ces mécanismes, on avait vérifié : même bonheur, même salaire, même épargne pour les deux sexes.)</p>"""

    sec_vie = f"""
<h2 id="m-vie">3. Une vie</h2>
<table class="data"><tr><th>Âge</th><th>Ce qui se passe</th><th>Décidé ou hasard ?</th></tr>
<tr><td>0–14</td><td>enfant dans le ménage des parents : mange (nourriture payée par les parents ; si l'argent manque et
que les parents sont peu altruistes, les enfants ont faim les premiers) ; jusqu'à {c('care', 'a_care')} ans, demande
{c('care', 'c0')} unité d'effort de soins par jour</td><td>—</td></tr>
<tr><td>15</td><td>les <b>parents</b> décident de l'inscrire au secondaire ({c('education', 'T1')} ans, {c('education', 'c1')} pièce par jour) ;
chaque année l'élève réussit avec la probabilité σ((I − {c('education', 'I_th')}) / {c('education', 's_pass')}) ; un échec, ou des
parents qui ne peuvent plus payer, arrêtent les études</td><td><b>décision</b> des parents, réussite au hasard</td></tr>
<tr><td>18</td><td>si le secondaire est réussi, les parents décident des études supérieures ({c('education', 'T2')} ans,
{c('education', 'c2')} pièce par jour) ; l'étudiant reste au foyer, ne travaille pas, ne cherche pas de partenaire</td>
<td><b>décision</b> des parents, réussite au hasard</td></tr>
<tr><td>18 ou 22<br>(fin des études)</td><td>quitte le foyer avec un <b>cadeau</b> : α × sa part de l'argent du ménage et
α × sa part des objets (α = altruisme moyen des parents) ; crée son ménage, commence à travailler avec
S = {c('skill', 'S0')} + {c('education', 's_E')}·E</td><td>règle fixe (montant fixé par les gènes α)</td></tr>
<tr><td>chaque jour 18–{c('life', 'R')}</td><td>choisit son <b>effort</b> ; le ménage choisit ses <b>dépenses</b></td><td><b>décision</b></td></tr>
<tr><td>dès 18 ans,<br>sans limite d'âge</td><td><b>marché amoureux</b> : en moyenne {c('love', 'p_search')} recherche par an, on rencontre
{c('love', 'n_meet')} célibataires de l'autre sexe ; un couple se forme si chacun trouve l'autre assez attirant
(au-dessus de son exigence θ) ; les deux ménages fusionnent ; pas de séparation</td>
<td><b>décision</b> des deux (rencontres et « chimie » au hasard)</td></tr>
<tr><td>femme 20–42 en couple</td><td><b>naissance décidée</b> par le couple : probabilité {c('family', 'p_max')} × σ(ΔU / {c('family', 's_b')})
par an, où ΔU compare la joie d'un enfant de plus au coût de le nourrir et de le garder (section 6)</td>
<td><b>décision</b> (probabilité douce : un peu de hasard)</td></tr>
<tr><td>parents d'enfants &lt; {c('care', 'a_care')} ans</td><td>se <b>partagent les soins</b> chaque jour ; les soins fatiguent
et laissent moins de place au travail payé</td><td><b>décision</b> du couple</td></tr>
<tr><td>{c('life', 'R')}</td><td>retraite : pension de {c('economy', 'pension')} × Φ × prix de la nourriture du jour
(indexée : toujours {_fmt(pen_days)} jours de nourriture)</td><td>règle fixe</td></tr>
<tr><td>tout âge</td><td>mort : risque qui double tous les ~8 ans (Gompertz), + risque de famine si h ≥ {c('needs', 'h_starve')} après le repas</td><td>hasard</td></tr>
<tr><td>décès du dernier adulte</td><td>héritage partagé à parts égales entre les enfants vivants (argent et objets) ; les enfants mineurs vont
chez un frère/sœur adulte ou une famille d'accueil. Avant, les parents altruistes épargnent davantage en vieillissant
(motif d'héritage)</td><td>règle fixe (épargne : décision)</td></tr>
</table>
<p class="note"><b>Important pour lire une vie :</b> en v1, les gens ne décidaient que de leur effort et de leurs dépenses ;
tout le reste était du hasard. Aujourd'hui ils <b>décident aussi</b> avec qui vivre, quand avoir un enfant, s'ils
paient des études à leurs enfants et qui garde les petits. Le hasard reste présent, mais à sa place : qui l'on
rencontre et la « chimie » d'une rencontre, la probabilité douce σ(ΔU/s) (un fort désir rend une naissance très
probable, pas certaine), la réussite scolaire, les mutations, et surtout <b>la mort</b>, qui reste purement due au
hasard. Donc à « pourquoi ont-ils un enfant à ce moment-là ? », on peut maintenant répondre : « parce que ΔU était
positif (désir, moyens, peu de petits à garder) — et un peu de chance ».</p>"""

    sec_jour = f"""
<h2 id="m-jour">4. Une journée (dans cet ordre)</h2>
<ol>
<li><b>Marché :</b> le prix du jour de la nourriture se fixe d'après la population, p<sub>food</sub> = p₀·(N/N<sub>ref</sub>)<sup>η</sup>.</li>
<li><b>Besoins :</b> la faim monte de {c('needs', 'r_h')} (au-delà de 1 : un déficit qui s'accumule) ; les objets s'usent ({c('needs', 'delta_K')} par jour).</li>
<li><b>Soins :</b> chaque ménage calcule la charge de ses enfants de moins de {c('care', 'a_care')} ans et la partage entre les adultes.</li>
<li><b>Travail :</b> chaque travailleur choisit son effort e (compte tenu de ses soins) ; il gagne son salaire ; sa compétence et sa fatigue évoluent.</li>
<li><b>Pension</b> pour les retraités (indexée sur le prix du jour).</li>
<li><b>Éducation :</b> fin d'année scolaire (réussite ou échec), décisions d'inscription à 15 et 18 ans, paiement des frais (sans argent : l'élève arrête).</li>
<li><b>Dépenses :</b> chaque ménage répartit son argent entre nourriture, confort et épargne (prix fictif λ).</li>
<li><b>Habitude :</b> l'« habitude de confort » se rapproche de ce qu'on possède (tapis roulant hédonique).</li>
<li><b>Bonheur</b> de chacun.</li>
<li><b>Morts</b> (Gompertz, famine) et héritages.</li>
<li><b>Naissances :</b> chaque couple fertile décide (probabilité p<sub>max</sub>·σ(ΔU/s<sub>b</sub>)).</li>
<li><b>Départs du foyer</b> à la fin des études, avec le cadeau des parents.</li>
<li><b>Mises en couple :</b> le marché amoureux (les nouveaux adultes, déjà partis de chez eux, peuvent y participer).</li>
<li><b>Contrôles :</b> la comptabilité de l'argent doit tomber juste au centime près
(Δargent = salaires + pensions − nourriture − confort − frais de scolarité − héritages perdus), et ~15 invariants sont vérifiés. Sinon : arrêt.</li>
</ol>"""

    sec_graphe = f"""
<h2 id="m-graphe">5. Qui influence quoi</h2>
{DIAGRAM}
<p class="note">Comment lire le schéma : les cases violettes sont des <b>choix calculés</b> (on maximise le bonheur
attendu), les cases orange en pointillé du <b>hasard</b>, la case verte ce qu'on <b>mesure</b>. Les petites lettres
violettes sur les flèches qui partent de l'ADN disent quels gènes interviennent. La boucle du bas est l'évolution :
elle est lente (une génération ≈ 30 ans) mais c'est elle qui fixe les préférences.</p>"""

    sec_eq = f"""
<h2 id="m-eq">6. Les équations</h2>
<h3>Le prix de la nourriture : la limite de Malthus</h3>
<div class="eq">p<sub>food</sub>(t) = p₀ · ( N(t) / N<sub>ref</sub> )<sup>η</sup>      (p₀ = {c('prices', 'p_food')}, N<sub>ref</sub> = {c('malthus', 'N_ref')}, η = {c('malthus', 'eta')})</div>
<p>La terre est limitée : avec η = 1, deux fois plus de monde = une nourriture deux fois plus chère. Les salaires
restent calculés au prix de base p₀, donc quand la population grandit, un jour de travail achète moins de nourriture.
La population cesse de croître quand chaque femme laisse en moyenne une fille qui atteint l'âge adulte (R₀ = 1).
Deux freins possibles, déjà décrits par Malthus : la <b>famine</b> (plus de morts) ou <b>moins de naissances</b>.
Ici les naissances sont décidées (plus bas) : une nourriture chère rend un enfant plus coûteux, donc le frein peut
agir des deux côtés.</p>

<h3>La faim : un déficit qui s'accumule</h3>
<div class="eq">chaque matin :  h ← min(h<sub>max</sub>, h + r<sub>h</sub>)      après le repas :  h ← max(0, h − u·f)      (u = r<sub>h</sub> = {c('needs', 'r_h')})</div>
<p>f = nombre de jours de nourriture mangés. Au-delà de 1, h compte les repas manqués. Si h ≥ {c('needs', 'h_starve')} après
le repas, un risque de mort par famine s'ajoute. Pourquoi ne pas plafonner h à 1 ? Avec un plafond, quelqu'un qui mange
70 % de ses besoins revenait à 1 chaque matin et restait à 0,82 après manger, éternellement : sous-alimenté mais
jamais en danger (trouvé dans F-003). Le déficit qui s'accumule rend la famine réelle.</p>

<h3>Le bonheur</h3>
<div class="eq">H = exp( ω<sub>h</sub>·ln(s<sub>faim</sub>+ε) + ω<sub>F</sub>·ln(s<sub>repos</sub>+ε) + ω<sub>c</sub>·ln(s<sub>confort</sub>+ε) + ω<sub>s</sub>·ln(s<sub>sécurité</sub>+ε) + ω<sub>fam</sub>·ln(s<sub>famille</sub>+ε) ) · (1 + j·e)</div>
<p>Une <b>moyenne géométrique pondérée</b> des satisfactions (chacune entre 0 et 1). Pourquoi géométrique ?
Parce qu'un besoin très mal satisfait ruine tout : bien manger ne compense pas l'épuisement. Les poids ω
viennent de w<sub>h</sub> = {c('weights', 'w_h')}, w<sub>F</sub> = {c('weights', 'w_F')}, w<sub>c</sub> = {c('weights', 'w_c0')}·(0,5 + A),
w<sub>s</sub> = {c('weights', 'w_s')}, w<sub>fam</sub> = {c('family', 'w_f0')}·δ (adultes seulement), divisés par leur somme.</p>
<table class="data"><tr><th>Besoin</th><th>Satisfaction</th><th>Explication</th></tr>
<tr><td>faim</td><td>max(0, 1 − h)</td><td>après le repas</td></tr>
<tr><td>repos</td><td>1 − F</td><td></td></tr>
<tr><td>confort</td><td>(1 + K/n) / (2 + K/n + a)</td><td>= ½ quand on possède exactement ce à quoi on est habitué (a) ; plus = mieux, moins = pire</td></tr>
<tr><td>sécurité</td><td>1 − (1 − {c('needs', 's_floor')})·e<sup>−m/(n·m<sub>ref</sub>)</sup></td><td>épargne mesurée en jours de nourriture par personne (m<sub>ref</sub> = {c('needs', 'N_sec')}·p<sub>food</sub>) ; sans épargne : {c('needs', 's_floor')} (malheureux mais pas affamé)</td></tr>
<tr><td>famille</td><td>s<sub>f0</sub> + (1 − s<sub>f0</sub>)·(1 − e<sup>−n<sub>c</sub>/k<sub>f</sub></sup>)</td><td>n<sub>c</sub> = nombre de ses enfants vivants ; sans enfant : {c('family', 's_f0')} (un souhait non comblé, pas une catastrophe) ; le premier enfant apporte le plus (k<sub>f</sub> = {c('family', 'k_f')})</td></tr>
</table>

<h3>Les dépenses : le prix fictif de l'argent λ</h3>
<p>Chaque jour le ménage cherche la répartition qui maximise la somme <b>pondérée</b> des ln H de ses membres,
Σ m<sub>i</sub>·ln H<sub>i</sub>, sous la contrainte du budget. À l'optimum, <b>la dernière pièce rapporte le même bonheur
quel que soit son usage</b>. Cette valeur commune est le multiplicateur de Lagrange <b>λ</b> : le prix fictif de l'argent.
λ élevé = chaque pièce compte (ménage pauvre ou nombreux) ; λ bas = l'argent compte peu (ménage aisé). Pour un λ donné,
chaque usage a une formule exacte :</p>
<div class="eq">faim visée du membre i :  h†<sub>i</sub> = 1 + ε − m<sub>i</sub>·ω<sub>h</sub>·u / ((1 − γ<sub>d</sub>)·λ·p<sub>food</sub>)   (bornée à [0, 1])</div>
<div class="eq">objets visés :  κ'* = ( −a' + √(a'² + 4·D·ω<sub>c</sub>·a' / (λ·p<sub>comfort</sub>)) ) / 2,   D = 1 / (1 − γ<sub>d</sub>(1 − δ<sub>K</sub>))</div>
<div class="eq">argent gardé :  m' = n·m<sub>ref</sub>·max(0, ln( (1 − s<sub>floor</sub>)·(1 + F<sub>s</sub>·ω<sub>s</sub> / (m<sub>ref</sub>·λ·(1 − ᾱπ))) ))</div>
<p>Puis on cherche (par dichotomie) le λ pour lequel nourriture + objets + argent gardé = argent disponible.
Les poids m<sub>i</sub> (1 pour un adulte, ᾱ pour un enfant) et le facteur (1 − ᾱπ) viennent de l'altruisme (plus bas) ;
sans altruisme, m<sub>i</sub> = 1 et ᾱπ = 0. Trois idées derrière ces formules :</p>
<ul>
<li><b>La faim est un stock :</b> un repas mangé aujourd'hui n'est pas à racheter demain. On mange donc à sa faim
dès qu'on le peut ; on ne rationne que si l'on n'a vraiment pas de quoi nourrir tout le monde.</li>
<li><b>Les objets durent</b> (~{int(round(1 / dK))} jours) : on les valorise sur toute leur durée de vie (facteur D, le « coût d'usage » des économistes).</li>
<li><b>L'épargne rassure</b> pendant un horizon de {c('needs', 'T_sec')} jours (facteur F<sub>s</sub>), pas à l'infini.</li>
</ul>

<h3>L'effort au travail</h3>
<div class="eq">salaire :  w = Φ·p₀·(1 + κ<sub>S</sub>·S + κ<sub>E</sub>·E)·(0,5 + 0,5·e)   — ici w va de {w_lo:g} à {w_hi:g} pièces/jour</div>
<div class="eq">U(e) = λ·w(e)  +  λ·(∂w/∂S)·Γ·ΔS(e)  +  ln(1 + j·e)  +  ω<sub>F</sub>·ln(1 − F*(e, t) + ε)</div>
<p>Pour chaque niveau d'effort e ∈ {{0 ; 0,1 ; … ; 1}}, quatre termes, tous en « unités de bonheur par jour » :
(1) l'argent gagné, valorisé par λ — <b>c'est pourquoi les pauvres travaillent plus</b> ;
(2) la compétence gagnée aujourd'hui, qui augmentera les salaires futurs (Γ = nombre d'années de travail restantes,
escompté par la patience P) ; (3) la joie de travailler (trait G) ; (4) le coût : la fatigue F* à laquelle cet effort
<i>plus les soins t</i> mènent. On choisit e par un <i>softmax</i> : presque toujours le meilleur, parfois un voisin.
Le diplôme E (κ<sub>E</sub> = {c('education', 'kappa_E')} par niveau) relève le salaire pour toujours.</p>
<div class="eq">compétence :  dS/dt = L·e·(1 − S) − δ<sub>S</sub>·(1 − e)·S   →   S* = L·e / (L·e + δ<sub>S</sub>·(1 − e))</div>
<p>On apprend en travaillant fort, on perd en se relâchant. La compétence converge vers S* <b>quel que soit le point de
départ</b> : c'est l'effort qui décide où l'on finit (l'avance donnée par les études s'efface ; la prime du diplôme, non).</p>

<h3>L'amour : attirance et acceptation mutuelle</h3>
<div class="eq">A<sub>ij</sub> = β<sub>âge</sub>·z(âge<sub>j</sub>) + β<sub>écart</sub>·|âge<sub>i</sub> − âge<sub>j</sub>|/10 + β<sub>richesse</sub>·z(ln(1 + m<sub>j</sub>)) + β<sub>salaire</sub>·z(w<sub>j</sub>) + β<sub>bonheur</sub>·z(H<sub>j</sub>) + β<sub>ressemblance</sub>·z(c<sub>ij</sub>) + ε<sub>ij</sub>,   ε<sub>ij</sub> ~ N(0, 1)</div>
<div class="eq">couple  ⇔  A<sub>ij</sub> &gt; θ<sub>i</sub>   et   A<sub>ji</sub> &gt; θ<sub>j</sub></div>
<p>A<sub>ij</sub> = l'attirance de i pour j ; les β sont les gènes d'amour de i. z(·) = la valeur <b>standardisée parmi les
célibataires du jour</b> : on perçoit « plus riche que les autres célibataires », pas une richesse absolue.
m<sub>j</sub> = richesse par personne du ménage de j (argent + objets), c<sub>ij</sub> = ressemblance de caractère.
ε<sub>ij</sub> est la « chimie », la part que nul gène ne contrôle ; elle fixe l'échelle : β = 1 veut dire qu'un écart-type
de ce critère pèse autant qu'un écart-type de chimie. Chaque célibataire cherche en moyenne {c('love', 'p_search')} fois par an,
rencontre {c('love', 'n_meet')} candidats de l'autre sexe, et garde, parmi ceux qui l'acceptent et qu'il accepte, le plus
attirant. <b>Il faut le oui des deux</b> : si tout le monde préfère « plus de X », les X élevés ne s'acceptent qu'entre eux et
les couples se trient sur X sans aucun goût pour la ressemblance (Becker, 1973). L'exigence θ est un compromis :
trop exigeant = pas de partenaire, pas assez = un partenaire médiocre.</p>

<h3>Les enfants : un désir, et une décision</h3>
<div class="eq">probabilité de naissance par an = p<sub>max</sub> · σ( ΔU / s<sub>b</sub> )      (p<sub>max</sub> = {c('family', 'p_max')}, s<sub>b</sub> = {c('family', 's_b')})</div>
<div class="eq">ΔU = Σ<sub>parents</sub> A(γ<sub>i</sub>, L − âge<sub>i</sub>)·ω<sub>fam,i</sub>·[ ln s<sub>famille</sub>(n+1) − ln s<sub>famille</sub>(n) ]   ← la joie, pour la vie
  − A(γ̄, 18)·λ·p<sub>food</sub>   ← une bouche de plus, 18 ans
  + Σ<sub>parents</sub> A(γ<sub>i</sub>, 13)·[ U*<sub>i</sub>(t<sub>i</sub> + c₀/2) − U*<sub>i</sub>(t<sub>i</sub>) ]   ← plus de soins, 13 ans</div>
<div class="eq">A(γ, T) = 1 + γ + γ² + … + γ<sup>T−1</sup> = (1 − γ<sup>T</sup>) / (1 − γ)</div>
<p>Un enfant est un <b>bien durable</b> : la joie dure toute la vie des parents (horizon L = {c('family', 'life_horizon')} ans),
la nourriture 18 ans, les soins 13 ans. On compare donc des <b>valeurs actuelles</b>, pas des flux d'un jour.
A(γ, T) est le nombre d'années « escomptées » : avec γ proche de 1 (parent patient), A ≈ T ; avec γ petit, l'avenir lointain
compte peu. U*<sub>i</sub>(t) = la meilleure utilité d'effort du parent i avec une charge de soins t : chaque parent
<i>réoptimise</i> son effort après la naissance, donc le coût des soins = salaire perdu × λ + fatigue en plus.
ΔU &gt; 0 = « un enfant maintenant nous rend plus heureux » ; σ transforme ce calcul en probabilité douce.
Conséquences attendues : nourriture chère ou budget serré (λ élevé) → moins de naissances ; nourriture bon marché → plus ;
des petits déjà à la maison → soins coûteux → les naissances s'espacent.</p>

<h3>Les soins : qui garde les enfants ?</h3>
<div class="eq">charge du ménage :  C = c₀ · (nombre d'enfants de moins de {c('care', 'a_care')} ans) = t₁ + t₂      (c₀ = {c('care', 'c0')})</div>
<div class="eq">F* = (f<sub>work</sub> / r<sub>rest</sub>)·k·(e + t)  &lt;  1      ⇒      e  ≤  r<sub>rest</sub> / (f<sub>work</sub>·k) − t</div>
<p>Un couple essaie les partages {{0 ; 10 % ; … ; 100 %}} de la charge pour l'un des deux et garde celui qui maximise la
somme de leurs meilleures utilités d'effort ; un parent seul porte tout ; un retraité peut garder (il n'a pas de
salaire à perdre). F* est la fatigue vers laquelle on converge (k = coût de l'effort, trait D). Comme F* doit rester
sous 1, <b>les soins chassent le travail payé</b> : chaque unité de soins retire une unité d'effort possible. Rien ne dit
« la mère garde les enfants » : si l'un garde plus, c'est que ça coûte moins au ménage (avantage comparatif :
le salaire le plus bas, le plus discipliné…).</p>

<h3>L'altruisme α : trois canaux</h3>
<div class="eq">1. sacrifice :  le ménage maximise Σ<sub>i</sub> m<sub>i</sub>·ln H<sub>i</sub>,   m<sub>i</sub> = 1 (adulte),  m<sub>i</sub> = ᾱ (enfant mineur)
2. cadeau au départ :  ᾱ·(m / n) pièces  +  ᾱ·(K / n) objets
3. héritage :  une pièce gardée vaut  sécurité + ᾱ·π·λ   ⇒   F<sub>s</sub>·U'<sub>sécurité</sub> = λ·(1 − ᾱπ)</div>
<p>ᾱ = altruisme moyen des adultes du ménage. (1) Avec ᾱ bas, quand l'argent manque, les enfants sont les premiers
à avoir faim. (2) En quittant le foyer, l'enfant reçoit α fois sa part de l'argent et des objets de la famille (les
objets comptent : c'est là qu'est la richesse des ménages). (3) π = probabilité que tous les adultes du ménage meurent dans
l'année (Gompertz) : plus on vieillit, plus une pièce gardée est une pièce pour ses enfants, donc on épargne davantage —
c'est le facteur (1 − ᾱπ) de la formule de l'argent gardé. Dans ce run, l'altruisme est
{'<b>actif</b>' if alt_on else '<b>éteint</b> (tout le monde compte pareil, pas de cadeau, pas de motif d’héritage)'}.</p>

<h3>L'éducation achetée par les parents</h3>
<div class="eq">salaire :  w = w₀·(1 + κ<sub>S</sub>·S + κ<sub>E</sub>·E)·(0,5 + 0,5e)      compétence au premier emploi :  S₀ + s<sub>E</sub>·E</div>
<div class="eq">probabilité d'inscription = σ( ΔU<sub>E</sub> / s<sub>e</sub> )      (à 15 ans pour E = 1, à 18 ans pour E = 2)
ΔU<sub>E</sub> = ᾱ·λ̄·κ<sub>E</sub>·w₀·ē·A(γ̄, R − a<sub>E</sub>)   ← le salaire en plus de l'enfant, toute sa vie active
  − λ·c<sub>E</sub>·A(γ̄, T<sub>E</sub>)   ← les frais, payés par les parents
  − [E = 2]·ᾱ·λ̄·w<sub>enfant</sub>·A(γ̄, T₂)   ← le salaire que l'étudiant ne gagne pas</div>
<div class="eq">probabilité de réussir l'année = σ( (I − I<sub>th</sub>) / s<sub>pass</sub> )      (I<sub>th</sub> = {c('education', 'I_th')}, s<sub>pass</sub> = {c('education', 's_pass')})</div>
<p>Le point clé est la différence entre <b>λ̄</b> et <b>λ</b>. Le gain futur de l'enfant est valorisé au prix de l'argent
<i>d'un adulte typique</i> (λ̄ = médiane des ménages qui travaillent), tandis que les frais coûtent aux parents
<i>leur propre</i> λ. Pour un ménage riche (λ bas), les frais ne pèsent presque rien ; pour un ménage pauvre (λ élevé),
ils sont lourds. Ainsi « les riches instruisent plus leurs enfants » <b>émerge</b> sans être écrit. Seuls des parents
altruistes (ᾱ &gt; 0) comptent le gain de l'enfant. Frais : {c('education', 'c1')} (secondaire, {c('education', 'T1')} ans)
et {c('education', 'c2')} (supérieur, {c('education', 'T2')} ans) pièce par jour. <b>Pas de crédit :</b> le jour où le ménage
ne peut pas payer, l'élève arrête (il garde les niveaux déjà obtenus). Les plus intelligents réussissent plus souvent ;
un échec met fin aux études.</p>

<h3>La mort et l'hérédité (ADN)</h3>
<div class="eq">risque de décès par jour :  μ = a<sub>G</sub>·e<sup>b<sub>G</sub>·âge</sup>/365 + μ<sub>famine</sub>·[h ≥ h<sub>starve</sub>]   (a<sub>G</sub> = {c('mortality', 'a_G')}, b<sub>G</sub> = {c('mortality', 'b_G')})</div>
<div class="eq">gène de l'enfant = gène de la mère OU du père (pile ou face)  + mutation N(0, {c('genetics', 'sigma_mut')}²) avec probabilité {c('genetics', 'mu')}      — pour chacun des 16 gènes</div>
<p>Chaque personne porte 16 gènes (sur toute la droite réelle). L'enfant <b>copie</b> chaque gène d'un de ses parents,
il ne fait pas la moyenne : ainsi la diversité se conserve d'une génération à l'autre et la sélection a de quoi agir.
Si un gène donne plus d'enfants qui arrivent à l'âge adulte, il se répand ; l'onglet « Tableau de bord » le mesure avec
l'équation de Price (section Évolution) : Δz̄ = Cov(w, z)/w̄ + E(w·Δz)/w̄ = sélection + transmission.</p>"""

    sec_dec = """
<h2 id="m-decisions">7. Les choix de départ et pourquoi</h2>
<table class="data"><tr><th>#</th><th>Choix</th><th>Pourquoi</th></tr>
<tr><td>D-002</td><td>Pas d'agriculteurs : salaires venus de l'extérieur, nourriture achetée (au début à prix fixe, voir D-010)</td><td>Avec la production de nourriture, la société ne pouvait pas se nourrir, et les marchés demandaient beaucoup de règles difficiles à spécifier.</td></tr>
<tr><td>D-005</td><td>Les décisions maximisent le bonheur H qu'on mesure</td><td>Une seule fonction objectif : le problème se résout exactement, et λ apparaît naturellement.</td></tr>
<tr><td>D-006</td><td>Objets valorisés sur leur durée de vie ; épargne sur 30 jours, avec un plancher</td><td>Version « myope » : l'argent ne valait plus rien (λ ≈ 0,0003). Épargne « à l'infini » : les pauvres préféraient épargner que manger.</td></tr>
<tr><td>D-007</td><td>v1 : couples et naissances au hasard, pension venue de l'extérieur, fondateurs égaux</td><td>Avoir des familles tout de suite (héritage, mobilité). Ces bouche-trous ont depuis été remplacés : marché amoureux (D-012), naissances décidées (A12), pension indexée (D-013).</td></tr>
<tr><td>D-008</td><td>ADN mendélien : l'enfant copie le gène d'un parent (+ mutation), trait = sigmoïde du gène</td><td>L'ancienne règle faisait la moyenne des parents et ramenait tout vers 0,5 : aucune évolution n'était possible.</td></tr>
<tr><td>D-009</td><td>v2 : les préférences (amour, désir d'enfant, altruisme) deviennent des gènes centrés sur 0 — « on code la perception, pas l'opinion » ; fatigue des soins</td><td>Voir si l'homogamie, le sacrifice pour les enfants et l'héritage émergent de la sélection au lieu d'être écrits.</td></tr>
<tr><td>D-010</td><td>Limite de Malthus : p<sub>food</sub> ∝ (N/N<sub>ref</sub>)<sup>η</sup>, salaires ancrés au prix de base</td><td>Sans limite, la population croissait sans fin et le succès n'était pas relatif : l'évolution a besoin d'un monde borné où avoir plus d'enfants que les autres compte.</td></tr>
<tr><td>D-011</td><td>Travail avec Git : petits commits logiques, une entrée de journal ≈ un commit, push à chaque tâche</td><td>Pouvoir retrouver quand et pourquoi chaque règle a changé, et refaire n'importe quel run.</td></tr>
<tr><td>D-012</td><td>Marché amoureux : 7 gènes de préférence, perception relative, acceptation des deux côtés, pas de limite d'âge</td><td>Les couples au hasard gâchaient la fertilité (un homme de 20 ans à vie avec une femme de 44 ans) ; plutôt que d'écrire une règle d'âge, on laisse les goûts évoluer.</td></tr>
<tr><td>D-013</td><td>Pension indexée sur le prix de la nourriture (toujours 1,2 jour de nourriture)</td><td>Non indexée, les retraités mouraient de faim dès que le prix dépassait 1,2 : c'est la famine des vieux, pas les naissances, qui fixait la population.</td></tr>
<tr><td>Calibrage</td><td>Φ 2,5 → 1,6 → 2,0 ; fatigue plus forte ; δ<sub>S</sub> 0,05 → 0,3 ; p<sub>b</sub> 0,15 → 0,10</td><td>Monde trop riche ; tout le monde à l'effort maximal ; tout le monde à S ≈ 1 ; population +1,4 %/an.</td></tr>
</table>"""

    return "\n".join([
        sec_depart, sec_perso, sec_vie, sec_jour, sec_graphe, sec_eq, sec_dec,
        f'<h2 id="m-vagues">8. Pourquoi les courbes ondulent</h2>\n{demography_section(run_path, n0)}',
        f'<h2 id="m-resultats">9. Ce que la simulation a montré jusqu\'ici</h2>\n{findings_section()}',
    ])
