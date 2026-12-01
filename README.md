<p align="center">
    <img width="900px" src="assets/banner.png" alt="Simply Lovely Duo banner">
</p>

<p align="right">
    <a href="README.md"><b>English</b></a> · <a href="README.ko.md">한국어</a>
</p>

# Simply Lovely Duo

Minimal **iPhone Duo** support for iOS codebases, as a Claude Code plugin — eight skills, one
subagent, and a device MCP server that walk a repository from "can this Mac even build it" to a
before-and-after report of what the fold broke.

**It fixes what breaks, and nothing else.** A screen that looks cramped on the inner display is a
design decision, not a defect, so this plugin leaves it alone. The scope ends where the app stops
working. Picking that line is the whole point: a fold is one more size class, not a redesign
brief, and treating it as a redesign is how a two-day task becomes a quarter.

A thin entry skill (`/duo`) only sequences the work. Each step's rules live in that step's own
`SKILL.md`, so the agent loads the scan rules when it scans and the fix recipes when it fixes,
instead of carrying all eight into context at once.

## Who this is for

- iOS developers who need an existing app to survive the fold without rewriting its layout.
- Teams who need **evidence** — a single `report.html` with every pose shot, before and after —
  rather than one screenshot and an opinion.
- Engineers without the Duo simulator runtime, who still want the static scan: it reads the code
  for what a photograph cannot show, and runs before anything touches the repository.
- Anyone who wants the floor, not the ceiling. "Make it work" is a finishable task. "Make it
  good on a foldable" is not.

## What a run does

<p align="center">
    <img width="640px" src="assets/how-duo-runs.svg" alt="Eight steps run top to bottom. The first three only read. A decision in the middle asks how far to go, and its default exit stops the run without changing anything. Three later steps write outside the plugin, and the last one loops back to re-shoot.">
</p>

The decision in the middle is the whole design. Everything above it reads; nothing above it writes.
The default exit ends the run with your repository untouched, so the cost of starting is a few
minutes, not a revert.

## What you get back

One `report.html`. Every pose of every screen, the findings keyed to the shots that show them,
and — once you run the fix — the same sheet again with the repairs in place. The images are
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

**These are samples.** `FruitMarket` is a fictional app and the shots are drawn, not captured —
only the pose windows and safe-area insets are the real measured ones. Open the two pages to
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

No certificate, provisioning profile, or developer account — the simulator builds ad-hoc.

The Duo runtime ships separately from the regular iOS runtime and **both report the same version
string**, so you cannot tell them apart by version. `duo-build` asks each runtime for its
`supportedDeviceTypes` and prints the identifier to use.

### Option A: Claude Code Plugin (recommended)

1. Add the marketplace:

   ```bash
   /plugin marketplace add kimkyuchul/simply-lovely-duo
   ```

2. Install the plugin:

   ```bash
   /plugin install duo@simply-lovely-duo
   ```

3. Start a new session and run:

   ```
   /duo
   ```

The entry skill checks the environment, maps the repository, scans the code, and then **asks you
where to work and how far to go** before it changes anything.

#### Updating after a release

If Claude Code still shows an older version, refresh the marketplace before updating — Claude Code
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
    "duo@simply-lovely-duo": true
  },
  "extraKnownMarketplaces": {
    "simply-lovely-duo": {
      "source": {
        "source": "github",
        "repo": "kimkyuchul/simply-lovely-duo"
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

> Installing the skill folders alone — without the plugin manifest — drops `.mcp.json` and
> `agents/`, which is most of what makes the photo and judgement steps work. Prefer Option A.

### How far it goes

`/duo` asks this before touching anything, and the default is the one that changes nothing.

| | What you get | Does it change the repo? |
| --- | --- | --- |
| **Structure only** (default) | The host map and the code scan | No |
| Through the report | Every pose shot and judged into one `report.html`, images embedded, ready to send | Two files and one line |
| Through the fix | The report, plus counted fix sites and a second round of shots | Layout code. **It does not commit** |

The default is the read-only one because changing someone else's repository is the hard thing to
undo.
