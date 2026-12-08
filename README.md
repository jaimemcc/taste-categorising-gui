# Taste categorising GUI

Browser app for categorising foods into 5 taste categories (sweet, savory, sour, bitter, other). Participants first do a training phase with feedback, then categorise unknown foods without feedback.

## Layout

```
src/                 static web app (index.html, app.js, style.css, vendor/ = SheetJS)
server.py            serves src/ and saves responses to data/responses/
data/stimuli/        Excel input files (toy_foods.xlsx, toy_foods_small.xlsx)
data/responses/      saved participant CSVs (git-ignored)
tools/               helper scripts (make_toy_xlsx.py)
```

## Run

```
python server.py        # or: python server.py 8765
```

Open http://localhost:8000, enter a participant ID and click Start. The app loads the tracked default `data/stimuli/foods.xlsx` (put your file there, named `foods.xlsx`). To use another file, either pick it under "Use a different Excel file" or open `http://localhost:8000/?stimuli=other.xlsx` for a file in `data/stimuli/`.

Responses are saved to `data/responses/<participantID>_<date>.csv` after every answer, and a CSV is downloaded automatically when the test finishes. Opening `src/index.html` directly also works, but then the default file can't be loaded (choose a file manually), and nothing is written to disk except browser localStorage and the final download.

## Excel format

- Sheet 1 (training): `Variabel Id` (food id), `cluster_name` (sweet / savory / sour / bitter / other), optional `screen_name`
- Sheet 2 (test): `Variabel Id`, optional `screen_name`
- `screen_name` is the text shown to participants; if empty, a cleaned-up id is shown. Responses are always recorded by id. `python tools/add_screen_names.py` adds a first-guess column (it refuses to run if the column exists). Without headers, column A = food and B = category.

Keys 1–5 also select a category.

## Toy data

```
python tools/make_toy_xlsx.py [n_train n_test out.xlsx]
```
