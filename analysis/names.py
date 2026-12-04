"""Names of the people of a run (docs/APP.md 9.3): labels only, they never enter the model.

Deterministic, nothing stored:
- first name: from a list of at least 200 per sex (sex 0 = woman, 1 = man, src/lifesim/state.py),
  index = hash(run seed, person id);
- surname: each founder (id < n0) gets one from a list of at least 400, index = hash(run seed,
  founder id) (a numeric suffix " II", " III"... when two founders draw the same name, so two
  lines never share a surname); a child takes the surname of its founder line: the father's
  line, else the mother's (`lines`), the rule of the old village replay.

    first_name(seed, pid, sex) -> str
    lines(mother, father, n0) -> line[i] = the founder of i's line (numpy arrays indexed by id)
    Names(seed, sex, mother, father, n0).of(pid) -> "Rosa Varga"
"""
from __future__ import annotations

import hashlib

import numpy as np

WOMEN = """Ada Adela Agnes Aida Aiko Alba Alda Alice Alma Amara Amelia Ana Anais Andrea Anja Anna Annika
Antonia Ariana Astrid Aurora Ayla Beatriz Bella Berit Bianca Blanca Brigid Bruna Camila Carla Carmen Cecilia
Celia Chiara Clara Claudia Cora Dagny Dalia Daria Delia Diana Dora Edith Elena Eliza Ella Elsa Elvira Emilia
Emma Erika Esme Estela Esther Eva Fatima Felicia Fiona Flora Freya Frida Gabriela Gemma Greta Gwen Hana Hanna
Helena Helga Hilda Ida Ilona Ines Ingrid Irene Iris Isabel Isla Ivana Jana Jasmin Joana Josefa Judit Julia
Juna Karin Katja Kira Klara Lara Laura Layla Lea Leila Lena Lia Liana Lidia Lila Lina Linnea Livia Lola Lucia
Luisa Luna Lydia Mabel Magda Maia Malin Mara Marta Maya Mei Mila Mira Miriam Moira Nadia Naomi Nara Nell Nina
Noor Nora Olga Olivia Paula Petra Pia Priya Rada Rahel Rania Rebeca Rhea Rita Romy Rosa Rosalind Ruth Sabina
Salma Sana Sara Selma Signe Silvia Sina Sofia Sonja Stella Susana Talia Tamara Tara Tea Thea Tilda Tove Una
Ursula Valeria Vanda Vera Vesna Viola Wanda Wilma Xenia Yara Yasmin Yoko Yuna Zara Zelda Zoe Zofia Zora Agata
Alina Asha Bettina Calla Dunja Edda Fenna Gilda Halina Ilse Jolanda Kaja Leonie Marit Neve Odile Perla Reka
Saskia Tekla Vilma Wenke Ylva Zita""".split()

MEN = """Aaron Abel Adam Adrian Ahmed Aidan Akira Alan Albert Aldo Alex Alfred Ali Amir Anders Andre Anton
Arlo Arne Arthur Arvid Axel Basil Benedek Benno Bernard Bjorn Boris Bruno Caio Carl Carlos Casimir Cyril
Dario David Davor Dean Denis Diego Dmitri Duncan Edgar Edmund Eduardo Elias Emil Enzo Erik Ernst Esteban
Ewan Fabian Felix Ferenc Filip Finn Florian Frank Gabriel Gaspar Georg Gideon Goran Gregor Gustav Hamid Hans
Harald Hector Henrik Hugo Ian Igor Ilya Imre Isak Ivan Jakob Jamal Janos Jasper Javier Jens Joel Johan
Jonas Jorge Josef Julian Kai Karel Karim Kaspar Kenji Kian Klaus Kofi Konrad Lars Leo Leon Levi Liam Linus
Lorenzo Luca Lucas Ludwig Luis Magnus Malik Marco Marek Mario Marius Mateo Matias Max Milan Milo Mikko Moritz
Nabil Nando Nicolas Niko Nils Noah Noel Olaf Oleg Omar Oscar Otto Pablo Paolo Pavel Pedro Per Peter Piet
Rafael Rami Raoul Rasmus Ravi Remi Rico Robin Roman Rory Rui Rune Ruben Rufus Said Samir Samuel Sander Sasha
Sebastian Sergei Silas Simon Soren Stefan Sven Tariq Teo Theo Thomas Tibor Timo Tobias Tomas Ugo Uriel Valter
Vasco Victor Viggo Viktor Vince Walter Wim Xavier Yannick Yuri Yusuf Zane Zoltan Ahti Bastian Cosmo Dorian Egon
Emeric Falk Gunnar Hakon Ilian Jarek Kasimir Lukas Matteo Nestor Orfeo Pascal Quentin Reinhold Severin Tancred
Ulrich Vidar Wolf""".split()

