"""Tab 1 of the report: « Le monde et ses règles ».

Describes the starting situation, a character (genome of 16 genes), a life, a day, the founding
decisions (D-002 ... D-013), the demographic waves (Leslie analysis) and what the simulation has shown
so far (findings F-001 ... F-006). Values are read from the run's own config.yaml (keys missing in an
old run fall back to config/default.yaml). Retired in M6 (the app's The rules covers them): the
influence diagram, the equations, and the list of mechanisms present in the run (now on the meadow's
notice board).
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


# --------------------------------------------------------------------------- Leslie (section 6)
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


# --------------------------------------------------------------------------- findings (section 7)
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

    def raw(sec, k, default=None):
        if k in (cfg.get(sec) or {}):
            return cfg[sec][k]
        return (dflt.get(sec) or {}).get(k, default)

    def c(sec, k):
        return _fmt(raw(sec, k, "?"))

    def run_has(sec, k, old):
        """Value in the run itself; `old` = what the model did before the key existed."""
        return (cfg.get(sec) or {}).get(k, old)

    # mechanisms the text depends on (an absent key = the run predates the mechanism)
    eta_run = float(run_has("malthus", "eta", 0.0))
    indexed = bool(run_has("economy", "pension_indexed", False))

    phi = float(raw("economy", "Phi", 2.0))
    pen_days = float(raw("economy", "pension", 0.6)) * phi
    n0 = raw("sim", "n0", 1000)

    price_note = "" if eta_run > 0 else " (dans ce run : η = 0, le prix reste fixe)"
    pension_note = ("La pension des retraités, elle, suit le prix (D-013)." if indexed else
                    "Dans ce run, la pension est fixe en pièces (avant D-013).")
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
<p class="note">Les mécanismes présents dans ce run et les paramètres qui manquent à un run ancien sont
listés dans l'application : chapitre « The rules », panneau d'affichage.</p>"""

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

    sec_dec = """
<h2 id="m-decisions">5. Les choix de départ et pourquoi</h2>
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
        sec_depart, sec_perso, sec_vie, sec_jour, sec_dec,
        f'<h2 id="m-vagues">6. Pourquoi les courbes ondulent</h2>\n{demography_section(run_path, n0)}',
        f'<h2 id="m-resultats">7. Ce que la simulation a montré jusqu\'ici</h2>\n{findings_section()}',
    ])
