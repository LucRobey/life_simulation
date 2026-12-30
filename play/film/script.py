"""The storyboard: from the facts of story.py to a list of scenes the page can draw, with every caption timed for reading.

A scene = {kind, dur, captions: [{at, to, text}], ...what the page needs}. Numbers in captions are always formatted from the facts.
"""
from __future__ import annotations

from story import month

RATE = 17              # characters read per second, a calm pace
PACE = 0.86            # stretches every silence and every hand-set duration
FULL = [162, 100, 5.75]           # the camera on the whole island (x, y, px per unit)


def secs(text: str) -> float:
    return max(2.2, 0.9 + len(text.replace("\n", " ")) / RATE)


def say(*items, start=0.7, gap=0.25):
    """Captions one after the other. An item is a text, a number (a silence of that many seconds) or (text, seconds)."""
    t, out = start, []
    for it in items:
        if isinstance(it, (int, float)):
            t += it * PACE
            continue
        text, d = (it[0], it[1] * PACE) if isinstance(it, tuple) else (it, secs(it))
        out.append({"at": round(t, 2), "to": round(t + d, 2), "text": text})
        t += d + gap
    return out, round(t, 2)


def nth(n: int) -> str:
    return f"{n:,}" + ("th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


NUM = "zero one two three four five six seven eight nine ten eleven twelve".split()
TENS = {20: "twenty", 30: "thirty", 40: "forty", 50: "fifty", 60: "sixty", 70: "seventy", 80: "eighty", 90: "ninety"}
TEEN = "thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()


def words(n: int) -> str:
    if n < 13:
        return NUM[n]
    if n < 20:
        return TEEN[n - 13]
    if n < 100:
        return TENS[n // 10 * 10] + (f"-{NUM[n % 10]}" if n % 10 else "")
    return f"{n:,}"


def Cap(s: str) -> str:
    return s[0].upper() + s[1:]


def build(f: dict) -> dict:
    n, he, his, him, He, His = (f["name"], "he", "his", "him", "He", "His") if f["he"] else (f["name"], "she", "her", "her", "She", "Her")
    child = "boy" if f["he"] else "girl"
    P, top, st, S = f["hero"], f["top"], f["start"], []
    lost = f["lost"]
    t0 = lost[0]["t"]
    age0 = int(t0 - f["born"])
    lines = {str(P): n, **{str(q["id"]): q["name"] for q in lost}, **{str(k["id"]): k["name"] for k in f["kids"]}}

    # ---------------------------------------------------------------- 1. the hook
    losing = "family" if {"mother", "father"} <= {q["role"] for q in lost} else " and ".join(q["role"] for q in lost[:2])
    cap, end = say((f"This {child} is about to lose {his} {losing}.", 3.3), ("One day, " + he + " will be the richest\nperson on the island.", 3.7), "Nobody wrote this story.\nIt came out of a few equations.", start=0.5)
    hook = {"id": "hook", "asBefore": True, "kind": "village", "years": [[0, t0 - 0.12], [end + 0.6, t0 - 0.06]], "night": [[0, 0.92], [1, 0.92]], "snow": [[0, 0.8], [1, 0.8]], "home": True, "showLine": True,
            "cam": [[0, str(P), 118, 0.6, 0.5], [4.4, str(P), 92, 0.8, 0.9], [end + 1.4, str(P), 34, 1, 2.4]], "follow": [P], "tags": False, "captions": cap, "dur": end + 0.6}
    S.append(hook)

    # ---------------------------------------------------------------- 2. the title
    S.append({"id": "title", "kind": "title", "years": [[0, 0.99], [6, 1.0]], "cam": [[0, 162, 92, 4.3], [6.2, 162, 94, 4.9]], "dur": 5.8, "fade": 1.1,
              "lines": [{"text": f"The {child} and the hill", "at": 1.0, "y": 190, "size": 128, "dark": True}, {"text": "a true story from a simulated island", "at": 1.9, "y": 262, "size": 48, "dark": True}], "captions": []})

    # ---------------------------------------------------------------- 3. the rules
    cap, end = say((f"I put {f['pop']['n0']} people on an island.", 2.8), ("Each day, a few small rules decide\nwhat everyone does.", 7.2), ("After that, I touched nothing.", 3.2), start=0.6)
    at = cap[1]["at"]
    signs = [("Hunger", "¼ more\nevery morning", "loaf"), ("Work", "pay grows with\neffort and skill", "tool"), ("Love", "both must\nsay yes", "heart"), ("Children", "likelier if joy\noutweighs cost", "child"), ("Age", "risk of death ×2\nevery 8 years", "grave")]
    S.append({"id": "rules", "kind": "rules", "years": [[0, 1.0], [end, 1.3]], "cam": [[0, 162, 94, 4.9], [2.8, 162, 98, 6.2], [end, 162, 98, 6.6]], "first": at, "seasons": False,
              "signs": [{"word": a, "eq": b, "icon": c, "at": at + 0.3 + i * 1.05} for i, (a, b, c) in enumerate(signs)], "captions": cap, "dur": end + 0.2})

    # ---------------------------------------------------------------- 4. the years pass, a child is born
    born = f["born"]
    cap, end = say(("The land is generous. Bread is cheap.\nThe village grows.", 4.2), 1.2, (f"In year {int(born)}, {n} is born.", 3.6), start=0.8)
    b = cap[1]["at"]
    S.append({"id": "growth", "kind": "village", "years": [[0, 1.3], [0.6, 1.4], [b, born - 0.15], [b + 1.6, born + 0.3], [end + 0.8, born + 0.42]], "clock": True, "seasons": True, "seasonMix": [[b + 0.2, 0], [b + 2.0, 1]],
              "cam": [[0, *FULL], [b - 1.9, *FULL], [b + 0.9, str(P), 50, 0, 1], [end + 0.8, str(P), 60, 0, 0.8]], "follow": [P], "home": True, "showLine": True, "captions": cap, "dur": end + 0.6})

    # ---------------------------------------------------------------- 5. the year of the losses, each on its day
    cap, keys, t = [], [[0, t0 - 0.12]], 0.6

    def add(text, d=None):
        nonlocal t
        d = d * PACE if d else secs(text)
        cap.append({"at": round(t, 2), "to": round(t + d, 2), "text": text})
        t += d + 0.25
    add(f"Year {int(t0)}. {n} is {words(age0)}.", 2.8)
    B, small, part = f.get("budget"), None, None
    FADE = 0.012                                                        # years a soul takes to rise; the clock nearly stops for it
    clear, hush = [[0, 0]], []

    def dies(t, when, wait=1.0, last=2.0):                              # the caption has begun; `wait` later comes the day, then the clock crawls until it is over
        when = round(when, 2)                                           # the day as world.json knows it
        keys.extend([[round(t + wait - 0.25, 2), when - 0.003], [round(t + wait + last, 2), when + FADE + 0.001]])
        return t + wait + last

    for i, q in enumerate(lost):
        if q["role"] in ("sister", "brother") and q["hunger"] and f["split"]:
            small = q
            g = q.get("guardian")
            if g:
                over = dies(t, g["t"], 1.2, 1.7)
                add(f"In {month(g['t'])}, the {'woman' if g['woman'] else 'man'} who took {'her' if q['role'] == 'sister' else 'him'} in dies.", 4.2)
                t = max(t, over + 0.2)
            clear += [[t - 0.2, 0], [t + 1.4, 1]]                       # the street empties around the child
            over = dies(t, q["t"], 2.4, 2.4)
            hush.append(round(t + 2.4, 2))
            add(f"In {month(q['t'])}, {q['name']} starves too.", 3.6)
            t = over + 0.9                                              # nobody speaks
            keys.append([t + 4, q["t"] + 0.03])
            add(f"{'She' if q['role'] == 'sister' else 'He'} was {words(q['age'])}.", 3.6)
            continue
        over = dies(t, q["t"], 0.9, 1.9)
        add(f"In {month(q['t'])}, {his} {q['role']} {'starves' if q['hunger'] else 'dies'}.", 3.2)
        t = max(t, over + 0.15)
        if i == 0 and B:
            add(f"Alone with {words(B['mouths'] - 1)} small children to care for,\n{his} father earns {B['earns']:.2f} coins a day." if lost[1]["role"] == "father" else f"Alone with {words(B['mouths'] - 1)} small children,\n{his} mother earns {B['earns']:.2f} coins a day.")
            add(f"Bread for {words(B['mouths'])} costs {B['bread']:.2f}.", 3.2)
        if q["role"] in ("father", "mother") and i > 0 and f["split"]:
            t += 0.5
            part = t
            keys += [[t + 0.2, q["t"] + FADE + 0.002], [t + 2.8, q["t"] + 0.16]]
            add("The children are sent to different homes.", 3.8)
    cam = [[0, str(P), 64, 0.4, 0.4]]
    if part and small:
        cam += [[part, str(P), 60, 0.2, 0.4], [part + 1.7, str(small["id"]), 27, 0, 2], [part + 3.2, str(small["id"]), 28, 0, 2], [part + 5.0, str(small["id"]), 60, 0, 0.6]]
    cam.append([t + 1.0, str((small or {"id": P})["id"]), 84, 0, 0.7])
    S.append({"id": "losses", "kind": "village", "years": keys, "seasons": True, "home": True, "hunger": True, "fadeYears": FADE, "smoke": False, "clear": clear, "hold": [small["id"]] if small else [], "hush": hush,
              "follow": [P] + [q["id"] for q in lost], "showLine": True, "cam": cam, "captions": cap, "dur": t + 0.5})

    # ---------------------------------------------------------------- 6. the parade: from the bottom to the top
    y0, sec = st["year"], f["second"]
    cap = [("Every year, line everyone up,\nfrom the poorest to the richest.", None), (f"At {words(st['age'])}, {n} stands {nth(st['pos'][0])} of {st['pos'][1]}.", 3.6)]
    if f["leave"]:
        cap.append((f"{He} leaves home with no money,\njust belongings worth {float(f['leave']['goods'].split('=')[1]):.0f} coins." if f["leave"]["coins"] < 0.5 else f"{He} leaves home with {f['leave']['coins']:.0f} coins.", 3.0))
    if f["effort"] > 0.97:
        cap.append((f"{He} works. As hard as a person can,\nevery single year.", 4.4))
    k_work = len(cap) - 1
    if sec:
        cap.append((f"At {words(sec['age'])}, only one person owns more.", 3.8))
    M = f["mate"]                                                       # an inheritance made the last step: say so
    if M:
        cap += [(f"{He} shares {his} home with {M['name']}{', a ' + ('widow' if M['woman'] else 'widower') if M['widowed'] else ''}.", 3.8), (f"When {'she' if M['woman'] else 'he'} dies, everything is {'his' if f['he'] else 'hers'}.", 3.6), ("The richest. And alone." if top["alone"] else "Now nobody owns more.", 3.2)]
    else:
        cap.append((f"At {words(top['age'])}, nobody does." if sec else f"At {words(top['age'])}, nobody owns more.", 3.8))
    cap, end = say(*[(a, b) if b else a for a, b in cap])
    c_go, c_top = cap[2]["at"], cap[-1]["at"]
    ks = [[0, y0 - 0.5], [c_go + 0.6, y0 + 1.0], [cap[k_work]["to"], (sec["year"] if sec else (y0 + top["year"]) / 2) + 1.0]]
    if sec:
        ks.append([cap[k_work + 1]["to"] - 0.6, sec["year"] + 1.05])
    if M:
        a = cap[-3]["at"]
        ks += [[a + 0.4, M["from"]], [a + 1.6, M["from"] + 1.4], [cap[-2]["at"] + 0.5, M["to"] - 0.05], [cap[-2]["at"] + 1.7, M["to"] + 0.35], [c_top + 0.2, top["year"] + 1.0]]
    else:
        ks.append([c_top + 0.5, top["year"] + 1.0])
    ks.append([end + 0.8, top["year"] + 1.2])
    S.append({"id": "climb", "kind": "parade", "years": ks, "hero": P, "mate": M, "clock": True, "captions": cap, "dur": end + 0.5})

    # ---------------------------------------------------------------- 7. what it felt like, and why
    own, feel, m = f["series"]["own"], f["series"]["feel"], top["year"] - y0
    times = round(top["wealth"] / st["wealth"])
    low = top["H"] <= f["lowestH"] + 0.02
    why = f"{He} is tired. And " if f["effort"] > 0.9 else ""
    cap, end = say((f"{He} now owns {words(times)} times more\nthan at {words(st['age'])}.", 4.6), (f"And {he} is about as unhappy\nas {he} has ever been." if low else f"Yet {he} is not happier.", 3.2),
                   (f"{why}{round(100 * top['happier'])} adults\nin 100 are happier than {he} is.", 4.4), start=0.5)
    flags = [{"i": round(M["from"] - y0 - 1, 2), "text": f"{M['name']} moves in"}, {"i": round(M["to"] - y0 - 1, 2), "text": f"{M['name']} dies", "left": True}] if M else []
    S.append({"id": "twin", "kind": "twin", "own": own[:m + 1], "feel": feel[:m + 1], "he": f["he"], "name": n, "age0": st["age"], "walk": [0.3, cap[1]["at"] + 0.6], "flags": flags,
              "crowd": {"at": cap[2]["at"] - 0.2, "levels": f["crowd"]["levels"], "below": 100 - round(100 * top["happier"])}, "captions": cap, "dur": end + 0.2})
    K, a = f["series"]["K"][:m + 1], f["series"]["a"][:m + 1]
    cap, end = say((f"Why? A mind weighs what it has\nagainst what it is used to.", 4.2), (f"More money tips the scale…", 2.6), ("…for a while. Then you get used to it.", 3.6), (f"Poor or rich, it reads almost the same.", 3.4), start=0.5)
    S.append({"id": "scale", "kind": "scale", "have": K, "used": a, "she": not f["he"], "name": n, "age0": st["age"], "eq": cap[0]["at"] + 0.5,
              "index": [[0, 0], [cap[0]["to"] - 0.3, 0.02], [cap[1]["to"] - 0.3, 1.25], [cap[2]["at"] + 0.4, 1.8], [cap[2]["to"] + 0.2, max(6, m - 1.2)], [cap[3]["at"] + 0.8, m]], "captions": cap, "dur": end + 0.3})

    # ---------------------------------------------------------------- 8. the family
    kids = f["kids"]
    k0, aft, bef = kids[0], f["after"], f["before"]
    what = " and ".join(k["name"] for k in kids[:2]) if len(kids) <= 2 else f"{words(len(kids))} children"
    kind = ("Two daughters" if all(k["girl"] for k in kids) else "Two sons" if not any(k["girl"] for k in kids) else "Two children") if len(kids) == 2 else None
    cut = round(100 * (1 - aft["wealth"] / bef["wealth"]))
    since = aft["year"] - f["happier_than_since"]
    cap, end = say((f"Then, at {words(int(k0['t'] - f['born']))}, {he} becomes a {'father' if f['he'] else 'mother'}{' again' if f['all_kids'] > len(kids) else ''}.", 3.4), (f"{kind}: {what}." if kind else f"{Cap(what)}.", 3.4),
                   f"Shared by {words(aft['home'])}, each one's share\nfalls by {cut} %.", f"And {he} is happier than {he} has been\nin {words(since)} years." if since >= 5 else f"And {he} is happier.", start=0.8)
    S.append({"id": "family", "kind": "village", "years": [[0, k0["t"] - 0.25], [cap[0]["at"] + 0.4, k0["t"] - 0.02], [cap[1]["at"], k0["t"] + 0.25], [cap[1]["to"], kids[-1]["t"] + 0.2], [end + 1, aft["year"] + 1.0]], "season": [[0, 0.24], [end + 1, 0.7]], "seasonMix": [[0, 1], [1, 1]], "smoke": False, "home": True, "showLine": True,
              "follow": [P] + [k["id"] for k in kids[:3]], "cam": [[0, str(P), 52, 0.6, 0.8], [end + 1, str(P), 70, 0.6, 0.6]], "captions": cap, "dur": end + 0.9})

    # ---------------------------------------------------------------- 9. the hill
    Y, pr = f["years"], f["price"]
    r1, r2 = (round(10 * v) for v in f["starved"]["rate"])
    cap, end = say((f"{n} was not the only one\nwho wanted children.", 3.6), (f"This is the price of one day of bread,\nyear after year.", 4.4), 1.6, ("I wrote one rule: more people, dearer bread.\nNobody chose this hill.", 5.6), 0.9, (f"At the end, {pr['end']:.2f}. Three times more." if abs(pr["end"] / pr["start"] - 3) < 0.06 else f"At the end, {pr['end']:.2f}.", 3.6),
                   (f"Each stone is a person who starved. {f['starved']['first']} in the\nfirst {f['starved']['half']} years. {f['starved']['second']} in the next {Y - f['starved']['half']}.", 5.8), (f"The crowd grew too. But of every 1,000 people,\n{r1} starved in ten years. Then {r2}.", 5.6), (f"So what is this hill made of?", 3.0), 2.0, ("People.", 2.8), (f"The land does not grow. Every birth makes\nbread a little dearer for everyone.", 6.4), ("They are climbing a hill\nmade of themselves.", 4.6), start=0.7)
    c = [q["at"] for q in cap]                                          # 0 children, 1 the price, 2 the rule, 3 three times, 4 the stones, 5 per 1,000, 6 made of?, 7 people, 8 the land, 9 themselves
    run, far, whole = c[3], [Y / 2 + 2, 0.72, 0.93], [Y / 2, 1.04, 0.9]
    S.append({"id": "hill", "kind": "hill", "years": [[0, 9], [c[1] + 0.6, 14], [run + 0.4, Y - 0.001], [end + 9, Y - 0.001]], "clock": True, "clockOff": c[7] - 0.4, "graves": [[0, 1], [1, 1]],
              "cue": {"walk": c[1], "top": c[3], "ask": c[6], "open": c[7]},
              "cam": [[0, [13, 0.56, 1.9]], [c[1] + 0.8, [16, 0.56, 1.8]], [c[1] + 4.2, [48, 0.72, 1.5]], [run - 1.0, [Y - 32, 1.2, 1.35]], [c[4] + 0.6, [Y - 34, 1.18, 1.3]], [c[4] + 4.0, far], [c[6] + 0.6, far], [c[7] - 0.2, [Y * 0.6, 0.62, 2.1]], [c[7] + 1.6, [Y * 0.61, 0.62, 2.15]], [c[8] + 0.7, whole], [end + 2, [Y / 2, 1.04, 0.88]]],
              "reveal": [[0, 0], [c[6] + 1.4, 0], [c[7] + 0.1, 1]], "equation": {"at": c[8] + 0.2, "to": end + 3, "years": [[c[8] + 1.7, 0], [c[8] + 4.9, Y]]}, "captions": cap, "dur": end + 0.6})

    # ---------------------------------------------------------------- 10. old age
    last = f["last"]
    ra = pr["died"] / pr["born"]
    happy = last["H"] > top["H"] + 0.05
    cap, end = say((f"{n} grows old. Bread now costs {'more' if ra > 2.05 else ''}\n{'than twice' if ra > 2.05 else 'twice' if ra > 1.9 else f'{ra:.1f} times'} what it did at {his} birth.", 4.6), (f"At {words(int(last['year'] + 1 - f['born']))}, {he} stands {nth(last['pos'][0])} of {last['pos'][1]}.\n" + (f"Almost back where {he} began." if last["pos"][0] > 0.8 * last["pos"][1] else ""), 4.0),
                   *([(f"And yet: happier than when\n{he} was the richest.", 3.3)] if happy else []), (f"Then {he} dies.", 2.4), start=0.6)
    yb = aft["year"] + 1
    S.append({"id": "old", "kind": "parade", "years": [[0, yb], [cap[1]["at"] + 0.3, last["year"] + 1], [end + 9, last["year"] + 1]], "hero": P, "zoom": [[0, 1], [cap[2]["at"] - 0.3, 1], [cap[-1]["at"] + 0.3, 2.1]], "dies": cap[-1]["at"] + 0.9, "clock": True, "captions": cap, "dur": end + 0.7})

    # ---------------------------------------------------------------- 11. what the island remembers
    R = f["ranks"]
    cap, end = say((f"Around forty, {n} was richer\nthan {round(100 * R['hero'])} people in 100.", 3.4), (f"At the same age, {his} {'daughters' if all(s == 0 for _, s in R['kids']) else 'children'} stood here.", 2.8), (f"{His} grandchildren, here.", 2.4),
                   (f"And in year {Y}, everyone alive\nwho descends from {him}.", 3.6), ("The fortune was forgotten\nin one generation." if R["hero"] > 0.8 and max(r for r, _ in R["kids"]) < 0.6 else "The years had shuffled them all.", 3.2), start=0.5)
    a = [q["at"] for q in cap]
    groups = [("", [[R["hero"], 1 if f["he"] else 0]], a[0], a[1] - 0.2, 12), (f"{His} {'daughters' if all(s == 0 for _, s in R['kids']) else 'children'}", R["kids"], a[1], a[2] - 0.2, 11), (f"{His} grandchildren", R["grand"], a[2], a[3] - 0.2, 11),
              (f"{len(R['living'])} living descendants", R["living"], a[3], None, 9)]
    S.append({"id": "forget", "kind": "parade", "years": [[0, Y - 0.01], [1, Y - 0.01]], "still": True, "captions": cap, "dur": end + 0.5,
              "people": [{"label": g[0], "ranks": [r for r, _ in g[1]], "sex": [s for _, s in g[1]], "at": g[2], **({"off": g[3]} if g[3] else {}), "k": g[4]} for g in groups]})

    # ---------------------------------------------------------------- 12. the lights
    small = next((q for q in lost if q["hunger"] and q["role"] in ("sister", "brother")), None)
    cap, end = say((f"But tonight, {len(f['living'])} of the {f['people_end']} people\non the island carry a little of {him}.", 5.0), *([(f"And nobody is left who remembers\n{small['name']}. Except you.", 5.2)] if small else []), start=1.2)
    S.append({"id": "lights", "kind": "village", "years": [[0, Y - 0.02], [end, Y]], "night": [[0, 0.25], [2.2, 1], [end + 9, 1]], "glow": True, "line": f["living"], "color": "line", "cam": [[0, 162, 100, 7.4], [end + 1, 162, 100, 5.6]], "captions": cap, "dur": end + 0.4, "fade": 1.0})
    S.append({"id": "end", "kind": "title", "years": [[0, Y], [9, Y]], "night": [[0, 1], [1, 1]], "glow": True, "line": f["living"], "color": "line", "cam": [[0, 162, 100, 5.6], [8.5, 162, 88, 3.1]], "dur": 9.0, "fade": 0.5, "captions": [],
              "lines": [{"text": "I wrote the rules.", "at": 0.5, "y": 170, "size": 92}, {"text": "They wrote the rest.", "at": 2.0, "y": 280, "size": 92},
                        {"text": f"Life Sim · seed {f['seed']} · {f['pop']['n0']} people, {Y} years · every number is from the run, only the names are invented", "at": 3.8, "y": 1000, "size": 32}]})

    for s in S:
        s["dur"] = round(s["dur"], 2)
    return {"title": f"The {child} and the hill", "lines": lines, "hunger": {str(k): v for k, v in B["hunger"].items()} if B else {}, "hungerFrom": B["from"] if B else 0, "scenes": S, "total": round(sum(s["dur"] for s in S), 2)}
