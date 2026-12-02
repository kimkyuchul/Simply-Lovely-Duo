<p align="center">
    <img width="900px" src="assets/banner.png" alt="Simply Lovely Duo banner">
</p>

<p align="right">
    <a href="README.md"><b>English</b></a> · <a href="README.ko.md">한국어</a>
</p>

# Simply Lovely Duo

A Claude Code plugin that gets an existing iOS app working on the iPhone Duo.

It does one thing. **It finds what an unadapted app runs into on the Duo, and fixes that.**
Black bars down the sides in landscape. Content sitting under the vertical bar. A layout that
does not follow when the screen opens and gets wider. All of it goes away once the app has been
adapted.

A screen that looks empty on the inner display, or that could be laid out better, is a design
call and not a defect. It leaves those alone.

Run `/duo` and it goes in order. Eight skills, one subagent and a device MCP server carry a
repository from the first environment check to a before-and-after report. Each step keeps its
rules in its own `SKILL.md`, so the scan rules load when it scans and the fix recipes load when
it fixes.

## Who it is useful to

- iOS developers holding an existing app that has never been adapted. It fixes what broke
  instead of rewriting the layout.
- Teams who need evidence to report. Every pose is shot before and after the fix and lands in
  one `report.html`.
- Engineers without the Duo simulator runtime. The code scan still runs, and it finishes before
  anything touches the repository.

## What a run does

<p align="center">
    <img width="640px" src="assets/how-duo-runs.svg" alt="Eight steps run top to bottom. The first three only read. A decision in the middle asks how far to go, and its default exit stops the run without changing anything. Three later steps write outside the plugin, and the last one loops back to re-shoot.">
</p>

| | Skill | What it does | What it leaves |
| --- | --- | --- | --- |
| 1 | `duo-build` | `check_env.py` checks Xcode and the Duo runtime, then `xcodebuild` runs one simulator build | Pass / stop |
| 2 | `duo-map` | Reads `Package.swift`, `@main`, `Info.plist`, and the `.swift` count, superclasses and `import`s per directory | Host table |
| 3 | `duo-scan` | Static scan for `UIScreen.main`, `userInterfaceIdiom` branches, dimension thresholds, doubled safe-area insets, app-made bars and containers, and local wrappers around them. Counts the call sites of each | `.duo/scan.md` |
| 4 | `duo` | Asks where to work and how far to go, through `AskUserQuestion` | Your choice |
| 5 | `duo-stage` | Drops `DuoSweep.swift` and `DuoScreens.swift` into a `Duo/` folder in the app target and adds one line at the launch point. Without `DUO_SWEEP=1` it returns on the first line | `.duo/screens.md`, repo change |
| 6 | `duo-shoot` | Keeps the app up and walks 3 folds × 3 orientations, recording a screenshot plus `window`, `safeAreaInsets` and view count per screen, then pulls them from the container | `.duo/shots/`, `report.html` |
| 7 | `duo-judge` | Reads the shots and the measurements and keeps only what the fold caused. When a photo cannot settle it, it opens that screen's file | `.duo/findings.md` |
| 8 | `duo-fix` | Groups findings by cause, fixes by call site rather than by screen, and shoots again — or counts the call sites to zero when the scope took no shots. It does not commit | diff, `.duo/plan.md`, after report |

Steps 1 to 3 only read. Nothing changes in the repository until you choose at step 4, and the
default choice ends the run there.

## What you get back

One `report.html`. Every pose of every screen, the findings keyed to the shots that show them,
and, once you run the fix, the same sheet again with the repairs in place. The images are
embedded, so the file travels as one attachment.

<p align="center">
    <img width="900px" src="assets/sample-report-fix.png" alt="The same screen before and after the fix. Before: two poses are ringed in red, content runs under the vertical bar, and the wide pose holds one narrow column of cards. After: the rings are gone, the findings read Fixed in green, content stops at the bar, and the wide pose fills with three columns.">
</p>

Three defects and their repairs, read off one row:

| | Before | After |
| :- | :- | :- |
| Safe area | Cards run under the vertical bar, which only moved because `safeAreaInsets.left` was subtracted from both sides | Each edge inset separately, so the bar is cleared wherever it lands |
| Readable width | A 390pt cap leaves the 951pt pose mostly empty | The cap lifts and the grid goes to three columns |
| Navigation bar | The app's own bar is pinned to `y=0`, so the top bar covers it | The container's bar is used and sits under the inset |

