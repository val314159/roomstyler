# VirtualStager

A one-off standalone Bottle app for testing **virtual staging** with **FLUX.2 Klein 4B**.

## What it does

- Upload an empty room photo
- Choose a room type, design style, and furnishing level
- Generate a virtually staged version of the room
- Compare original vs staged output
- Save the generated prompt for debugging and iteration

## Recommended setup

Use the same Python environment as `roomstyler`, since it already has FLUX.2 Klein working.

Example:

```bash
cd ~/src/diffuse/virtualstager
../roomstyler/.venv/bin/python app.py
```

Or create a symlink if you want:

```bash
ln -s ../roomstyler/.venv .venv
.venv/bin/python app.py
```

Open:

```text
http://127.0.0.1:8991/
```

## Notes

- This is intentionally simple and **staging-specific**.
- It is separate from object removal and restyling for easier evaluation.
- Later, the three tools can be merged into one pipeline.
