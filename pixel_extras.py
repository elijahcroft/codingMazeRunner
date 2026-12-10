"""✨ Extras: the little-used add-ons stay out of sight until they're useful.

A student sees an extra when the teacher's ✨ Extras switch is on, or when that student has
used it before (nobody loses a thing they already had). The 🎬 Free stage also shows by
itself once every mission is finished, as the next thing to do. Nothing is deleted or
locked here: this only says which buttons the page shows."""

EXTRAS = ("toy", "show_off", "fewer", "free", "try")


def extras_used(entry):
    """Which extras this student has already used."""
    return {"toy": bool(entry.get("toy_code")),
            "show_off": bool(entry.get("show_offs")),
            "fewer": "done" in (entry.get("fewer") or {}).values(),
            "free": bool(entry.get("free_runs") or entry.get("free_shows")),
            "try": bool(entry.get("tried_line"))}


def extras_view(entry, on, all_done=False):
    """{extra: shown or not} for one student. on = the teacher's ✨ Extras switch."""
    used = extras_used(entry)
    view = {name: bool(on or used[name]) for name in EXTRAS}
    view["free"] = view["free"] or bool(all_done)
    return view