**These are samples.** `FruitMarket` is a fictional app and the shots are drawn, not captured.
Only the pose windows and safe-area insets are the real measured ones. Open the two pages to
look around: [before the fix](assets/sample-report-before.html) ·
[after the fix](assets/sample-report-after.html). GitHub shows HTML as source, so download the
repository (or the raw file) and open it in a browser.

## How to Use This Skill

### Requirements

| | Without it |
| --- | --- |
| **Xcode 27.1+** | Hard stop. A binary linked against an older SDK cannot use the screen edges and will not stand up the vertical bars, no matter what the code says |
| Duo simulator runtime | No photos. The run falls back to the code-only scan |
| `agent-device` MCP | There is no public API to fold a simulator, so the plugin ships the device tooling. If it fails to load, you fold it twice by hand |
| `UIRequiresFullScreen` off in your app | The two landscape poses photograph a compatibility window instead of your layout, so they are not evidence. Portrait still stands; the run says so and drops to the code-only scan. `UIRequiresFullScreenIgnoredStartingWithVersion` (iOS 26.2+) clears it without removing the key |

No certificate, provisioning profile, or developer account. The simulator builds ad-hoc.

The Duo runtime ships separately from the regular iOS runtime and **both report the same version
string**, so you cannot tell them apart by version. `duo-build` asks each runtime for its
`supportedDeviceTypes` and prints the identifier to use.

### Option A: Claude Code Plugin (recommended)

1. Add the marketplace:

   ```bash
   /plugin marketplace add kimkyuchul/Simply-Lovely-Duo
   ```

2. Install the plugin:

   ```bash
   /plugin install simply-lovely-duo@simply-lovely-duo
   ```

3. Start a new session and run:

   ```
   /duo
   ```

The entry skill checks the environment, maps the repository, scans the code, and then **asks you
where to work and how far to go** before it changes anything.

#### Updating after a release

If Claude Code still shows an older version, refresh the marketplace before updating. Claude Code
reads available versions from your local copy of `.claude-plugin/marketplace.json`:

```bash
/plugin marketplace update simply-lovely-duo
```

#### Project configuration

To offer the plugin to everyone working in a repository, add it to that repository's
`.claude/settings.json`:

```json
{
  "enabledPlugins": {
    "simply-lovely-duo@simply-lovely-duo": true
  },
  "extraKnownMarketplaces": {
    "simply-lovely-duo": {
      "source": {
        "source": "github",
        "repo": "kimkyuchul/Simply-Lovely-Duo"
      }
    }
  }
}
```

Claude Code prompts team members to install it when they open the project.

### Option B: Manual install

1. **Clone** this repository.
2. **Load it as a plugin directory**, following your tool's own skills or plugin installation
   docs. The skills live in `skills/`, the subagent in `agents/`.
3. The device MCP server is declared in `.mcp.json`. A tool that does not read it will run the
   code-only path; everything that needs a simulator will stop.

> Installing the skill folders alone, without the plugin manifest, drops `.mcp.json` and
> `agents/`, which is most of what makes the photo and judgement steps work. Prefer Option A.

### How far it goes

`/duo` asks this before touching anything, and the default is the one that changes nothing.

| | What you get | Does it change the repo? |
| --- | --- | --- |
| **Structure only** (default) | The host map and the code scan | No |
| Code only | The scan's findings fixed, and `BUILD SUCCEEDED`. No shots, no report | Layout code. **It does not commit** |
| Through the report | Every pose shot and judged into one `report.html`, images embedded, ready to send | Two files and one line |
| Through the fix | The report, plus counted fix sites and a second round of shots | Layout code. **It does not commit** |

The default is the read-only one because changing someone else's repository is the hard thing to
undo.

**Code only** fixes what a photograph was never evidence for. The lines the scan finds draw
correctly today and go wrong when the window changes, so dropping the shots costs nothing there
— and it is the only lane that runs on a Mac without the Duo runtime. Its evidence is the fixed
symbol's call sites going to zero, plus the build. What it cannot see is a size read once and
kept, which shows up when the app is unfolded and not in a scan; the question says so when it
asks.
