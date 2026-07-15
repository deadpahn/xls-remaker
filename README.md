# xls-remaker
![Alt text](./logo.png "A FREAKING TITLE")

## How to use (start here)

1. Put your QuantEZ Excel files (`.xlsx`) in the **`data-to-process`** folder
2. Open a terminal in this folder and run:

```bash
./process-text.sh
```

   If that says "permission denied", run this once first, then try again:

```bash
chmod +x process-text.sh
./process-text.sh
```

   Or just run:

```bash
python3 xls_remaker.py
```

3. Open **`output.csv`** — that's your cleaned spreadsheet

That's it. No type 1 / type 2 to pick. Optional fancy flags are at the bottom if you ever need them.

---

### What this does
Cleans Rigaku QuantEZ spreadsheets that are messy and hard to work with. It pulls out the useful numbers and puts them in one file: components as rows, samples as columns.

Provided as-is, no warranty. Not affiliated with Rigaku.

### Do I need to install anything?
**Python 3.** That's it — no PHP, no extra packages.

Check if you have it:

```bash
python3 --version
```

- **Mac:** usually already there, or `brew install python`
- **Linux:** `I dunno bro you should know lol` — try your package manager (`sudo apt install python3`, etc.)
- **Windows:** install from https://www.python.org/downloads/ and check "Add Python to PATH"

Then reward yourself: https://www.youtube.com/watch?v=twBcMibg1Vs

### Optional flags (you can ignore these)

```bash
python3 xls_remaker.py --use-filename   # column headers = file names
python3 xls_remaker.py --sort           # Total / H2O first, then A–Z
python3 xls_remaker.py -o my-results.csv
python3 xls_remaker.py -i /path/to/excels
python3 xls_remaker.py --quiet          # skip the ASCII art
```

`ND` stays `ND` (not zero). Values like `(3.51)` are kept as-is.

### Links
https://www.rigaku.com/products/edxrf/quantez
