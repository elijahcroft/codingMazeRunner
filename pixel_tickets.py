"""🎟️ Golden tickets: one for every mission finished beyond what the lesson asks for.

With 📚 Lesson time on, each NEW mission after the needed number pays a ticket. With it off,
each new mission after the 2nd that day does. Replays never count. Tickets are kept on the
student's pixel entry (entry["tickets"]) and only the 🎟️ Ticket booth in the Shop takes them:
golden things to wear that coins can't buy (pixel_items.py, the things with "tickets").

Other parts of the game hand out tickets with ticket_give(entry, n, why)."""
import pixel_items

TICKET_FREE_MISSIONS = 2      # with Lesson time off: new missions in a day before tickets start
TICKET_LOG = 10               # how many of the newest "why" lines are kept
# 🎟️ The Ticket booth: {thing: how many tickets}. Bought once, worn like anything else.
TICKET_SHOP = {key: item["tickets"] for key, item in pixel_items.GIFTS.items() if item.get("tickets")}


def ticket_give(entry, n, why):
    """Gives a student n golden tickets. entry = their pixel entry dict; why = a few plain words
    (kept in a short list, newest last). Returns how many tickets they have now."""
    n = max(0, int(n))
    entry["tickets"] = entry.get("tickets", 0) + n
    if n:
        entry["tickets_won"] = entry.get("tickets_won", 0) + n
        log = entry.setdefault("ticket_log", [])
        log.append([str(why)[:60], n])
        del log[:-TICKET_LOG]
    return entry["tickets"]


def ticket_to_go(lesson, missions_today):
    """New missions still to finish before the next ticket (1 = the very next one pays).
    lesson = {"done", "need"} while this student is in a lesson, else None."""
    if lesson:
        return max(1, lesson["need"] - lesson["done"] + 1)
    return max(1, TICKET_FREE_MISSIONS - missions_today + 1)


def ticket_mission(entry, lesson, missions_today):
    """Call once for each NEW mission, after it has been counted (in lesson["done"] and in
    missions_today). Pays a ticket if it was beyond what's needed.
    Returns {"won": 0 or 1, "have": tickets now, "to_go": new missions to the next ticket}."""
    won = int(lesson["done"] > lesson["need"] if lesson else missions_today > TICKET_FREE_MISSIONS)
    if won:
        ticket_give(entry, 1, "an extra mission")
    return {"won": won, "have": entry.get("tickets", 0), "to_go": ticket_to_go(lesson, missions_today)}


def ticket_buy(entry, key):
    """Buys a thing at the Ticket booth. {"ok": True, "tickets": left} or {"error": plain words}."""
    price = TICKET_SHOP.get(key) if isinstance(key, str) else None
    if not price:
        return {"error": "bad"}
    name = pixel_items.GIFTS[key]["name"]
    if key in entry["gifts"]:
        return {"error": f"You already have the {name}. Put it on in 🧢 Me."}
    have = entry.get("tickets", 0)
    if have < price:
        more = price - have
        return {"error": f"The {name} costs {price} 🎟️. You need {more} more golden ticket{'' if more == 1 else 's'}. "
                         "Finish an extra mission to win one!"}
    entry["tickets"] = have - price
    entry["gifts"].append(key)
    return {"ok": True, "tickets": entry["tickets"], "name": name}