SURNAMES = """Abbas Acosta Adler Aguilar Ahlberg Alder Almeida Alves Amato Andersen Antal Aranda Arendt Arnaud
Asher Ashworth Auer Avila Baines Bakker Balogh Banerjee Baptiste Barros Bauer Baxter Becker Bellini Benson
Berg Bergman Bernal Bianchi Birch Bishop Blanco Blom Bodin Bonnet Borg Bosch Brandt Brennan Brooks Brun
Bruno Bryant Bui Burke Byrne Caldera Calvo Campos Cano Carey Caruso Castillo Castro Chen Clarke Coelho Cohen
Conti Cooper Cordero Costa Crane Cruz Dahl Dalton Danek Darby Dias Doyle Dubois Duarte Dunn Duran Eklund
Elliot Engel Erikson Esposito Estrada Evans Falk Farkas Farrell Faure Fehr Ferrari Fischer Fleming Flores
Fontaine Ford Forsberg Foster Franke Frey Fuchs Gallo Garcia Garnier Gerber Gill Gomes Gordon Graf Grant Gray
Greco Gruber Guerra Gunn Haas Hahn Hale Hall Hansen Hardy Hart Hayes Heller Henriksen Hering Hill Hoffman Holm
Horvat Howard Huber Hughes Hunt Ibarra Iglesias Ivanov Jansen Jensen Jonsson Jordan Kaiser Kane Karlsson Keller
Kelly Kemp Klein Koch Kovac Kowalski Kraus Krueger Kuhn Lamb Lang Larsen Laurent Lehmann Leon Levi Lind Lopes
Lorenz Lowe Lund Maier Malik Mancini Marin Marsh Martel Marx Mason Mayer Meier Mendes Mercier Meyer Miller
Molnar Monti Moreau Moreno Morris Moser Murphy Nagy Navarro Neumann Nielsen Noble Nolan Novak Nunes Olsen
Ortega Ortiz Otto Owen Pace Palmer Park Parker Pascal Patel Pavlov Pereira Perez Perrin Peters Petrov Pinto
Pohl Popescu Porter Pratt Price Quinn Rademacher Ramos Rao Reed Reis Renard Rey Ricci Richter Rios Rivera Roche
Rojas Romano Rosen Ross Roth Roux Russo Ryan Sachs Salo Santos Sauer Schmid Schulz Seidel Serra Shaw Silva
Simon Sousa Stark Stein Stone Strand Suarez Sullivan Svensson Szabo Tanaka Tavares Taylor Teixeira Thorne Toth
Torres Turner Ueda Unger Urban Valdez Varga Vasquez Vega Vidal Vogel Voss Wagner Walker Walsh Ward Weber Weiss
Wells West White Wolff Wood Wright Young Zamora Zeller Ziegler Zimmer Abbott Alcott Ambrose Arden Ashby Atwood
Barlow Beaumont Bertram Blackwood Bramley Calder Carver Chandler Colby Cromwell Dawson Delaney Eastman Ellery
Fairbanks Fenwick Garland Gilmore Hadley Halloway Hargrove Holloway Kendall Kingsley Langley Lockhart Marlowe
Merritt Norwood Oakley Pemberton Prescott Radley Redmond Rowley Sinclair Stanton Thatcher Underhill Wakefield
Whitlock Winslow Yardley Achterberg Bergstrom Castellano Dragomir Eriksdottir Fonseca Grimaldi Halvorsen
Ilves Jaramillo Kristiansen Lindqvist Moretti Nakamura Okafor Oyelaran Paredes Quintero Rautio Sandoval Takeda
Valente Wojcik Yilmaz Zubiri Aalto Bacci Cerny Dvorak Eskola Fiala Galli Hajek Ilic Jovanovic Kral Lazar
Mares Nemec Orlov Pajari Rusu Sorensen Tamm Ungar Virtanen Wester Albescu Brannigan Cardoso Delacroix Esquivel
Folau Grummet Hollis Iversen Juarez Kowal Lindgren Mbeki Nordin Oduya Pellegrini Rinaldi Sato Tomasi Vukovic""".split()

