# Letterwell

Letterwell is a free, open-source serif typeface for reading material in prekindergarten through grade 2. Its letters follow the print handwriting that young children practice: circles, arcs, and straight lines, with short slab serifs on the stem ends. A child who reads a page set in Letterwell sees the same a, g, t, and y that they write, and the letters that children most often mix up are drawn so they look different from each other.

![The four Letterwell families, each setting "Sam has a big red map. I l 1 b d p q 6 + 3 = 9" on handwriting guide lines.](documentation/images/specimen.png)

Letterwell is licensed under the [SIL Open Font License 1.1](OFL.txt). You can use it in classroom materials, books, apps, and websites, and you can share and change it under that license.

## Install

Pick your device. Every download is on one page: **[github.com/markpaik/letterwell-fonts/releases/latest](https://github.com/markpaik/letterwell-fonts/releases/latest)**.

| Device | What to download | Steps |
| --- | --- | --- |
| Mac | `Letterwell-<version>-macOS.pkg` from the [latest release](https://github.com/markpaik/letterwell-fonts/releases/latest) | [Mac](#mac) |
| Windows PC | `Letterwell-<version>-Windows.exe` from the [latest release](https://github.com/markpaik/letterwell-fonts/releases/latest) | [Windows](#windows) |
| Linux | `Letterwell-<version>.zip` from the [latest release](https://github.com/markpaik/letterwell-fonts/releases/latest) | [Linux](#linux) |
| Chromebook, iPad, iPhone, Android | Nothing. Use Letterwell through web pages. | [Chromebooks, iPads, and phones](#chromebooks-ipads-and-phones) |

The Mac and Windows installers add the Letterwell Regular and Bold files and three companion fonts for Chinese, Japanese, and Arabic. The ZIP holds the same files, the variable fonts, and an `INSTALL.txt` with steps for every device. IT teams can push the installers to many computers with [documentation/deploy-it.md](documentation/deploy-it.md).

## Use on the web

Web pages and HTML files show Letterwell on any device, including Chromebooks, iPads, and phones. Add this one line to the `<head>` of the page:

```html
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/markpaik/letterwell-fonts@v1.100/fonts/css/letterwell.css">
```

The stylesheet loads the fonts from the same place, so you copy no font files. This page is complete:

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/markpaik/letterwell-fonts@v1.100/fonts/css/letterwell.css">
</head>
<body>
  <div class="letterwell" style="--letterwell: 'Letterwell Primary'; font-size: 32px">
    <p>Sam has a big red map.</p>
    <p lang="zh-Hans">你好，老师！</p>
  </div>
</body>
</html>
```

Put `class="letterwell"` on the element that holds the text. Latin letters, Japanese kana, and Arabic work with `font-family: "Letterwell Infant"` alone, but Chinese characters and Japanese kanji show in Letterwell's companion fonts only inside an element with the `letterwell` class. The `--letterwell` property picks the family. [Using the fonts](#using-the-fonts) explains the other families, the weights, the class rule, and how to host the files yourself.

## Install on a computer

The installers are free and unsigned. Signing an installer needs a paid certificate, so your computer warns you before it opens one. The steps below get past the warning.

### Mac

1. Download `Letterwell-<version>-macOS.pkg` from the [latest release](https://github.com/markpaik/letterwell-fonts/releases/latest).
2. Double-click the file. If it opens, skip to step 4.
3. If the Mac says it cannot check the file for malicious software, click Done or OK. Then open it one of two ways:
   - On macOS 14 (Sonoma) and earlier: right-click the file in Finder, choose Open, and click Open again.
   - On macOS 15 (Sequoia) and later, or if right-click does not work: open System Settings, then Privacy & Security. Scroll down to the message about the Letterwell file and click Open Anyway. Enter your password.
4. Follow the installer. It asks for an administrator password and installs the fonts for every user on the Mac.
5. Quit and reopen Word, PowerPoint, Pages, or any other app that was open.

No administrator password? Download the ZIP, open the `static` folder, select the `.ttf` files, double-click them, and click Install in Font Book. Font Book installs them for your account only.

### Windows

1. Download `Letterwell-<version>-Windows.exe` from the [latest release](https://github.com/markpaik/letterwell-fonts/releases/latest).
2. Double-click the file.
3. If a blue box says "Windows protected your PC", click More info, then click Run anyway.
4. Click Yes when Windows asks to allow changes. This needs an administrator account.
5. Accept the license and click Install.
6. Quit and reopen Word, PowerPoint, or any other app that was open.

To remove the fonts, open Settings, then Apps, find Letterwell Fonts, and click Uninstall.

No administrator account? Download the ZIP, open the `static` folder, select the `.ttf` files, right-click, and choose Install. Windows installs them for your account only.

### Linux

Download the ZIP. Copy the `.ttf` files from `static/` and `companions/` to `~/.local/share/fonts/`, then run `fc-cache -f`.

### Chromebooks, iPads, and phones

Chromebooks, iPads, iPhones, and Android phones cannot install desktop font files. Use Letterwell through web pages instead: a page or HTML file that loads the stylesheet in [Use on the web](#use-on-the-web) shows Letterwell on these devices. Google Docs and Google Slides show only fonts from the Google Fonts library, so Letterwell does not appear there on any device yet.

### Static or variable

The installers add the static Regular and Bold files from `fonts/ttf/`. They work in every app. The ZIP also has the variable fonts (for example `LetterwellInfant[wght].ttf`), with every weight from 400 to 700. Install a variable font instead of the static files only if your app has a weight setting or lists Medium and SemiBold. Do not install both for the same family, or the app may show each style twice.

### Chinese, Japanese, and Arabic in documents

Letterwell draws Latin letters only. The installers and the ZIP include the full companion fonts, unchanged and under their own names: LXGW WenKai GB Medium for Chinese, Klee One SemiBold for Japanese, and Noto Naskh Arabic for Arabic. In Word or PowerPoint, set Chinese, Japanese, or Arabic text in its companion font by name.

## What it is

Letterwell comes in four families. Pick Infant or Primary by grade, then pick a spacing.

| Family | Who it is for | Weights |
| --- | --- | --- |
| Letterwell Infant | PreK and kindergarten. Open spacing and soft, rounded serifs. | Variable, 400 to 700 |
| Letterwell Primary | Grades 1 and 2. Small exit strokes that lead toward cursive, at every weight. | Variable, 400 to 700 |
| Letterwell Infant Spaced | PreK and kindergarten readers who need more room between letters. | Variable, 400 to 700 |
| Letterwell Primary Spaced | Grades 1 and 2 readers who need more room between letters. | Variable, 400 to 700 |

The four families have a weight axis from 400 (Regular) to 700 (Bold). Infant and Primary have the named styles Regular, Medium (500), SemiBold (600), and Bold (700). The Spaced families name only Regular and Bold, because "Letterwell Primary Spaced SemiBold" is longer than the 31 characters that Microsoft Office on Windows allows for a font name. Any weight from 400 to 700 works in every family. Every family also comes as static Regular and Bold files for apps that do not handle variable fonts.

The Infant and Primary families are being submitted to Google Fonts. The Spaced families are available from this repository.

![The words "little bud and pod" in Letterwell Infant and Infant Spaced.](documentation/images/families.png)

## Design decisions

### Serifs

Letterwell puts short slab serifs on the ends of stems. The serifs give I, l, and 1 the parts that tell them apart, and they mark the ends of strokes on the baseline and the top line. Infant has soft serifs with rounded corners. Primary has squarer serifs, and its a, d, h, i, m, n, and u end in exit strokes instead of foot serifs. The round ends of c, e, s, C, G, and S have no added serifs. They are plain cuts across the stroke, like the ends of r, f, and t.

### One arch, one round, one turn

In Regular and Bold, letters that share a part share it exactly. When one letter is laid on another, the shared part shows as one line.

- **The arch.** h, m, n, and r have the same arch. The m is two n arches on three stems, and the arm of r is the n arch cut short. The cup of u is the same arch turned over.
- **The round.** o, c, e, and the bowls of a, b, d, g, p, and q are one oval. The lower ends of c and e stop at the same place with the same cut.
- **The turn.** The exit strokes of Primary and the foot of t are one shape. The tail of q is drawn the same way and is longer, so it is not part of this group.

Where an arch or a bowl meets a stem, the join is a plain corner. The curve is a whole stroke that starts inside the stem, and the build adds nothing in the corner to blend the two. A stroke in these letters keeps one thickness to its end, with one exception. The bowls of a, b, d, g, p, and q get thinner where they enter the stem, as in 1.000, so the counter meets the stem at two corners. The outer curve of each bowl is still the oval of o. The one-thickness rule covers the letters and the figures, and the accents and punctuation marks keep the taper they had in 1.000.

`tools/overlay_check.py` lays each pair of letters on each other and measures the largest distance between the two outlines in the part they share. It checks the static files and the variable fonts at wght 400, 500, 600, and 700. In the static files and at 400 (Regular) and 700 (Bold), the limit is 1 font unit (one thousandth of the type size), which is the most that rounding to whole units leaves. `make check` and the build on GitHub run it.

Between Regular and Bold, four letters match less closely. The ends of c and e stop at a different angle in Regular than in Bold, and a variable font moves each end point in a straight line between its two places. At Medium and SemiBold the ends of c and e leave the oval of o by up to 4.2 units, and the ends of C and G leave the O by up to 1.5 units. At those weights the check allows 4.5 units for c and e and 2 units for C and G. Every other pair keeps the limit of 1 unit at every weight.

### Single-story a and g

Children learn to write a as a circle with a stem, and g as a circle with a hooked tail. Most text typefaces draw both letters with two stories, so a child has to learn a second shape for each letter before they can read it. Letterwell draws a and g the way children write them. The book-style a is available as an alternate (see [The book-style a](#the-book-style-a-ss01)).

### Fixed rules for I, l, 1, and q

These rules hold in every family and weight, and no alternate removes them:

- Capital I has full crossbars at the top and the bottom.
- Lowercase l has a top serif and a full foot serif.
- The figure 1 has a flag and a full base.
- Lowercase q has a tail.

`tools/check_rules.py` measures each rule in every font, and the build on GitHub runs it on every change.

### b, d, p, and q from their own stroke order

In many typefaces, b, d, p, and q are one bowl and one stem, flipped or turned. A child who is not yet sure which way a letter faces then has nothing else to go on. Letterwell draws each of the four from its own strokes, the way a child writes them. The four share one bowl, the o, and each has its own stem. The top serif of both b and d points left, so d is not a mirror image of b. The q ends in a tail that turns right, so it is not a turned b or a mirrored p. The check script confirms that no one of the four is a mirror or turned copy of another.

### Exit strokes in Primary

In Letterwell Primary and Primary Spaced, the letters a, d, h, i, m, n, and u end in a small exit stroke. The stem turns right at the baseline and lifts a little, the way a pencil does before it joins the next letter in cursive. The exit strokes let Primary work as a bridge from print to joined handwriting. Every weight from Regular to Bold has the same exit stroke. The stroke keeps its thickness through the turn and ends in a square cut. The letters with an ogonek (ą, į, ų) have no exit stroke: the ogonek hangs from a plain stem foot.

![a d h i m n u in Letterwell Infant with foot serifs, and in Letterwell Primary with exit strokes.](documentation/images/primary_exits.png)

### Figures and math signs for early math

The ten figures share one width at every weight, so numbers in a column line up, and they are never kerned. The 0 is a narrow oval so it does not read as the letter O, and the 4 is open. The plus, minus, equals, times, divide, less-than, and greater-than signs share their own width and sit at the middle of the figures, so `10 − 4 = 6` sets evenly. The minus sign is a real minus (U+2212), the same width as the plus sign.

![10 − 4 = 6 and 3 × 2 > 5 set in Letterwell Infant.](documentation/images/math.png)

### Spaced

Letterwell Infant Spaced and Letterwell Primary Spaced are the option for readers who need more space between letters and words. They also add that space in apps that have no letter-spacing setting.

The Spaced families keep the Infant and Primary letter shapes and add the same extra space between every pair of letters (120 units per letter, 0.12 of the type size) and word spaces 1.45 times as wide. Zorzi and colleagues (2012, *Proceedings of the National Academy of Sciences*) found that children with dyslexia read faster and more accurately when the space between letters was increased, and they linked the gain to less crowding between neighboring letters. Their spaced text added 2.5 points between letters at a 14-point type size, about 0.18 of the type size, put three spaces between words, and doubled the space between lines. The Spaced families add less extra space than the study tested. They give some of that extra space without a letter-spacing setting. To match the study, add about 0.06 em of letter spacing on top.

### What the research says about infant letterforms

Walker and Reynolds (2003) tested reading books set with and without infant characters (single-story a and g) and found no gain in children's reading from the infant forms. Letterwell does not claim that its letters make children read faster. The case for it is narrower: the letters match the handwriting children practice, and the letters children confuse are drawn to look different.

## Letters children confuse

Each image shows the letters in Letterwell Infant on top and in DejaVu Sans, a common free sans, below. Both fonts are set at the same type size. Each section names only what Letterwell does differently from DejaVu Sans.

### b d p q

In DejaVu Sans, the four are close to one shape facing four ways. In Letterwell, the top serifs of b and d both point left, and q has a tail that turns right, so no letter is a flipped copy of another.

![b d p q in Letterwell Infant and in DejaVu Sans.](documentation/images/confuse_bdpq.png)

### I l 1

In DejaVu Sans, capital I and lowercase l are plain bars that differ only in height. Letterwell gives I crossbars at the top and the bottom, and gives l a top serif and a full foot serif. The 1 has a flag and a base in both fonts.

![I l 1 in Letterwell Infant and in DejaVu Sans, where I and l are plain bars.](documentation/images/confuse_Il1.png)

### g q 9

In DejaVu Sans, the q is a plain stem and the 9 ends in a curve. In Letterwell, the q stem ends in a tail that turns right, and the 9 has a straight stem down to the baseline. This is a trade-off: with its bowl and straight stem, the Letterwell 9 is closer to q than the DejaVu 9 is.

![g q 9 in Letterwell Infant and in DejaVu Sans.](documentation/images/confuse_gq9.png)

### O 0 o

In DejaVu Sans, the 0 is only a little narrower than the O. In Letterwell, the 0 is a much narrower oval than the O.

![O 0 o in Letterwell Infant and in DejaVu Sans.](documentation/images/confuse_O0o.png)

### a o e

Letterwell draws the single-story a, the a that children write. DejaVu Sans draws the two-story a. This is a trade-off: the two-story a differs more from o, and the single-story a is only an o with a stem. If o and a get mixed up, turn on the book-style a (see [The book-style a](#the-book-style-a-ss01)).

![a o e in Letterwell Infant, in Letterwell Infant with the book-style a, and in DejaVu Sans.](documentation/images/confuse_aoe.png)

### n h u

In DejaVu Sans, the u is close to an n turned upside down. In Letterwell, the cup of u is the arch of n turned over, and the serifs keep the two letters apart. The serifs of u are at the tops of its stems and point left. The n has foot serifs on both sides of each stem.

![n h u in Letterwell Infant and in DejaVu Sans.](documentation/images/confuse_nhu.png)

### t f

In Letterwell, the f stands on a foot serif. In DejaVu Sans, the f ends in a plain stem.

![t f in Letterwell Infant and in DejaVu Sans.](documentation/images/confuse_tf.png)

### i j

In Letterwell, the i has a top serif and a foot serif. In DejaVu Sans, the i is a plain bar.

![i j in Letterwell Infant and in DejaVu Sans.](documentation/images/confuse_ij.png)

### 6 9

In DejaVu Sans, the 9 is close to a turned 6. In Letterwell, the 9 has a straight stem on the right that runs down to the baseline, so it is not a turned 6.

![6 9 in Letterwell Infant and in DejaVu Sans.](documentation/images/confuse_69.png)

### Reversals in words

A reversed letter changes the word: bad becomes dab, pig becomes dig. No typeface stops a child from reversing a letter. Because b, d, p, and q each look different in Letterwell, a child who checks a word has more than the direction of the bowl to check it by.

![bad dab pig dig in Letterwell Infant and in DejaVu Sans.](documentation/images/confuse_reversals.png)

## Text-to-speech and accessibility

Every character in Letterwell keeps its standard Unicode code point, and the fonts use no private code points. The single-story a is the ordinary letter a (U+0061), and the long and short vowel marks are standard Unicode letters (ā, ă, and so on). Alternate shapes come only through OpenType features, which change how a letter looks and never change the stored text. Screen readers, text-to-speech, search, and copy and paste all work on the real text.

## Languages

Letterwell covers the Google Fonts "GF Latin Core" character set, which includes English, Spanish, French, German, Portuguese, Polish, Czech, Turkish, and most other European languages written in the Latin alphabet. It also covers:

- Hanyu Pinyin, with all four tone marks and ü (ǖ ǘ ǚ ǜ).
- Japanese romaji, with long vowels (ā ī ū ē ō).
- Phonics marks for long and short vowels (ā ē ī ō ū and ă ĕ ĭ ŏ ŭ).

Letterwell draws Latin letters only. On web pages, three open-source companion fonts draw Chinese, Japanese, and Arabic. Each is scaled to Letterwell's x-height and set to Letterwell's line height, so a line with Chinese, Japanese, or Arabic is no taller than a line in English.

| Script | Companion font | License |
| --- | --- | --- |
| Chinese characters | LXGW WenKai GB Medium, subset and renamed "Letterwell Han Companion". LXGW reserves its font names, so a changed copy needs a new name. | SIL OFL 1.1 |
| Japanese kana and kanji | Klee One SemiBold. Kanji use the family name "Letterwell Kanji Companion" in the stylesheet. | SIL OFL 1.1 |
| Arabic | Noto Naskh Arabic | SIL OFL 1.1 |

Each license file is next to the fonts in `fonts/webfonts/companions/`.

## Using the fonts

### Host the web fonts yourself

The jsDelivr link in [Use on the web](#use-on-the-web) needs no files. To serve the fonts from your own site instead, copy `fonts/css/` and `fonts/webfonts/` to your site together. The stylesheet finds the fonts at `../webfonts/`, so keep the two folders side by side. This page is complete. Save it next to the `fonts/` folder and open it in a browser:

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Letterwell example</title>
  <link rel="stylesheet" href="fonts/css/letterwell.css">
  <style>
    .story { font-size: 32px; line-height: 1.5; }
    .book-a { font-feature-settings: "ss01"; }
  </style>
</head>
<body>
  <div class="letterwell story" style="--letterwell: 'Letterwell Primary'">
    <p>Sam has a big red map.</p>
    <p><b>Bold</b> uses Letterwell Primary Bold.</p>
    <p class="book-a">This line uses the book-style a.</p>
    <p lang="zh-Hans">你好，老师！</p>
    <p lang="ja">日本語の学校です</p>
    <p lang="ar" dir="rtl">مرحبا</p>
  </div>
</body>
</html>
```

How the parts work:

- The `--letterwell` property picks the family: `'Letterwell Infant'` (the default), `'Letterwell Primary'`, `'Letterwell Infant Spaced'`, or `'Letterwell Primary Spaced'`.
- `font-weight` picks the weight: any value from 400 to 700, for example `400`, `500`, `600`, or `700` (or `<b>`). Every family is a variable font, so one file covers every weight.
- Latin letters, kana, and Arabic work with `font-family: "Letterwell Infant"` alone. Chinese characters and kanji need the `letterwell` class, described next.

### Chinese and Japanese: the class rule

Chinese characters and Japanese kanji share code points, so the font cannot tell them apart. The `letterwell` class decides by language. Inside an element with `class="letterwell"`, text marked `lang="ja"` gets kanji from Klee One, the same hand as the kana, and all other text gets Chinese characters from the Han companion. The nearest `lang` attribute wins, so a Chinese phrase marked `lang="zh"` inside a Japanese page uses the Han companion. Without the class, Chinese characters and kanji come from a system font.

To set the font stack yourself instead, use `"Letterwell Infant", "Letterwell Han Companion", serif` for Chinese and `"Letterwell Infant", "Letterwell Kanji Companion", "Letterwell Han Companion", serif` for Japanese.

A page in English loads the stylesheet (178 KB, or 53 KB when the server compresses it) and one variable font file of 30 to 33 KB for each Letterwell family it uses, which covers every weight from 400 to 700. Common Chinese text adds one or two slices of about 150 KB each, and Japanese adds the kana file (31 KB) and one or two kanji slices. Turn on gzip or Brotli compression for `.css` files on your server.

`demo/index.html` is a larger working example with classroom material, all four families, a weight slider, and read-aloud buttons.

### The book-style a (ss01)

The stylistic set ss01 swaps the single-story a, and every accented a, for the book-style a. The stored letter stays U+0061. On the web, use `font-feature-settings: "ss01"`. In Word, open the Font dialog, choose the Advanced tab, and set Stylistic sets to 1. Apps without a stylistic set setting show the single-story a.

![The words "a cat and a hat" with the default single-story a and with ss01.](documentation/images/ss01.png)

### Google Docs and Google Slides

Google Docs and Google Slides show only the fonts in the Google Fonts library, and fonts installed on your computer do not appear there. Letterwell Infant and Letterwell Primary will be available in Google Docs and Slides only if Google Fonts accepts them.

## Build from source

The build needs Python 3 and the packages in `requirements.txt`.

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python sources/build.py
.venv/bin/python tools/check_rules.py
.venv/bin/python tools/overlay_check.py
```

`sources/build.py` draws every glyph from stroke definitions. It runs `sources/variable.py`, which builds the variable families:

1. It draws each family twice from the same stroke code, at wght 400 and wght 700. Every stroke stays its own contour (overlapping contours are allowed in a variable font), so both drawings have the same contours. Where the two drawings split a curve in different places, the build splits both at the same share of the outline, so every glyph has the same points in both.
2. It measures the spacing, the mark positions, and the kerning at each weight, and writes both drawings as UFO sources with a designspace in `sources/masters/`.
3. It compiles each designspace with fontmake to `fonts/variable/<Name>[wght].ttf` and `.woff2`, with a STAT table and the named styles Regular, Medium, SemiBold, and Bold (Regular and Bold in the Spaced families).
4. It cuts the static Regular and Bold files (`fonts/ttf/`, `fonts/webfonts/`) from the variable fonts, removes their overlaps, and hints them with ttfautohint.

The build also copies the web fonts to `demo/fonts/` and writes the character list in `demo/index.html`. `tools/check_rules.py` checks the fixed rules and the GF Latin Core coverage in every font in a folder and exits with an error if one fails. `tools/overlay_check.py` checks that letters share their arch, round, and turn (see [One arch, one round, one turn](#one-arch-one-round-one-turn)) and exits with an error if a shared part differs by more than 1 unit. Between Regular and Bold it allows 4.5 units for c and e and 2 units for C and G. The `Makefile` runs the same steps: `make` builds, and `make check` checks the static files, the variable fonts at 400, 500, 600, and 700, the shared parts, and the masters with fontTools' interpolation check.

You can also compile a designspace on its own: `fontmake -m sources/masters/LetterwellInfant.designspace -o variable`.

`make dist` packages the fonts already in `fonts/`. It downloads the full companion fonts with `tools/fetch_companions.py` (pinned versions, checked by SHA-256, never committed), writes `dist/Letterwell-<version>.zip` with `tools/dist.py`, and on a Mac writes `dist/Letterwell-<version>-macOS.pkg` with `installer/macos/build_pkg.sh`. The Windows installer comes from `installer/windows/letterwell.iss` and needs Inno Setup. `.github/workflows/release.yml` builds all three on a `v*` tag and attaches them to the GitHub Release.

Other tools:

- `tools/companions.py` subsets the companion fonts and writes `fonts/css/letterwell.css` and the font block in the demo page. Run `python -I tools/companions.py --css-only` to rewrite only the stylesheet. Its docstring describes a full rebuild from the source fonts.
- `tools/readme_images.py` draws every image in `documentation/images/` from the built fonts.
- `tools/gf_stage.py` stages the two Google Fonts families (their variable fonts) in the layout of the google/fonts repository, with METADATA.pb and the article, for checking with fontbakery. Stage them outside this repository: fontbakery otherwise also finds the repository's own `OFL.txt` and reports two license files.

Three constants in `sources/build.py` set the Spaced families: `SPACED_TRACK` (units added to every letter, half on each side), `SPACED_WORD` (how much wider the word space is), and `SPACED_KERN` (a multiplier on the kerning, which the build measures again at the wider spacing).

## Changes in version 1.100

Version 1.100 keeps the stroke thickness, the serifs, and the heights of 1.000: x-height 480 units, ascender 760, cap height 700, descender -240. It changes these shapes.

- **One thickness.** In 1.000 the Bold e was thinner at its top and bottom, and the exit strokes tapered to a thinner tip. In 1.100 each of these strokes keeps its thickness. The eye of the Bold e is smaller as a result.
- **Bowl joins.** The bowls of a, b, d, g, p, and q get thinner where they meet the stem, as in 1.000, so the joins stay crisp in Bold and at large sizes.
- **Shared parts match.** o, c, e, and the bowls are one oval. In 1.000 the o was 4 percent wider than this oval and the c was 4 percent narrower. The m is two n arches, so it is wider than in 1.000: 845 units against 758 in Primary Regular. The arm of r follows the n arch.
- **c and e.** The lower end of e comes around 8 degrees further, so the opening is smaller, and c ends the same way. In Primary Regular the opening of e is 72 units high, against 91 in 1.000. The upper end of c comes around 6 degrees further.
- **Exit strokes, t, and q.** The exit strokes and the foot of t are one turn with a square end. In Primary Regular the exit strokes reach 106 units past the stem, against 108 in 1.000. They lift less. The low corner of the tip is 19 units above the lowest ink, against 54. The tail of q keeps the length it had in 1.000 and now ends in a square cut. In Primary Regular it reaches 129 units past the stem, against 128.
- **Figures and capitals.** The 9 has the bowl of the 6, turned over. O, Q, C, and G are one oval.
- **Y.** The arms of Y run straight into the sides of the stem. In 1.000 each arm ended in a level cut, which left a ledge 3 to 5 units long on each side of the stem.
- **S and s.** With the hinting in the static files, S and s come out as tall as O and o at every size from 9 to 200 pixels (measured with FreeType). In 1.000 the hinted S was 1 pixel taller than O at most sizes from 15 to 40 pixels. S and s now have a point at their highest and lowest places, as O and o do.
- **Static files.** In the static Regular files, W, w, Y, and the comma accents now match the outlines of the variable fonts within 1 unit. In 1.000 the step that cleans the static outlines moved one edge of these glyphs by about 3 units. The first stroke of the Infant W was 78 units wide and its other strokes were 75.
- **Kerning.** Letterwell now kerns T, V, W, Y, and F before m, n, p, r, x, and z, and F also before u, v, w, and y. It kerns v, w, and y before a period or a comma, f before a comma, and the quote marks before m, n, p, r, u, v, w, x, y, and z. In 1.000, T u had a kern of -60 units in Infant Regular and T r had none.
- **T and h.** Primary sets T and h further apart at every weight. Infant sets them further apart from Regular to SemiBold. In 1.000 the bar of T ended 22 units from the top serif of h at Regular and 13 units from it in Primary Bold. In 1.100 the bar and the serif are 32 to 36 units apart at every weight. The kern in Primary Regular goes from -55 to -25 units, and the kern in Primary Bold changes by the same amount. The kern in Infant Regular goes from -60 to -45 units. The Spaced families keep their 1.000 kern for this pair.
- **Families.** The two Even families are gone. [Remove the Even fonts left by version 1.000](documentation/deploy-it.md#remove-the-even-fonts-left-by-version-1000) explains how to take them off a computer.

## Known limits

- Letterwell is generated by code from stroke definitions. A professional type designer has not reviewed it. The joins in 5, 6, and 9, the exit strokes in Primary, the shallow corners where the arch of n meets its stem in Bold, the wider Bold capitals, and the letters added for GF Latin Core (such as ß, ð, the ogonek, and the comma accents) would benefit most from that review.
- The variable fonts interpolate in a straight line from 400 to 700, with no avar table. Their outlines keep overlapping strokes. The static files have the overlaps removed.
- The shared parts match exactly only in Regular and Bold. At Medium and SemiBold the ends of c and e leave the oval of o by up to 4.2 units, and the ends of C and G leave the O by up to 1.5 units (see [One arch, one round, one turn](#one-arch-one-round-one-turn)).
- On web pages, the companion fonts for Chinese, Japanese, and Arabic are scaled and set to Letterwell's line height. In desktop apps they are the plain upstream fonts, so they keep their own size and line height. On the web, their Bold stays lighter than Letterwell Bold, because each companion already uses its heaviest weight.
- The installers are unsigned, so macOS and Windows warn before they open them. See [Install on a computer](#install-on-a-computer).
- Letterwell does not cover Korean, Vietnamese, Greek, or Cyrillic.
- Web testing so far covers Chrome on macOS. The companion fonts use `ascent-override` and `descent-override`; Safari support for these needs a test on an iPad before classroom use.
- In Regular, the marks on ï, ĭ, and ī are a little wider than the i. Kerning keeps the next letter clear.

## License and credits

Letterwell is copyright 2026 The Letterwell Project Authors (https://github.com/markpaik/letterwell-fonts) and licensed under the SIL Open Font License 1.1. The license is in [OFL.txt](OFL.txt), with copies in `fonts/ttf/` and `fonts/webfonts/`.

The companion fonts are by their own authors and licensed under the SIL Open Font License 1.1: LXGW WenKai GB by LXGW, Klee One by Fontworks, and Noto Naskh Arabic by the Noto Project Authors. Their license files are in `fonts/webfonts/companions/`, and each full font in the installers and the ZIP has its license file in its own folder.

References:

- Zorzi, M., Barbiero, C., Facoetti, A., Lonciari, I., Carrozzi, M., Montico, M., Bravar, L., George, F., Pech-Georgel, C., and Ziegler, J. C. (2012). Extra-large letter spacing improves reading in dyslexia. *Proceedings of the National Academy of Sciences*, 109(28), 11455–11459.
- Walker, S., and Reynolds, L. (2003). Serifs, sans serifs and infant characters in children's reading books. *Information Design Journal*, 11(2/3), 106–122.
