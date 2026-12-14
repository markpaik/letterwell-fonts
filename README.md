# Letterwell

Letterwell is a free, open-source serif typeface for reading material in prekindergarten through grade 5. Its letters follow the print handwriting that young children practice: circles, arcs, and straight lines, with short slab serifs on the stem ends. In Letterwell Infant and Letterwell Primary, a child sees the same a, g, t, and y that they write. Letterwell Primary Book and Letterwell Reader then bring in the two-story a and g of printed books, one letter at a time. In every family, the letters that children most often mix up are drawn so they look different from each other.

![Letterwell Infant, Primary, Primary Book, and Reader, each setting "Sam has a big red map. I l 1 b d p q 6 + 3 = 9" on handwriting guide lines.](documentation/images/specimen.png)

Letterwell is licensed under the [SIL Open Font License 1.1](OFL.txt). You can use it in classroom materials, books, apps, and websites, and you can share and change it under that license.

## Install

Pick your device. Every download is on one page: **[github.com/markpaik/letterwell-fonts/releases/latest](https://github.com/markpaik/letterwell-fonts/releases/latest)**.

| Device | What to download | Steps |
| --- | --- | --- |
| Mac | `Letterwell-<version>-macOS.pkg` from the [latest release](https://github.com/markpaik/letterwell-fonts/releases/latest) | [Mac](#mac) |
| Windows PC | `Letterwell-<version>-Windows.exe` from the [latest release](https://github.com/markpaik/letterwell-fonts/releases/latest) | [Windows](#windows) |
| Linux | `Letterwell-<version>.zip` from the [latest release](https://github.com/markpaik/letterwell-fonts/releases/latest) | [Linux](#linux) |
| Chromebook, iPad, iPhone, Android | Nothing. Use Letterwell through web pages. | [Chromebooks, iPads, and phones](#chromebooks-ipads-and-phones) |

The Mac and Windows installers add the Regular and Bold files of the eight Letterwell families and three companion fonts for Chinese, Japanese, and Arabic. The ZIP holds the same files, the variable fonts, and an `INSTALL.txt` with steps for every device. IT teams can push the installers to many computers with [documentation/deploy-it.md](documentation/deploy-it.md).

## Use on the web

Web pages and HTML files show Letterwell on any device, including Chromebooks, iPads, and phones. Add this one line to the `<head>` of the page:

```html
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/markpaik/letterwell-fonts@v1.200/fonts/css/letterwell.css">
```

The stylesheet loads the fonts from the same place, so you copy no font files. This page is complete:

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/markpaik/letterwell-fonts@v1.200/fonts/css/letterwell.css">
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

Letterwell comes in four families, and each one has a Spaced family with more room between letters. Pick a family by grade, then pick a spacing.

| Family | Who it is for | a and g | Where to get it |
| --- | --- | --- | --- |
| Letterwell Infant | PreK and kindergarten. Open spacing and soft, rounded serifs. | Single-story a and g, as children write them | This repository. Submitted to Google Fonts. |
| Letterwell Primary | Grades 1 and 2. Small exit strokes that lead toward cursive, at every weight. | Single-story a and g | This repository. Submitted to Google Fonts. |
| Letterwell Primary Book | Grades 1 and 2. Primary with the a of printed books. | Two-story a, single-story g | This repository only. A preview. |
| Letterwell Reader | Grades 3 to 5. Foot serifs, tighter spacing, and the a and g of printed books. | Two-story a and g | This repository only. A preview. |
| Letterwell Infant Spaced, Primary Spaced, Primary Book Spaced, and Reader Spaced | Readers who need more room between letters and words. | The a and g of the base family | This repository only. |

Every family has a weight axis from 400 (Regular) to 700 (Bold), and any weight from 400 to 700 works in every family. Every family also comes as static Regular and Bold files for apps that do not handle variable fonts. Infant, Primary, and Reader have the named styles Regular, Medium (500), SemiBold (600), and Bold (700). Primary Book and the four Spaced families name only Regular and Bold. Microsoft Office on Windows allows 31 characters for a font name, and "Letterwell Primary Book SemiBold" has 32.

Letterwell Primary Book and Letterwell Reader are previews. They are built from the Primary strokes, and a professional type designer has not reviewed them. They are not part of the Google Fonts submission.

![The words "little bud and pod" in Letterwell Infant and Infant Spaced.](documentation/images/families.png)

## Gradual release

A school can move from the letters children write to the letters of printed books in four steps. Each step changes a few things, and the two-story a and the two-story g arrive in separate steps.

| Step | Family | Grades | What changes |
| --- | --- | --- | --- |
| 1 | Letterwell Infant | PreK and kindergarten | The start. The a and g are the ones children write. Stems end in foot serifs, and the spacing is open. |
| 2 | Letterwell Primary | 1 and 2 | The letters a, d, h, i, m, n, and u end in exit strokes that lead toward cursive. The serifs are squarer, and the spacing is closer. |
| 3 | Letterwell Primary Book | 1 and 2 | The a becomes the two-story a of printed books. Every other letter is the Primary letter. |
| 4 | Letterwell Reader | 3 to 5 | The g becomes the two-story g. Foot serifs replace the exit strokes, the spacing is tighter, the t is shorter, and the figures are narrower. |

![The words "a big gray dog" in Letterwell Infant, Primary, Primary Book, and Reader. The a becomes two-story in Primary Book, and the g becomes two-story in Reader.](documentation/images/gradual_release.png)

Teachers choose a step by picking a family from the font menu. The font menu works in Word, in PowerPoint, and in other desktop apps. On a web page, the `--letterwell` property or `font-family` picks the family (see [Using the fonts](#using-the-fonts)). No step needs a stylistic set, which PowerPoint and many other apps have no setting for.

The stored text is the same at every step. To move a worksheet from Primary to Primary Book, select the text and pick the other family.

Letterwell Primary Book and Letterwell Reader are previews that await a type designer's review. They are available only from this repository: in the installers, in the ZIP, and through the stylesheet.

## Design decisions

### Serifs

Letterwell puts short slab serifs on the ends of stems. The serifs give I, l, and 1 the parts that tell them apart, and they mark the ends of strokes on the baseline and the top line. Infant has soft serifs with rounded corners. Primary, Primary Book, and Reader have squarer serifs. In Primary and Primary Book, a, d, h, i, m, n, and u end in exit strokes instead of foot serifs. Reader has foot serifs on those letters, as Infant does. The round ends of c, e, s, C, G, and S have no added serifs. They are plain cuts across the stroke, like the ends of r, f, and t.

### One arch, one round, one turn

In Regular and Bold, letters that share a part share it exactly. When one letter is laid on another, the shared part shows as one line.

- **The arch.** h, m, n, and r have the same arch. The m is two n arches on three stems, and the arm of r is the n arch cut short. The cup of u is the same arch turned over.
- **The round.** o, c, e, and the bowls of a, b, d, g, p, and q are one oval. The lower ends of c and e stop at the same place with the same cut.
- **The turn.** The exit strokes of Primary and Primary Book and the foot of t are one shape. The two-story a of Primary Book ends in the same exit stroke. The tail of q is drawn the same way and is longer, so it is not part of this group.

`tools/overlay_check.py` lays each pair of letters on each other and measures the largest distance between the two outlines in the part they share. It checks the static files and the variable fonts of all eight families at wght 400, 500, 600, and 700. In the static files and at 400 (Regular) and 700 (Bold), the limit is 1 font unit (one thousandth of the type size), which is the most that rounding to whole units leaves. `make check` and the build on GitHub run it.

In Primary Book and Reader, the single-story a and g are alternates, and the check measures them there as it measures the default letters of Infant and Primary. It also checks that the two-story a ends in the exit stroke of i (Primary and Primary Book) or stands on the foot serif of the single-story a (Infant and Reader), and that the e in æ is the e. The two-story g shares no part with another letter.

Between Regular and Bold, four letters match less closely. The ends of c and e stop at a different angle in Regular than in Bold, and a variable font moves each end point in a straight line between its two places. At Medium and SemiBold the ends of c and e leave the oval of o by up to 4.2 units, and the ends of C and G leave the O by up to 1.5 units. At those weights the check allows 4.5 units for c and e and 2 units for C and G. Every other pair keeps the limit of 1 unit at every weight.

### Crisp joins and the bowl exception

Where an arch or a bowl meets a stem, the join is a plain corner. The curve is a whole stroke that starts inside the stem, and the build adds nothing in the corner to blend the two. A stroke in these letters keeps one thickness to its end, with one exception. The bowls of a, b, d, g, p, and q get thinner where they enter the stem, as in 1.000, so the counter meets the stem at two corners. The outer curve of each bowl is still the oval of o. The one-thickness rule covers the letters and the figures, and the accents and punctuation marks keep the taper they had in 1.000.

![n h m r u and a b d g p q in Letterwell Primary Bold. Each arch meets its stem at a plain corner, and each bowl gets thinner where it enters its stem.](documentation/images/joins.png)

### The opening of e and c

The lower end of e runs 8 degrees further round than it did in 1.000, so the opening under the crossbar is smaller. In Primary Regular the opening is 72 units high, against 91 in 1.000. The c ends at the same place with the same cut, and its upper end comes round 6 degrees further. Both letters open wider in Bold, so their counters stay clear. Each end is a plain cut, square to the stroke.

### The a and the g

Children learn to write a as a circle with a stem, and g as a circle with a hooked tail. Most text typefaces draw both letters with two stories, so a child has to learn a second shape for each letter before they can read it. Letterwell Infant and Letterwell Primary draw a and g the way children write them.

Letterwell Primary Book and Letterwell Reader bring in the two-story shapes. The two-story a has a hook over a small bowl. In Primary Book it ends in the exit stroke of the other Primary letters, and in Reader it stands on a foot serif. The æ follows the a of its family.

The two-story g of Reader has an upper bowl, a closed lower loop, a link between them, and an ear. The bowl and the loop are drawn with the pen of o, so the stroke keeps one thickness all the way round and both counters stay open in Bold. The link is as thick as a stem. It leaves the bottom of the bowl, swings left, and runs into the top of the loop, and it meets each of them at a plain corner on the left. The ear is a level bar as thick as the crossbar of t, with its top on the x-height and a square end.

Each family can show the other shape through a stylistic set (see [Stylistic sets](#stylistic-sets)).

### Fixed rules for I, l, 1, and q

These rules hold in every family and weight, and no alternate removes them:

- Capital I has full crossbars at the top and the bottom.
- Lowercase l has a top serif and a full foot serif.
- The figure 1 has a flag and a full base.
- Lowercase q has a tail.

`tools/check_rules.py` measures each rule in every font of every family, and the build on GitHub runs it on every change.

### b, d, p, and q from their own stroke order

In many typefaces, b, d, p, and q are one bowl and one stem, flipped or turned. A child who is not yet sure which way a letter faces then has nothing else to go on. Letterwell draws each of the four from its own strokes, the way a child writes them. The four share one bowl, the o, and each has its own stem. The top serif of both b and d points left, so d is not a mirror image of b. The q ends in a tail that turns right, so it is not a turned b or a mirrored p. The check script confirms that no one of the four is a mirror or turned copy of another.

### Exit strokes in Primary and Primary Book

In Letterwell Primary and Letterwell Primary Book, and in their Spaced families, the letters a, d, h, i, m, n, and u end in a small exit stroke. The stem turns right at the baseline and lifts a little, the way a pencil does before it joins the next letter in cursive. The exit strokes let Primary work as a bridge from print to joined handwriting. Every weight from Regular to Bold has the same exit stroke. The stroke keeps its thickness through the turn and ends in a square cut. The two-story a of Primary Book has the same exit stroke. The letters with an ogonek (ą, į, ų) have no exit stroke: the ogonek hangs from a plain stem foot.

![a d h i m n u in Letterwell Infant with foot serifs, and in Letterwell Primary with exit strokes.](documentation/images/primary_exits.png)

### Figures and math signs for early math

The ten figures share one width at every weight, so numbers in a column line up, and they are never kerned. The 0 is a narrow oval so it does not read as the letter O, and the 4 is open. The plus, minus, equals, times, divide, less-than, and greater-than signs share their own width and sit at the middle of the figures, so `10 − 4 = 6` sets evenly. The minus sign is a real minus (U+2212), the same width as the plus sign. The figures of Reader are a little narrower: 500 units wide in Regular, against 520 in Primary.

![10 − 4 = 6 and 3 × 2 > 5 set in Letterwell Infant.](documentation/images/math.png)

### Spaced

The four Spaced families are the option for readers who need more space between letters and words. They also add that space in apps that have no letter-spacing setting.

The Spaced families keep the letter shapes of their base families and add the same extra space between every pair of letters (120 units per letter, 0.12 of the type size) and word spaces 1.45 times as wide. Zorzi and colleagues (2012, *Proceedings of the National Academy of Sciences*) found that children with dyslexia read faster and more accurately when the space between letters was increased, and they linked the gain to less crowding between neighboring letters. Their spaced text added 2.5 points between letters at a 14-point type size, about 0.18 of the type size, put three spaces between words, and doubled the space between lines. The Spaced families add less extra space than the study tested. They give some of that extra space without a letter-spacing setting. To match the study, add about 0.06 em of letter spacing on top.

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

Letterwell draws the single-story a, the a that children write. DejaVu Sans draws the two-story a. This is a trade-off: the two-story a differs more from o, and the single-story a is only an o with a stem. If o and a get mixed up, turn on the book-style a (see [Stylistic sets](#stylistic-sets)) or use Letterwell Primary Book.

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

Every character in Letterwell keeps its standard Unicode code point, and the fonts use no private code points. In every family, the a is the ordinary letter a (U+0061) and the g is the ordinary letter g (U+0067), whichever shape the family draws. The long and short vowel marks are standard Unicode letters (ā, ă, and so on). Alternate shapes come only through OpenType stylistic sets, which change how a letter looks and never change the stored text. Screen readers, text-to-speech, search, and copy and paste all work on the real text.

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

- The `--letterwell` property picks the family: `'Letterwell Infant'` (the default), `'Letterwell Primary'`, `'Letterwell Primary Book'`, or `'Letterwell Reader'`. Add ` Spaced` to a name for its Spaced family, for example `'Letterwell Reader Spaced'`.
- `font-weight` picks the weight: any value from 400 to 700, for example `400`, `500`, `600`, or `700` (or `<b>`). Every family is a variable font, so one file covers every weight.
- Latin letters, kana, and Arabic work with `font-family: "Letterwell Infant"` alone. Chinese characters and kanji need the `letterwell` class, described next.

### Chinese and Japanese: the class rule

Chinese characters and Japanese kanji share code points, so the font cannot tell them apart. The `letterwell` class decides by language. Inside an element with `class="letterwell"`, text marked `lang="ja"` gets kanji from Klee One, the same hand as the kana, and all other text gets Chinese characters from the Han companion. The nearest `lang` attribute wins, so a Chinese phrase marked `lang="zh"` inside a Japanese page uses the Han companion. Without the class, Chinese characters and kanji come from a system font.

To set the font stack yourself instead, use `"Letterwell Infant", "Letterwell Han Companion", serif` for Chinese and `"Letterwell Infant", "Letterwell Kanji Companion", "Letterwell Han Companion", serif` for Japanese.

A page in English loads the stylesheet (182 KB, or 53 KB when the server compresses it) and one variable font file of 29 to 34 KB for each Letterwell family it uses, which covers every weight from 400 to 700. Common Chinese text adds one or two slices of about 150 KB each, and Japanese adds the kana file (31 KB) and one or two kanji slices. Turn on gzip or Brotli compression for `.css` files on your server.

`demo/index.html` is a larger working example with classroom material, all eight families, their stylistic sets, a weight slider, and read-aloud buttons.

### Stylistic sets

A stylistic set swaps a letter, and every accented form of it, for its other shape. The stored letter stays the same code point. On the web, use `font-feature-settings`, for example `font-feature-settings: "ss01"`. In Word, open the Font dialog, choose the Advanced tab, and pick the number under Stylistic sets. Apps without a stylistic set setting show the default shapes, so pick the family that has the shapes you want (see [Gradual release](#gradual-release)).

| Family | Set | Name in the font | What it does |
| --- | --- | --- | --- |
| Infant, Primary | ss01 | Book-style a | Swaps the single-story a for the two-story a. |
| Primary Book | ss02 | Book-style g | Swaps the single-story g for the two-story g. |
| Primary Book | ss03 | Single-story a | Brings back the a that children write, in a and in æ. |
| Reader | ss03 | Single-story a and g | Brings back the a and g that children write, in a, g, and æ. |

Each Spaced family has the sets of its base family. Primary Book and Reader have no ss01, because their default a is already the book-style a. Infant and Primary have no ss02. Their fonts are the fonts of 1.100, and a new glyph would change them.

![The words "a cat and a hat" in Letterwell Infant with the default single-story a and with ss01.](documentation/images/ss01.png)

![The words "a gray bag" in Letterwell Primary Book by default, with ss02, and with ss03, and in Letterwell Reader by default and with ss03.](documentation/images/stylistic_sets.png)

### Google Docs and Google Slides

Google Docs and Google Slides show only the fonts in the Google Fonts library, and fonts installed on your computer do not appear there. Letterwell Infant and Letterwell Primary will be available in Google Docs and Slides only if Google Fonts accepts them. Primary Book and Reader are not part of that submission.

## Build from source

The build needs Python 3 and the packages in `requirements.txt`.

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python sources/build.py
.venv/bin/python tools/check_rules.py
.venv/bin/python tools/overlay_check.py
```

`sources/build.py` draws every glyph from stroke definitions. Its `SETS` table lists, for each of the four sets, everything that differs: the stroke and serif sizes, the spacing, exit strokes or foot serifs, the default form of a and g, and the stylistic sets. The build runs `sources/variable.py`, which builds the variable families:

1. It draws each family twice from the same stroke code, at wght 400 and wght 700. Every stroke stays its own contour (overlapping contours are allowed in a variable font), so both drawings have the same contours. Where the two drawings split a curve in different places, the build splits both at the same share of the outline, so every glyph has the same points in both.
2. It measures the spacing, the mark positions, and the kerning at each weight, and writes both drawings as UFO sources with a designspace in `sources/masters/`.
3. It compiles each designspace with fontmake to `fonts/variable/<Name>[wght].ttf` and `.woff2`, with a STAT table and the named styles Regular, Medium, SemiBold, and Bold (Regular and Bold in Primary Book and the Spaced families).
4. It cuts the static Regular and Bold files (`fonts/ttf/`, `fonts/webfonts/`) from the variable fonts, removes their overlaps, and hints them with ttfautohint.

The build also copies the web fonts to `demo/fonts/` and writes the character list in `demo/index.html`. `tools/check_rules.py` checks every font in a folder and exits with an error if a check fails. It checks the fixed rules, the GF Latin Core coverage, the default a and g of each family, the stylistic sets of each family, and the loop, counters, link, and ear of the two-story g. `tools/overlay_check.py` checks that letters share their arch, round, and turn (see [One arch, one round, one turn](#one-arch-one-round-one-turn)) and exits with an error if a shared part differs by more than 1 unit. Between Regular and Bold it allows 4.5 units for c and e and 2 units for C and G. The `Makefile` runs the same steps: `make` builds, and `make check` checks the static files, the variable fonts at 400, 500, 600, and 700, the shared parts, and the masters with fontTools' interpolation check.

You can also compile a designspace on its own: `fontmake -m sources/masters/LetterwellInfant.designspace -o variable`.

`make dist` packages the fonts already in `fonts/`. It downloads the full companion fonts with `tools/fetch_companions.py` (pinned versions, checked by SHA-256, never committed), writes `dist/Letterwell-<version>.zip` with `tools/dist.py`, and on a Mac writes `dist/Letterwell-<version>-macOS.pkg` with `installer/macos/build_pkg.sh`. The Windows installer comes from `installer/windows/letterwell.iss` and needs Inno Setup. `.github/workflows/release.yml` builds all three on a `v*` tag and attaches them to the GitHub Release.

Other tools:

- `tools/companions.py` subsets the companion fonts and writes `fonts/css/letterwell.css` and the font block in the demo page. Run `python -I tools/companions.py --css-only` to rewrite only the stylesheet. Its docstring describes a full rebuild from the source fonts.
- `tools/readme_images.py` draws every image in `documentation/images/` from the built fonts.
- `tools/gf_stage.py` stages the two Google Fonts families, Infant and Primary (their variable fonts), in the layout of the google/fonts repository, with METADATA.pb and the article, for checking with fontbakery. Stage them outside this repository: fontbakery otherwise also finds the repository's own `OFL.txt` and reports two license files.

Three constants in `sources/build.py` set the Spaced families of every set: `SPACED_TRACK` (units added to every letter, half on each side), `SPACED_WORD` (how much wider the word space is), and `SPACED_KERN` (a multiplier on the kerning, which the build measures again at the wider spacing).

## Changes in version 1.200

Version 1.200 adds two families and their Spaced families. Letterwell Infant and Letterwell Primary do not change. Their outlines, advances, kerning, and features are those of 1.100, and only the version number in the files is new.

- **Letterwell Primary Book.** Primary with the two-story a as the default a. It keeps the Primary exit strokes, spacing, and figures. The set ss02 gives the two-story g, and ss03 brings back the single-story a.
- **Letterwell Reader.** For grades 3 to 5. It has the stroke, the serifs, and the x-height of Primary, with the two-story a and g as the default letters and foot serifs in place of exit strokes. The white beside the stem of n is 64 units, against 73 in Primary. The word space is 280 units, against 310. The t rises 150 units above the x-height, against 190. The figures are 500 units wide in Regular, against 520. The set ss03 brings back the single-story a and g.
- **The two-story g.** A new letter with an upper bowl, a closed loop, a link as thick as a stem, and an ear as thick as the bar of t. It is the default g of Reader and the glyph behind ss02 in Primary Book.
- **The æ.** In Primary Book and Reader the æ has the two-story a. The set ss03 brings back the æ of Primary.
- **Spaced families.** Letterwell Primary Book Spaced and Letterwell Reader Spaced add the same space as the other Spaced families.
- **Checks.** `tools/check_rules.py` checks the default a and g and the stylistic sets of each family, and it measures the two-story g. `tools/overlay_check.py` covers all eight families.
- **Installers and stylesheet.** The installers add 20 fonts: the 16 static Letterwell files and the 4 companion fonts. The stylesheet and the demo page have all eight families.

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
- Letterwell Primary Book and Letterwell Reader are previews, and they are available only from this repository. The two-story g, the two-story a with an exit stroke, the æ with the two-story a, and the tighter spacing of Reader need a type designer's review before either family goes further.
- Infant and Primary have no book-style g. The set ss02 is in Primary Book only, because a new glyph would change the Infant and Primary fonts.
- The feminine ordinal (ª) keeps the single-story a in every family.
- The variable fonts interpolate in a straight line from 400 to 700, with no avar table. Their outlines keep overlapping strokes. The static files have the overlaps removed.
- The shared parts match exactly only in Regular and Bold. At Medium and SemiBold the ends of c and e leave the oval of o by up to 4.2 units, and the ends of C and G leave the O by up to 1.5 units (see [One arch, one round, one turn](#one-arch-one-round-one-turn)).
- On web pages, the companion fonts for Chinese, Japanese, and Arabic are scaled and set to Letterwell's line height. In desktop apps they are the plain upstream fonts, so they keep their own size and line height. On the web, their Bold stays lighter than Letterwell Bold, because each companion already uses its heaviest weight.
- The installers are unsigned, so macOS and Windows warn before they open them. See [Install on a computer](#install-on-a-computer).
- Letterwell does not cover Korean, Vietnamese, Greek, or Cyrillic.
- Web testing so far covers Chrome on macOS. The companion fonts use `ascent-override` and `descent-override`. Safari support for these needs a test on an iPad before classroom use.
- In Regular, the marks on ï, ĭ, and ī are a little wider than the i. Kerning keeps the next letter clear.

## License and credits

Letterwell is copyright 2026 The Letterwell Project Authors (https://github.com/markpaik/letterwell-fonts) and licensed under the SIL Open Font License 1.1. The license is in [OFL.txt](OFL.txt), with copies in `fonts/ttf/` and `fonts/webfonts/`.

The companion fonts are by their own authors and licensed under the SIL Open Font License 1.1: LXGW WenKai GB by LXGW, Klee One by Fontworks, and Noto Naskh Arabic by the Noto Project Authors. Their license files are in `fonts/webfonts/companions/`, and each full font in the installers and the ZIP has its license file in its own folder.

References:

- Zorzi, M., Barbiero, C., Facoetti, A., Lonciari, I., Carrozzi, M., Montico, M., Bravar, L., George, F., Pech-Georgel, C., and Ziegler, J. C. (2012). Extra-large letter spacing improves reading in dyslexia. *Proceedings of the National Academy of Sciences*, 109(28), 11455–11459.
- Walker, S., and Reynolds, L. (2003). Serifs, sans serifs and infant characters in children's reading books. *Information Design Journal*, 11(2/3), 106–122.
