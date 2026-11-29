STYLES = {
    "scandinavian": "Scandinavian: light oak, soft neutrals, uncluttered furniture",
    "midcentury": "mid-century modern: walnut furniture, clean lines, warm accents",
    "farmhouse": "modern farmhouse: natural wood, warm whites, comfortable rustic furnishings",
}


def edit_prompt(style):
    if style not in STYLES:
        raise ValueError(f"Unknown style: {style}")
    return (
        f"Redesign the furnishings and decor of this room in {STYLES[style]} style. "
        "Preserve the camera viewpoint, room dimensions, walls, windows, doors, "
        "flooring, and architectural layout. Photorealistic interior photograph."
    )