ORDINALS = ["", " II", " III", " IV", " V", " VI", " VII", " VIII", " IX", " X"]


def _h(*parts) -> int:
    """A stable hash of the parts (not Python's hash(), which changes between processes)."""
    return int.from_bytes(hashlib.blake2b(":".join(map(str, parts)).encode(), digest_size=8).digest(), "big")


def first_name(seed, pid: int, sex: int) -> str:
    names = WOMEN if int(sex) == 0 else MEN
    return names[_h(seed, "first", int(pid)) % len(names)]


def lines(mother: np.ndarray, father: np.ndarray, n0: int) -> np.ndarray:
    """line[i] = the founder at the top of i's line: the father's line, else the mother's
    (a person with no known parent is the top of their own line). Parents have smaller ids."""
    n = len(mother)
    line = np.arange(n)
    for p in range(n0, n):
        f, m = int(father[p]), int(mother[p])
        line[p] = line[f] if 0 <= f < p else (line[m] if 0 <= m < p else p)
    return line


def surnames(seed, n0: int) -> dict[int, str]:
    """founder id -> surname; founders that draw a taken name get " II", " III"... in id order."""
    out, seen = {}, {}
    for f in range(int(n0)):
        base = SURNAMES[_h(seed, "surname", f) % len(SURNAMES)]
        k = seen.get(base, 0)
        seen[base] = k + 1
        out[f] = base + (ORDINALS[k] if k < len(ORDINALS) else f" {k + 1}")
    return out


class Names:
    """Every name of one run. sex, mother, father: arrays indexed by person id (-1 = unknown)."""

    def __init__(self, seed, sex, mother, father, n0: int):
        self.seed, self.sex = seed, np.asarray(sex)
        self.line = lines(np.asarray(mother), np.asarray(father), int(n0))
        self.n0 = int(n0)
        self._sur = surnames(seed, n0)

    def surname(self, pid: int) -> str:
        top = int(self.line[pid]) if 0 <= pid < len(self.line) else int(pid)
        return self._sur.get(top) or SURNAMES[_h(self.seed, "surname", top) % len(SURNAMES)]

    def first(self, pid: int) -> str:
        return first_name(self.seed, pid, int(self.sex[pid]) if 0 <= pid < len(self.sex) else 0)

    def of(self, pid: int) -> str:
        return f"{self.first(pid)} {self.surname(pid)}"


def for_run(run) -> Names:
    """The Names of a load.Run (seed and n0 from meta.json; parents and sex from the logs), kept on the run."""
    got = getattr(run, "_names", None)
    if got is not None:
        return got
    meta = run.meta
    par = run.parents
    n = max(int(meta.get("n_persons_ever", 0)), 1 + max(par, default=-1))
    mother, father, sex = np.full(n, -1), np.full(n, -1), np.zeros(n, np.int64)
    for pid, (m, f) in par.items():
        mother[pid], father[pid] = m, f
    y = run.yearly
    if y and "sex" in y:
        sex[y["id"]] = y["sex"]
    nm = Names(meta.get("seed", 0), sex, mother, father, int(meta.get("n0", run.param("n0", 0)) or 0))
    run._names = nm
    return nm
