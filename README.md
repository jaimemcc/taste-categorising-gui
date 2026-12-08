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
python server.py        # or: python server.py 8765 (Python 3.9+)
```

Open http://localhost:8000 and click Start. Each new session gets a randomly generated eight-character participant code, shown at the end. The app loads the tracked default `data/stimuli/foods.xlsx`. To use another file, either pick it under "Use a different Excel file" or open `http://localhost:8000/?stimuli=other.xlsx` for a file in `data/stimuli/`.

Responses are saved to `data/responses/<participantID>_<start-timestamp>.csv` after every answer, and a CSV is downloaded automatically when the test finishes. The timestamp is the session's UTC start time, including milliseconds; all saves in a session update the same file. Resuming a session created before this change writes a new timestamped file, leaving its old date-only file in place. Opening `src/index.html` directly also works, but then the default file can't be loaded (choose a file manually), and nothing is written to disk except browser localStorage and the final download.

## Deploy on PythonAnywhere

These steps use a dedicated web app at the root of your PythonAnywhere site. No packages need to be installed. Replace `YOURUSERNAME` with your PythonAnywhere username.

1. Commit and push your changes to GitHub. In a PythonAnywhere **Bash console**, clone the repository:
   ```bash
   cd ~
   git clone https://github.com/jaimemcc/taste-categorising-gui.git
   ```
   If the repository is private, configure GitHub authentication first.
2. In the **Web** tab, add a new web app and choose **Manual configuration** and Python 3.9 or newer. If you already have a web app at this domain, do not replace its configuration without backing it up.
3. Open its **WSGI configuration file** from the Web tab and replace its contents with:
   ```python
   import sys

   path = '/home/YOURUSERNAME/taste-categorising-gui'
   if path not in sys.path:
       sys.path.insert(0, path)

   from server import application
   ```
4. Reload the web app from the Web tab, then visit `https://YOURUSERNAME.pythonanywhere.com/`. Complete a test session and verify its CSV appears under `/home/YOURUSERNAME/taste-categorising-gui/data/responses/` in the Files tab. Check the Web tab's error log if the app fails to load or save.

To deploy later updates, push them to GitHub, run `cd ~/taste-categorising-gui && git pull` in the PythonAnywhere Bash console, then reload the web app. Response CSVs are ignored by Git: download and back them up separately.

**Important:** Participant codes are random identifiers, not passwords. The site and save endpoint are public: anyone can submit or overwrite a response if they know or guess its filename. Codes and timestamps reduce accidental filename collisions but do not guarantee uniqueness. Response files are not served by the app, but backups and PythonAnywhere account access still need appropriate protection. Do not collect sensitive or identifiable data without appropriate access controls, consent, and a data-protection review. If the browser reports a save failure, use the CSV download as a backup.

## Excel format

- Sheet 1 (training): `Variabel Id` (food id), `cluster_name` (sweet / savory / sour / bitter / other), optional `screen_name`
- Sheet 2 (test): `Variabel Id`, optional `screen_name`
- `screen_name` is the text shown to participants; if empty, a cleaned-up id is shown. Responses are always recorded by id. `python tools/add_screen_names.py` adds a first-guess column (it refuses to run if the column exists). Without headers, column A = food and B = category.

Keys 1–5 also select a category.

## Toy data

```
python tools/make_toy_xlsx.py [n_train n_test out.xlsx]
```

## To do

- [ ] Relabel foods in the Excel file, especially test items.
- [ ] Add more instructions and a debrief.
- [ ] Stop automatically downloading the response file.
