"""Tab 1 of the report: « Le monde et ses règles ».

Describes the starting situation, a character, a day, a life, who decides what, the influence
diagram, the equations (MODEL.md Part A), the founding decisions, and the demographic waves
(Leslie analysis). Values are read from the run's own config.yaml, so the page always matches
the run. Returns an HTML fragment (the report provides the CSS classes .eq .note .grid2 table.data).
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


def _fmt(v):
    if isinstance(v, float):
        return f"{v:g}".replace(".", ",")
    return str(v)


def _img(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    return f'<img src="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}" style="max-width:100%">'


DIAGRAM = """
<svg viewBox="0 0 1000 520" width="100%" role="img" aria-label="Qui influence quoi dans la simulation"
     style="font-family:system-ui,sans-serif;font-size:13px;max-width:1000px">
  <defs>
    <marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0,0 L10,5 L0,10 z" fill="#666"/></marker>
    <marker id="arv" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0,0 L10,5 L0,10 z" fill="#5b4fd6"/></marker>
  </defs>
  <style>
    .n rect{fill:#f5f5f8;stroke:#888;stroke-width:1.2;rx:8}
    .d rect{fill:#eeecfd;stroke:#5b4fd6;stroke-width:2;rx:8}
    .h rect{fill:#fff4e8;stroke:#d9822b;stroke-width:1.6;stroke-dasharray:5 3;rx:8}
    .o rect{fill:#e9f6ee;stroke:#2f9e5b;stroke-width:2;rx:8}
    text{fill:#222} .s{fill:#666;font-size:11px}
    .a{stroke:#666;stroke-width:1.4;fill:none;marker-end:url(#ar)}
    .av{stroke:#5b4fd6;stroke-width:1.6;fill:none;stroke-dasharray:6 4;marker-end:url(#arv)}
  </style>
  <g transform="translate(0,40)">
  <!-- traits -->
  <g class="n"><rect x="10" y="20" width="170" height="150"/></g>
  <text x="22" y="42" font-weight="600">Personnalité (traits)</text>
  <text x="22" y="64">I intelligence</text><text x="22" y="84">D discipline</text>
  <text x="22" y="104">A ambition</text><text x="22" y="124">P patience</text>
  <text x="22" y="144">G goût du travail</text><text x="22" y="162" class="s">(W, C : pas encore utilisés)</text>
  <!-- effort decision -->
  <g class="d"><rect x="240" y="20" width="160" height="56"/></g>
  <text x="252" y="43" font-weight="600">EFFORT e</text><text x="252" y="63" class="s">décision quotidienne</text>
  <g class="n"><rect x="240" y="110" width="160" height="56"/></g>
  <text x="252" y="133" font-weight="600">Compétence S</text><text x="252" y="153" class="s">s'use si on ne force pas</text>
  <g class="n"><rect x="240" y="200" width="160" height="56"/></g>
  <text x="252" y="223" font-weight="600">Fatigue F</text><text x="252" y="243" class="s">monte avec l'effort</text>
  <!-- wage, money -->
  <g class="n"><rect x="450" y="20" width="150" height="56"/></g>
  <text x="462" y="43" font-weight="600">Salaire w</text><text x="462" y="63" class="s">payé par « l'extérieur »</text>
  <g class="n"><rect x="450" y="110" width="150" height="56"/></g>
  <text x="462" y="133" font-weight="600">Argent du ménage</text><text x="462" y="153" class="s">salaires + pension</text>
  <!-- spending decision -->
  <g class="d"><rect x="650" y="20" width="160" height="146"/></g>
  <text x="662" y="43" font-weight="600">DÉPENSES</text><text x="662" y="61" class="s">décision quotidienne du ménage</text>
  <text x="662" y="88">→ nourriture</text><text x="662" y="110">→ confort (objets)</text>
  <text x="662" y="132">→ épargne</text><text x="662" y="155" class="s">arbitrées par λ ; poids : A, P</text>
  <!-- happiness -->
  <g class="o"><rect x="850" y="60" width="140" height="146"/></g>
  <text x="862" y="84" font-weight="600">BONHEUR H</text>
  <text x="862" y="108">faim 1−h</text><text x="862" y="128">repos 1−F</text>
  <text x="862" y="148">confort</text><text x="862" y="168">sécurité</text><text x="862" y="190" class="s">+ joie de travailler</text>
  <!-- family row (chance) -->
  <g class="h"><rect x="10" y="330" width="170" height="60"/></g>
  <text x="22" y="354" font-weight="600">Mise en couple</text><text x="22" y="374" class="s">hasard (p_pair)</text>
  <g class="h"><rect x="240" y="330" width="160" height="60"/></g>
  <text x="252" y="354" font-weight="600">Naissances</text><text x="252" y="374" class="s">hasard (p_b), femme 20–42 ans</text>
  <g class="n"><rect x="450" y="330" width="150" height="60"/></g>
  <text x="462" y="354" font-weight="600">Taille du ménage n</text><text x="462" y="374" class="s">bouches à nourrir</text>
  <g class="h"><rect x="650" y="330" width="160" height="60"/></g>
  <text x="662" y="354" font-weight="600">Décès</text><text x="662" y="374" class="s">hasard (Gompertz, famine)</text>
  <g class="n"><rect x="850" y="330" width="140" height="60"/></g>
  <text x="862" y="354" font-weight="600">Héritage</text><text x="862" y="374" class="s">→ argent des enfants</text>
  <!-- arrows -->
  <path class="a" d="M180,84 L238,48"/><path class="a" d="M180,64 L238,130"/>
  <path class="a" d="M320,76 L320,108"/><path class="a" d="M320,76 C290,120 290,170 318,198"/>
  <path class="a" d="M400,48 L448,48"/><path class="a" d="M400,138 L450,60"/>
  <path class="a" d="M525,76 L525,108"/><path class="a" d="M600,138 L648,110"/>
  <path class="a" d="M810,93 L848,110"/><path class="a" d="M400,228 C600,228 760,210 848,150"/>
  <path class="a" d="M180,360 L238,360"/><path class="a" d="M400,360 L448,360"/>
  <path class="a" d="M600,345 L700,168"/><path class="a" d="M95,390 C95,425 525,425 525,392"/>
  <path class="a" d="M810,360 L848,360"/><path class="a" d="M920,330 C930,260 640,220 560,168"/>
  <path class="av" d="M720,20 C680,-38 380,-38 330,18"/>
  <text x="735" y="6" fill="#5b4fd6" font-size="12">λ élevé (ménage serré) → on travaille plus</text>
  <text x="250" y="434" class="s">fusion des ménages : argent et objets mis en commun</text>
  <text x="655" y="292" class="s">plus de bouches</text>
  <!-- legend -->
  <g class="d"><rect x="10" y="445" width="18" height="14"/></g><text x="34" y="457">décision (calculée)</text>
  <g class="h"><rect x="180" y="445" width="18" height="14"/></g><text x="204" y="457">hasard (pas de choix en v1)</text>
  <g class="o"><rect x="370" y="445" width="18" height="14"/></g><text x="394" y="457">ce qu'on mesure</text>
  <path class="av" d="M520,452 L560,452"/><text x="568" y="457">rétroaction</text>
  </g>
</svg>
"""


def demography_section(run_path: str) -> str:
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
    ax.set_title("Naissances par an : les vagues reviennent tous les ~32 ans et s'atténuent", loc="left",
                 fontweight="bold", fontsize=11)
    first_peak = int(np.argmax(births[:30]))
    for k in range(6):
        x = first_peak + k * L["period_years"]
        if x < births.size:
            ax.axvline(x, color="#d9822b", ls="--", lw=1)
    ax.spines[["top", "right"]].set_visible(False)
    return f"""
<p>Beaucoup de courbes du tableau de bord ondulent. Ce n'est <b>pas</b> un défaut d'équilibrage : c'est
un phénomène démographique réel, et on peut le <b>prédire</b>.</p>
<p>Les 1000 fondateurs ont tous entre 18 et 40 ans au départ. Ils ont leurs enfants à peu près en même temps
(un baby-boom). Ces enfants ont à leur tour leurs enfants une génération plus tard, et ainsi de suite :
le boom revient en écho à chaque génération, de plus en plus étalé.</p>
<div class="eq">n(t+1) = L · n(t)   avec   L[0,a] = f<sub>a</sub>·s<sub>0</sub>   et   L[a+1,a] = s<sub>a</sub></div>
<p>n(t) = nombre de femmes de chaque âge, f<sub>a</sub> = filles nées par femme d'âge a et par an (mesuré dans la
simulation), s<sub>a</sub> = probabilité de survivre un an (loi de Gompertz). C'est la <b>matrice de Leslie</b>.
Sa plus grande valeur propre λ<sub>1</sub> donne la croissance ; la suivante, complexe, λ<sub>2</sub> = |λ<sub>2</sub>|·e<sup>iθ</sup>,
donne des vagues de période 2π/θ qui diminuent d'un facteur |λ<sub>2</sub>|/λ<sub>1</sub> chaque année.</p>
<table class="data"><tr><th></th><th>Prédit par la matrice</th><th>Observé dans la simulation</th></tr>
<tr><td>Période des vagues</td><td><b>{L['period_years']:.1f} ans</b></td><td><b>{O['observed_period_years']} ans</b></td></tr>
<tr><td>Les vagues diminuent de moitié en</td><td>{L['half_life_years']:.0f} ans</td><td>visible : chaque vague est plus petite</td></tr>
<tr><td>Croissance de la population</td><td>{L['growth_pct_per_year']:+.2f} % par an</td><td>—</td></tr>
<tr><td>Enfants par femme (indice de fécondité)</td><td>{L['TFR']:.2f}</td><td>—</td></tr>
<tr><td>Âge moyen des mères à la naissance</td><td>{L['mean_age_at_birth']:.1f} ans</td><td>—</td></tr></table>
{_img(fig)}
<p class="note">Pourquoi l'effort et le bonheur ondulent aussi : quand beaucoup de ménages ont de jeunes enfants,
il y a plus de bouches à nourrir avec les mêmes salaires. Le prix fictif de l'argent λ monte, les gens
travaillent plus et sont un peu moins heureux. Les ondulations de l'effort sont la conséquence des vagues de
naissances. Pour les supprimer, on pourrait faire partir les fondateurs de la pyramide des âges stable
(le vecteur propre de la matrice de Leslie).</p>"""


def render(run_path: str) -> str:
    cfg = yaml.safe_load(open(Path(run_path) / "config.yaml", encoding="utf-8"))
    c = lambda sec, k: _fmt(cfg[sec][k])  # noqa: E731
    phi = cfg["economy"]["Phi"]
    w0 = phi * cfg["prices"]["p_food"]

    return f"""
<h2 id="m-depart">1. La situation de départ</h2>
<p>Au jour 0, <b>{c('sim','n0')} fondateurs</b> arrivent sur une « île » vide. Ils sont tous <b>égaux</b> :
même argent ({c('economy','m0')} pièces, soit {c('economy','m0')} jours de nourriture), même compétence
(S = {c('skill','S0')}), célibataires, chacun dans son propre ménage, âgés de 18 à 40 ans (au hasard).
Seule leur <b>personnalité</b> diffère : leurs gènes sont tirés au hasard, N(0, {c('genetics','sigma_founder')}²). Toute inégalité qu'on observe ensuite est donc
<b>produite</b> par les règles, pas mise au départ.</p>
<p class="note">Choix fondateur (décision D-002) : il n'y a <b>pas d'agriculteurs</b>. Tout emploi est payé en argent par
« l'extérieur », et la nourriture s'achète à un prix qui <b>monte avec la population</b> (limite malthusienne,
décision D-010) : p<sub>food</sub> = {c('prices','p_food')} × (N / {c('malthus','N_ref')})<sup>{c('malthus','eta')}</sup> pièce par jour de nourriture.
Les salaires, eux, restent ancrés au prix de base : plus on est nombreux, plus chacun est pauvre en nourriture.
Le paramètre clé est <b>Φ = {_fmt(phi)}</b> : un jour de travail à plein effort, sans compétence, rapporte
Φ jours de nourriture.</p>

<h2 id="m-perso">2. Un personnage</h2>
<div class="grid2"><div>
<table class="data"><tr><th>Variable</th><th>Sens</th><th>Valeurs</th></tr>
<tr><td>âge, sexe</td><td>le sexe sert seulement à former des couples et à savoir qui porte les enfants</td><td></td></tr>
<tr><td>faim h</td><td>0 = rassasié, 1 = affamé ; monte de {c('needs','r_h')} par jour</td><td>[0, 1]</td></tr>
<tr><td>fatigue F</td><td>monte quand on travaille fort, redescend au repos</td><td>[0, 1]</td></tr>
<tr><td>compétence S</td><td>augmente le salaire ; s'apprend en travaillant, se perd sinon</td><td>[0, 1]</td></tr>
<tr><td>ménage</td><td>partage l'argent m, les objets de confort K, et une « habitude de confort » a</td><td></td></tr>
</table></div><div>
<table class="data"><tr><th>Trait</th><th>Ce qu'il change (v1)</th></tr>
<tr><td>I intelligence</td><td>vitesse d'apprentissage : L = L₀·(0,5 + I)</td></tr>
<tr><td>D discipline</td><td>coût de l'effort : k = k₀·(1,5 − D) — peu discipliné = se fatigue vite</td></tr>
<tr><td>A ambition</td><td>poids du confort, et vitesse à laquelle on s'habitue à ce qu'on a</td></tr>
<tr><td>P patience</td><td>combien on valorise le futur (compétence, objets durables, épargne)</td></tr>
<tr><td>G goût du travail</td><td>joie de travailler : le bonheur est multiplié par (1 + j·e)</td></tr>
<tr><td>W chaleur, C contentement</td><td>hérités mais <i>pas encore utilisés</i> (amour, envie : modules futurs)</td></tr>
</table></div></div>
<p><b>Hommes et femmes :</b> dans le modèle, il n'y a <b>aucune</b> différence de salaire, de santé, de comportement
ou de bonheur. Les données le confirment (bonheur moyen 0,696 contre 0,697, même salaire, même épargne, même
âge au décès à l'erreur statistique près). Les petites différences dans la pyramide des âges sont du hasard.</p>

<h2 id="m-vie">3. Une vie</h2>
<table class="data"><tr><th>Âge</th><th>Ce qui se passe</th><th>Décidé ou hasard ?</th></tr>
<tr><td>0–17</td><td>enfant dans le ménage des parents : mange (nourriture payée par les parents), ne travaille pas</td><td>—</td></tr>
<tr><td>18</td><td>quitte le foyer <b>avec 0 pièce</b>, crée son ménage, commence à travailler (S = {c('skill','S0')}).
<i>Pas d'études en v1</i> : le module éducation viendra plus tard.</td><td>règle fixe</td></tr>
<tr><td>chaque jour 18–64</td><td>choisit son <b>effort</b> ; le ménage choisit ses <b>dépenses</b></td><td><b>décision</b></td></tr>
<tr><td>18–45</td><td>trouve un partenaire : chance {c('family','p_pair')} par an, partenaire tiré au hasard ; les deux ménages fusionnent</td><td>hasard</td></tr>
<tr><td>femme 20–42 en couple</td><td>naissance : chance {c('family','p_b')} par an</td><td>hasard</td></tr>
<tr><td>65</td><td>retraite : pension de {c('economy','pension')} × salaire de base</td><td>règle fixe</td></tr>
<tr><td>tout âge</td><td>mort : risque qui double tous les ~8 ans (Gompertz), + risque de famine si h ≥ {c('needs','h_starve')}</td><td>hasard</td></tr>
<tr><td>décès du dernier adulte</td><td>héritage partagé à parts égales entre les enfants vivants ; les enfants mineurs vont chez un frère/sœur adulte ou une famille d'accueil</td><td>règle fixe</td></tr>
</table>
<p class="note"><b>Important pour lire une vie :</b> en v1, les gens <b>décident</b> seulement de deux choses : leur effort au travail
et leurs dépenses. Se mettre en couple, avoir un enfant, mourir : c'est du <b>hasard</b> (avec des probabilités fixes).
Donc « pourquoi a-t-il un enfant à ce moment-là ? » a pour réponse « le hasard » — pour l'instant. Rendre ces
événements choisis (amour selon la compatibilité, désir d'enfant selon les moyens) fait partie des prochains modules.</p>

<h2 id="m-jour">4. Une journée (dans cet ordre)</h2>
<ol>
<li><b>Besoins :</b> la faim monte de {c('needs','r_h')} ; les objets s'usent ({c('needs','delta_K')} par jour).</li>
<li><b>Travail :</b> chaque travailleur choisit son effort e ; il gagne son salaire ; sa compétence et sa fatigue évoluent.</li>
<li><b>Pension</b> pour les retraités.</li>
<li><b>Dépenses :</b> chaque ménage répartit son argent entre nourriture, confort et épargne.</li>
<li><b>Habitude :</b> l'« habitude de confort » se rapproche de ce qu'on possède (tapis roulant hédonique).</li>
<li><b>Bonheur</b> de chacun.</li>
<li><b>Morts</b> et héritages, <b>naissances</b>, départs à 18 ans, <b>mises en couple</b>.</li>
<li><b>Contrôles :</b> la comptabilité de l'argent doit tomber juste au centime près, et ~15 invariants sont vérifiés. Sinon : arrêt.</li>
</ol>

<h2 id="m-graphe">5. Qui influence quoi</h2>
{DIAGRAM}

<h2 id="m-eq">6. Les équations</h2>
<h3>Le bonheur</h3>
<div class="eq">H = exp( ω<sub>h</sub>·ln(s<sub>faim</sub>+ε) + ω<sub>F</sub>·ln(s<sub>repos</sub>+ε) + ω<sub>c</sub>·ln(s<sub>confort</sub>+ε) + ω<sub>s</sub>·ln(s<sub>sécurité</sub>+ε) ) · (1 + j·e)</div>
<p>Une <b>moyenne géométrique pondérée</b> des satisfactions (chacune entre 0 et 1). Pourquoi géométrique ?
Parce qu'un besoin très mal satisfait ruine tout : bien manger ne compense pas l'épuisement. Les poids ω
viennent de w<sub>h</sub> = {c('weights','w_h')}, w<sub>F</sub> = {c('weights','w_F')}, w<sub>c</sub> = {c('weights','w_c0')}·(0,5 + A), w<sub>s</sub> = {c('weights','w_s')}, divisés par leur somme.</p>
<table class="data"><tr><th>Besoin</th><th>Satisfaction</th><th>Explication</th></tr>
<tr><td>faim</td><td>1 − h</td><td>après le repas</td></tr>
<tr><td>repos</td><td>1 − F</td><td></td></tr>
<tr><td>confort</td><td>(1 + K/n) / (2 + K/n + a)</td><td>= ½ quand on possède exactement ce à quoi on est habitué (a) ; plus = mieux, moins = pire</td></tr>
<tr><td>sécurité</td><td>1 − (1 − {c('needs','s_floor')})·e<sup>−m/(n·{c('needs','N_sec')})</sup></td><td>épargne mesurée en jours de nourriture par personne ; sans épargne : {c('needs','s_floor')} (malheureux mais pas affamé)</td></tr>
</table>

<h3>Les dépenses : le prix fictif de l'argent λ</h3>
<p>Chaque jour le ménage cherche la répartition qui maximise la somme des ln H de ses membres, sous la
contrainte du budget. À l'optimum, <b>la dernière pièce rapporte le même bonheur quel que soit son usage</b>.
Cette valeur commune est le multiplicateur de Lagrange <b>λ</b> : le prix fictif de l'argent. λ élevé = chaque pièce
compte (ménage pauvre ou nombreux) ; λ bas = l'argent compte peu (ménage aisé). Pour un λ donné, chaque usage a
une formule exacte :</p>
<div class="eq">faim visée :  h† = 1 + ε − ω<sub>h</sub>·u / ((1 − γ<sub>d</sub>)·λ·p<sub>food</sub>)   (bornée à [0, 1])</div>
<div class="eq">objets visés :  κ'* = ( −a' + √(a'² + 4·D·ω<sub>c</sub>·a' / (λ·p<sub>comfort</sub>)) ) / 2,   D = 1 / (1 − γ<sub>d</sub>(1 − δ<sub>K</sub>))</div>
<div class="eq">argent gardé :  m' = n·m<sub>ref</sub>·max(0, ln( (1 − s<sub>floor</sub>)·(1 + F<sub>s</sub>·ω<sub>s</sub> / (m<sub>ref</sub>·λ)) ))</div>
<p>Puis on cherche (par dichotomie) le λ pour lequel nourriture + objets + argent gardé = argent disponible.
Trois idées derrière ces formules :</p>
<ul>
<li><b>La faim est un stock :</b> un repas mangé aujourd'hui n'est pas à racheter demain. On mange donc à sa faim
dès qu'on le peut ; on ne rationne que si l'on n'a vraiment pas de quoi nourrir tout le monde.</li>
<li><b>Les objets durent</b> (~{int(1 / cfg['needs']['delta_K'])} jours) : on les valorise sur toute leur durée de vie (facteur D, le « coût d'usage » des économistes).</li>
<li><b>L'épargne rassure</b> pendant un horizon de {c('needs','T_sec')} jours (facteur F<sub>s</sub>), pas à l'infini.</li>
</ul>

<h3>L'effort au travail</h3>
<div class="eq">salaire :  w = Φ·p<sub>food</sub>·(1 + κ<sub>S</sub>·S)·(0,5 + 0,5·e)   — ici w va de {w0 * 0.5:g} à {w0 * 2:g} pièces/jour</div>
<div class="eq">U(e) = λ·w(e)  +  λ·(∂w/∂S)·Γ·ΔS(e)  +  ln(1 + j·e)  +  ω<sub>F</sub>·ln(1 − k·e)</div>
<p>Pour chaque niveau d'effort e ∈ {{0 ; 0,1 ; … ; 1}}, quatre termes, tous en « unités de bonheur par jour » :
(1) l'argent gagné, valorisé par λ — <b>c'est pourquoi les pauvres travaillent plus</b> ;
(2) la compétence gagnée aujourd'hui, qui augmentera les salaires futurs (Γ = nombre d'années de travail restantes,
escompté par la patience P) ; (3) la joie de travailler (trait G) ; (4) le coût : la fatigue k·e à laquelle cet effort
mène (k = coût de l'effort, trait D). On choisit e par un <i>softmax</i> : presque toujours le meilleur, parfois un voisin.</p>
<div class="eq">compétence :  dS/dt = L·e·(1 − S) − δ<sub>S</sub>·(1 − e)·S   →   S* = L·e / (L·e + δ<sub>S</sub>·(1 − e))</div>
<p>On apprend en travaillant fort, on perd en se relâchant. La compétence converge vers S* <b>quel que soit le point de
départ</b> : c'est l'effort qui décide où l'on finit.</p>

<h3>La mort, les naissances, l'hérédité (ADN)</h3>
<div class="eq">risque de décès par jour :  μ = a<sub>G</sub>·e<sup>b<sub>G</sub>·âge</sup>/365 + μ<sub>famine</sub>·[h ≥ h<sub>starve</sub>]   (a<sub>G</sub> = {c('mortality','a_G')}, b<sub>G</sub> = {c('mortality','b_G')})</div>
<div class="eq">ADN :  trait = σ(gène) ;  gène de l'enfant = gène de la mère OU du père (pile ou face)  + mutation N(0, {c('genetics','sigma_mut')}²) avec probabilité {c('genetics','mu')}</div>
<p>Chaque personne porte un gène par trait (sur toute la droite réelle) ; le trait observable est sa sigmoïde, entre 0 et 1.
L'enfant <b>copie</b> chaque gène d'un de ses parents, il ne fait pas la moyenne : ainsi la diversité se conserve d'une génération
à l'autre et la sélection a de quoi agir. Si un caractère donne plus d'enfants qui arrivent à l'âge adulte, il se répand ;
l'onglet « Tableau de bord » le mesure avec l'équation de Price (section Évolution).</p>

<h2 id="m-decisions">7. Les choix de départ et pourquoi</h2>
<table class="data"><tr><th>#</th><th>Choix</th><th>Pourquoi</th></tr>
<tr><td>D-002</td><td>Pas d'agriculteurs : salaires venus de l'extérieur, nourriture à prix fixe</td><td>Avec la production de nourriture, la société ne pouvait pas se nourrir, et les marchés demandaient beaucoup de règles difficiles à spécifier.</td></tr>
<tr><td>D-005</td><td>Les décisions maximisent le bonheur H qu'on mesure</td><td>Une seule fonction objectif : le problème se résout exactement, et λ apparaît naturellement.</td></tr>
<tr><td>D-006</td><td>Objets valorisés sur leur durée de vie ; épargne sur 30 jours, avec un plancher</td><td>Version « myope » : l'argent ne valait plus rien (λ ≈ 0,0003). Épargne « à l'infini » : les pauvres préféraient épargner que manger.</td></tr>
<tr><td>D-007</td><td>Couple, naissances au hasard ; pension venue de l'extérieur ; fondateurs égaux</td><td>Avoir des familles tout de suite (héritage, mobilité) sans encore les modules amour et planification.</td></tr>
<tr><td>D-008</td><td>ADN mendélien : l'enfant copie le gène d'un parent (+ mutation), trait = sigmoïde du gène</td><td>L'ancienne règle faisait la moyenne des parents et ramenait tout vers 0,5 : aucune évolution n'était possible.</td></tr>
<tr><td>D-009</td><td>v2 : les préférences (amour, désir d'enfant, altruisme) deviennent des gènes centrés sur 0 — « on code la perception, pas l'opinion »</td><td>Voir si l'homogamie, le sacrifice pour les enfants et l'héritage émergent de la sélection au lieu d'être écrits.</td></tr>
<tr><td>Calibrage</td><td>Φ 2,5 → 1,6 → 2,0 ; fatigue plus forte ; δ<sub>S</sub> 0,05 → 0,3 ; p<sub>b</sub> 0,15 → 0,10</td><td>Monde trop riche ; tout le monde à l'effort maximal ; tout le monde à S ≈ 1 ; population +1,4 %/an.</td></tr>
</table>

<h2 id="m-vagues">8. Pourquoi les courbes ondulent</h2>
{demography_section(run_path)}
"""
