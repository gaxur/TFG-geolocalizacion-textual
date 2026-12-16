"""Plan de consultas acotadas para completar un panel de DialogueVPR."""

from itertools import chain


def focused_panel_boxes(missing):
    """Prioriza la propia celda y luego una ventana interior alrededor de ella."""
    def regions(cell, original):
        west, south, east, north = cell
        half_width, half_height = (east - west) / 2, (north - south) / 2
        core = {"west": west, "south": south, "east": east, "north": north}
        adjacent = {"west": max(original["west"], west - half_width),
                    "south": max(original["south"], south - half_height),
                    "east": min(original["east"], east + half_width),
                    "north": min(original["north"], north + half_height)}
        return core, adjacent

    boxes = [(key, *regions(cell, original)) for key, cell, original in missing]
    # Se da una oportunidad a cada celda antes de ampliar el área de alguna.
    return chain(((key, core) for key, core, _ in boxes), ((key, nearby) for key, _, nearby in boxes))


def complete_truncated_panel(candidates, cells, options, pages, *, maximum, bounds, probe):
    """Invierte las páginas libres en celdas que siguen sin una foto compatible."""
    missing = [(key, bounds(cells[key]), pages[key]["bbox"])
               for row in candidates
               if not options.get(key := row["candidate_id"])
               and pages.get(key, {}).get("status") == "partial"]
    receipts = []
    for key, bbox in focused_panel_boxes(missing):
        if len(pages) + len(receipts) >= maximum:
            break
        page, continue_network = probe(bbox)
        receipts.append({"candidate_id": key, **page})
        if not continue_network:
            break
    return receipts
