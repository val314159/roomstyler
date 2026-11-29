ROOM_TYPES = {
    "living_room": "living room",
    "bedroom": "bedroom",
    "dining_room": "dining room",
    "home_office": "home office",
}

STYLES = {
    "scandinavian": "warm contemporary Scandinavian",
    "modern": "clean contemporary modern",
    "farmhouse": "modern farmhouse",
    "minimalist": "minimalist luxury",
    "coastal": "light coastal",
}

FURNISHING = {
    "minimal": (
        "Use only essential furniture. Keep generous open floor space and a clean, uncluttered feel."
    ),
    "balanced": (
        "Create a comfortably furnished room with natural spacing, believable walking paths, and tasteful decor."
    ),
    "full": (
        "Create a fully furnished and styled room with layered decor and accessories, while avoiding clutter."
    ),
}


def build_prompt(room_type: str, style: str, furnishing: str, custom_notes: str) -> str:
    room = ROOM_TYPES.get(room_type, "room")
    style_text = STYLES.get(style, "contemporary")
    furnishing_text = FURNISHING.get(
        furnishing,
        "Create a comfortably furnished room with realistic spacing and tasteful decor.",
    )
    notes = custom_notes.strip()
    extra = f" Additional instructions: {notes}" if notes else ""

    return (
        f"Virtually stage this empty {room} for a premium real estate listing. "
        f"Use a {style_text} interior design style. "
        f"{furnishing_text} "
        f"Add realistic furniture, decor, and lighting accents appropriate for a {room}. "
        f"Furniture must have realistic scale, natural placement, correct perspective, and believable contact shadows. "
        f"Preserve the EXACT existing architecture, walls, windows, doors, ceiling, flooring, built-ins, and camera viewpoint. "
        f"Do not alter the structure of the room. Produce a photorealistic professional real estate photograph.{extra}"
    )


