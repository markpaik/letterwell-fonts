# Deploy Letterwell to managed computers

This guide is for IT teams that push fonts to many computers. It covers Microsoft Intune for Windows and Jamf Pro for macOS. Both installers come from the [latest release](https://github.com/markpaik/letterwell-fonts/releases/latest).

| Platform | File | Installs to | Needs |
| --- | --- | --- | --- |
| Windows | `Letterwell-<version>-Windows.exe` | `C:\Windows\Fonts`, for all users | Administrator or SYSTEM |
| macOS | `Letterwell-<version>-macOS.pkg` | `/Library/Fonts`, for all users | root |

Each installer adds 20 fonts: the 16 static Letterwell files and 4 companion fonts. Letterwell Primary Book and Letterwell Reader are previews that await a type designer's review.

| File | Font name |
| --- | --- |
| `LetterwellInfant-Regular.ttf` | Letterwell Infant Regular |
| `LetterwellInfant-Bold.ttf` | Letterwell Infant Bold |
| `LetterwellPrimary-Regular.ttf` | Letterwell Primary Regular |
| `LetterwellPrimary-Bold.ttf` | Letterwell Primary Bold |
| `LetterwellPrimaryBook-Regular.ttf` | Letterwell Primary Book Regular |
| `LetterwellPrimaryBook-Bold.ttf` | Letterwell Primary Book Bold |
| `LetterwellReader-Regular.ttf` | Letterwell Reader Regular |
| `LetterwellReader-Bold.ttf` | Letterwell Reader Bold |
| `LetterwellInfantSpaced-Regular.ttf` | Letterwell Infant Spaced Regular |
| `LetterwellInfantSpaced-Bold.ttf` | Letterwell Infant Spaced Bold |
| `LetterwellPrimarySpaced-Regular.ttf` | Letterwell Primary Spaced Regular |
| `LetterwellPrimarySpaced-Bold.ttf` | Letterwell Primary Spaced Bold |
| `LetterwellPrimaryBookSpaced-Regular.ttf` | Letterwell Primary Book Spaced Regular |
| `LetterwellPrimaryBookSpaced-Bold.ttf` | Letterwell Primary Book Spaced Bold |
| `LetterwellReaderSpaced-Regular.ttf` | Letterwell Reader Spaced Regular |
| `LetterwellReaderSpaced-Bold.ttf` | Letterwell Reader Spaced Bold |
| `LXGWWenKaiGB-Medium.ttf` | LXGW WenKai GB Medium |
| `KleeOne-SemiBold.ttf` | Klee One SemiBold |
| `NotoNaskhArabic-Regular.ttf` | Noto Naskh Arabic Regular |
| `NotoNaskhArabic-Bold.ttf` | Noto Naskh Arabic Bold |

The companion fonts are the unchanged upstream files, each under its own SIL Open Font License. The installers do not add the variable fonts. If you already deploy Letterwell variable fonts, remove them first, or apps may show each style twice.

## The installers are unsigned

Neither installer carries a code signature. Before you upload one, compare its SHA-256 with the value you expect:

```
shasum -a 256 Letterwell-1.200-macOS.pkg                       # macOS
Get-FileHash .\Letterwell-1.200-Windows.exe -Algorithm SHA256  # Windows PowerShell
```

An installer that Intune or Jamf runs does not show the SmartScreen or Gatekeeper warnings that a person sees. A policy that allows only signed code (for example AppLocker, Windows Defender Application Control, or a Santa rule set) blocks the installers. Add an exception by file hash, or install the fonts from the ZIP with your own script.

## Windows: Intune Win32 app

### Silent commands

Install:

```
Letterwell-1.200-Windows.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP-
```

Install and write a log:

```
Letterwell-1.200-Windows.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP- /LOG="C:\Windows\Temp\Letterwell-install.log"
```

Uninstall:

```
"C:\Program Files\Letterwell Fonts\unins000.exe" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART
```

The uninstaller removes the 20 font files and their entries under `HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts`. A new version installs over an old one, so you do not need to uninstall before an upgrade. If an app holds a font open during an upgrade, Windows replaces that file at the next restart.

### Steps

1. Put `Letterwell-<version>-Windows.exe` alone in a folder, for example `C:\Packages\Letterwell`.
2. Wrap it with the Microsoft Win32 Content Prep Tool:
   ```
   IntuneWinAppUtil.exe -c C:\Packages\Letterwell -s Letterwell-1.200-Windows.exe -o C:\Packages\Output
   ```
3. In the Intune admin center, go to Apps, then Windows, then Add. Choose **Windows app (Win32)** and upload the `.intunewin` file.
4. On the Program page:
   - Install command: `Letterwell-1.200-Windows.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP-`
   - Uninstall command: `"C:\Program Files\Letterwell Fonts\unins000.exe" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART`
   - Install behavior: **System**
   - Device restart behavior: **No specific action**
   - Return codes: keep the defaults. The installer returns 0 when it succeeds.
5. On the Requirements page, set the operating system architecture to x64 and arm64 (and x86 if you still have 32-bit devices). The fonts work on all three.
6. On the Detection rules page, choose **Manually configure detection rules** and add one rule:
   - Rule type: **Registry**
   - Key path: `HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\{ECC2B899-6206-41B5-AFD4-0C4BA447CFB6}_is1`
   - Value name: `DisplayVersion`
   - Detection method: **String comparison**, **Equals**, `1.200` (the version you deploy)
   - Associated with a 32-bit app on 64-bit clients: **No**

   A simpler rule also works: rule type **File**, path `C:\Windows\Fonts`, file `LetterwellInfant-Regular.ttf`, method **File or folder exists**. That rule does not tell versions apart, so it cannot drive an upgrade.
7. Assign the app to device groups as **Required**, or as **Available** for users to install from Company Portal.

The registry key above stays the same in every release, so the same detection rule works for each upgrade when you change the version.

## macOS: Jamf Pro policy

### Silent commands

Install:

```
sudo installer -pkg Letterwell-1.200-macOS.pkg -target /
```

Check what the pkg installs before you deploy it:

```
pkgutil --payload-files Letterwell-1.200-macOS.pkg
```

Check an installed Mac:

```
pkgutil --pkg-info io.github.markpaik.letterwell-fonts
```

Uninstall (run as root):

```
cd /Library/Fonts && rm -f LetterwellInfant-Regular.ttf LetterwellInfant-Bold.ttf \
  LetterwellPrimary-Regular.ttf LetterwellPrimary-Bold.ttf \
  LetterwellPrimaryBook-Regular.ttf LetterwellPrimaryBook-Bold.ttf \
  LetterwellReader-Regular.ttf LetterwellReader-Bold.ttf \
  LetterwellInfantSpaced-Regular.ttf LetterwellInfantSpaced-Bold.ttf \
  LetterwellPrimarySpaced-Regular.ttf LetterwellPrimarySpaced-Bold.ttf \
  LetterwellPrimaryBookSpaced-Regular.ttf LetterwellPrimaryBookSpaced-Bold.ttf \
  LetterwellReaderSpaced-Regular.ttf LetterwellReaderSpaced-Bold.ttf \
  LXGWWenKaiGB-Medium.ttf KleeOne-SemiBold.ttf \
  NotoNaskhArabic-Regular.ttf NotoNaskhArabic-Bold.ttf
pkgutil --forget io.github.markpaik.letterwell-fonts
```

If another tool installed Klee One, LXGW WenKai GB, or Noto Naskh Arabic on your Macs, leave out those files.

### Steps

1. In Jamf Pro, go to Settings, then Computer management, then Packages. Click New and upload `Letterwell-<version>-macOS.pkg`.
2. Go to Computers, then Policies, then New.
3. On the General payload, name the policy (for example "Letterwell fonts 1.200"). Set the trigger to **Recurring Check-in**, and set the execution frequency to **Once per computer**. To offer it in Self Service instead, leave the trigger off and turn on Self Service.
4. On the Packages payload, add the pkg and set the action to **Install**.
5. On the Maintenance payload, you can leave Update Inventory on. Fonts need no restart.
6. Scope the policy to the computers or smart group you want, then save.

A Jamf policy runs the pkg with the `installer` command as root, so the missing signature does not stop it. A package sent through a PreStage enrollment, or as an MDM InstallEnterpriseApplication command, must be signed, so use a policy for this pkg.

For an upgrade, upload the new pkg and point the policy at it, or make a new policy. The new pkg replaces the font files in place.

To make an uninstall policy, use a Files and Processes payload or a script with the uninstall commands above.

## Remove the Even fonts left by version 1.000

Version 1.000 also installed Letterwell Infant Even and Letterwell Primary Even. Later versions do not include them, and installing a later version over 1.000 leaves the two Even files in place. Remove them once on each computer that had 1.000. The commands do nothing on a computer that never had the Even fonts.

Windows (PowerShell, run as SYSTEM or as an administrator, for example as an Intune platform script in the system context):

```
$key = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts'
Remove-ItemProperty -Path $key -Name 'Letterwell Infant Even Regular (TrueType)', 'Letterwell Primary Even Regular (TrueType)' -ErrorAction SilentlyContinue
Remove-Item "$env:WINDIR\Fonts\LetterwellInfantEven-Regular.ttf", "$env:WINDIR\Fonts\LetterwellPrimaryEven-Regular.ttf" -ErrorAction SilentlyContinue
```

If an app holds one of the files open, Windows cannot delete it. Run the script again after the next restart.

macOS (run as root, for example in a Jamf policy with a Files and Processes payload or a script):

```
rm -f /Library/Fonts/LetterwellInfantEven-Regular.ttf /Library/Fonts/LetterwellPrimaryEven-Regular.ttf
```

Quit and reopen any app that was open, so its font menu no longer lists the Even families.

## Chromebooks, iPads, and phones

Google Admin and Apple MDM cannot push desktop font files to ChromeOS, iPadOS, or phones. These devices use Letterwell through web pages that load the stylesheet. See "Use on the web" in the [README](../README.md#use-on-the-web).
