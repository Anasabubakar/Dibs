<div align="center">

<h1>Dibs</h1>

<h3>I call dibs on my keyboard.</h3>

<p>Can an AI agent work in one window while you keep typing in another?<br>
Dibs is an open-source experiment in sharing one Windows session without fighting over focus.</p>

<p>
<a href="https://github.com/Anasabubakar/Dibs/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/Anasabubakar/Dibs/ci.yml?branch=main&style=for-the-badge&label=CI&logo=githubactions"></a>
<a href="https://github.com/Anasabubakar/Dibs/releases"><img alt="Releases" src="https://img.shields.io/github/v/release/Anasabubakar/Dibs?include_prereleases&style=for-the-badge&color=265747"></a>
<a href="LICENSE"><img alt="MIT" src="https://img.shields.io/badge/license-MIT-266b86?style=for-the-badge"></a>
<a href="CONTRIBUTING.md"><img alt="PRs welcome" src="https://img.shields.io/badge/PRs-welcome-408445?style=for-the-badge"></a>
</p>
<p>
<img alt="Windows" src="https://img.shields.io/badge/Windows-11-0078d4?style=flat-square">
<img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776ab?style=flat-square&logo=python&logoColor=white">
<img alt="Status" src="https://img.shields.io/badge/Status-Research_preview-764807?style=flat-square">
</p>

[Quick start](#quick-start) · [Releases](https://github.com/Anasabubakar/Dibs/releases) · [Roadmap](#roadmap) · [Contribute](CONTRIBUTING.md) · [Report a result](https://github.com/Anasabubakar/Dibs/issues/new/choose)

</div>

## 🔥 News

**[Try native Windows control](#native-windows).** Leave Notepad in the background and keep typing in your own window. You can also [connect a browser tab](#existing-tab).

## ✨ Why Dibs?

You give an agent a ten-minute job. A blue border appears. Now you have ten minutes to watch it use your laptop.

What if you could leave it a window and get on with your day? The goal is to keep your files and signed-in apps in one Windows session. A second monitor may keep the agent's window visible, but the keyboard still has to know who gets the next key.

Dibs tests Windows controls, cooperating tabs and a selected tab through a Chrome extension. ChatGPT integration and virtual display management are future experiments.

## What counts as progress?

You should be able to hand an agent one window, swipe to yours and keep working on the same computer. Every new control method must answer four questions.

- Can the agent work inside an existing app session without another login or a copied profile?
- Can you type and move the pointer in your own window without either side interrupting the other?
- Does the agent stay inside the target you selected and stop when you take it back?
- What still needs testing on a physical desktop?

The native path now targets a single Notepad window. General file access, arbitrary applications, native dialogs and independent pointer control remain open. Test the same Windows session on a physical desktop before claiming workspace independence.

<a id="native-windows"></a>
## Experiment 06 · Notepad on another desktop

Install Python 3.12 with Tk on Windows. From a source checkout or the extracted **Dibs-native-Windows** Actions artifact, double-click **Run Dibs Windows.cmd** in the agent folder. You can also run `py -3.12 agent/try_windows.py`. No model or API key is required for the interactive test.

1. Copy the marker from Dibs into a **new blank Notepad window**. Use a separate window with one document. The marker must be the entire document, with no trailing newline. Use disposable text only.
2. First leave Notepad behind the test window on the same desktop. Press Start and type the sample over ten seconds. Esc stops the trial. Check the ten lines in Notepad.
3. Repeat with a fresh marker and a fresh document. Press Win+Tab, create Desktop 2 and move only the Notepad window there. Return to Dibs on Desktop 1. Press Start and type again.
4. Record Windows and Notepad versions, confirmed edits, edits on another desktop, overlap count, exact sentence and any unexpected focus change. Never post the marker or document. A successful cross-desktop trial needs ten confirmed edits on **another** desktop, exact typing, at least two edits near printable key releases and no focus loss. An unknown workspace is inconclusive.

**Use an agent instead.** Install [the MCP dependencies](agent/requirements.txt) in a virtual environment with `python -m pip install -r agent/requirements.txt`. Register a separate local stdio server with the environment's Python executable and the absolute path to [windows_agent.py](agent/windows_agent.py) as the only argument. Ask it to call `prepare_notepad` and wait. Put that marker in a blank Notepad window as above. Switch away and ask it to call `append_notepad` for each paragraph, check `notepad_status`, then call `stop_notepad`. Include line breaks where needed. The first edit replaces the marker. Later edits append to the draft.

The server allows ten edits of up to 1,000 characters each within three minutes. Dibs checks the local contents of candidate Notepad controls for the marker, binds one window and process, and checks its draft before and after writes. The tools return status and counts. They do not save the file or expose document text. Notepad may retain unsaved sessions. Returning focus to the paired window stops work when detected. Focus sampling and edits are not atomic. Check the document if interrupted and never use valuable notes. Unsupported controls, tabbed layouts and elevated windows may fail verification.

The [Windows CI test](checks/notepad.py) uses an MCP client, a real Notepad process and simulated foreground entry updates. It cannot establish physical typing, Windows 11 Task View behavior or control by the built-in ChatGPT desktop agent.

<a id="existing-tab"></a>
## Experiment 05 · Use an existing tab

Use the [local MCP setup](#experiment-04--send-a-draft-from-an-mcp-agent) below and reload extension version 0.5.0. Leave the server running. Use an empty, disposable, standalone textarea in an already-open tab. The site can read and autosave any edits. Avoid sensitive pages.

1. Ask your agent to call `connect_tab` once and show the private setup link. Open it locally in the same Chrome profile.
2. Press **Ctrl+Shift+Y** on the setup page. Leave it open after it says **Paired**.
3. Click the empty text area in your chosen tab and press **Ctrl+Shift+L**. On Mac use Command instead of Ctrl. Check `chrome://extensions/shortcuts` if a shortcut is taken.
4. When Dibs prompts you, switch tabs in that same window. Keep working. The target must be hidden. Ask the agent to follow this example.

> Wait for tab_progress to say armed. Use edit_tab to append “First”, append “ draft”, then replace the draft with “Revised draft”. After each step, wait for the confirmed count to increase and the state to return to armed. If it stops, do not retry.

5. Return to the target to stop and review. Closing the setup page also disconnects the agent. Previous edits remain. A fresh connection requires a new link and an empty field.

One session lasts at most two minutes and accepts up to ten edits of 2,000 characters each. The agent receives counts and state. It cannot read the page, click, submit or select a different target through these tools. Forms, rich editors, iframes and visible second windows are outside this test. If the site replaces the field or changes its value, Dibs stops on the next check.

The [Chrome test](checks/live.cjs) uses two tabs with a disposable local sign-in and the [MCP client](checks/live.py). This does not establish compatibility with any particular third-party account or ChatGPT's built-in computer control.

## 🧪 How it works

| Your window | Worker window | What Dibs checks |
|---|---|---|
| You type the sample | A second process creates a fresh challenge | The selected control still belongs to the worker |
| You keep typing | Dibs writes a reply directly to that control | The reply matches when read back |
| You finish the sentence | The tenth round ends | Final text, overlapping activity and detected focus losses |

Dibs uses no global keyboard hooks, clipboard paste or mouse injection. Optional JSON reports contain layout, relative timings, counts and verdicts. Your sentence stays out of the report.

<a id="quick-start"></a>
## 🏁 Quick start

Install Python 3.12 with Tk on Windows 11. Download a [release](https://github.com/Anasabubakar/Dibs/releases), extract it and double-click **Run Dibs.cmd**, or run from source.

```powershell
git clone https://github.com/Anasabubakar/Dibs.git
cd Dibs
py -3.12 dibs.py
```

1. Leave the worker visible for the first run. Click **Start** in the typing window.
2. Type the displayed sentence once over ten seconds. Keep the typing field focused. Press Esc to cancel.
3. Save the optional JSON report. Repeat with the worker covered, then on another Task View desktop. Move it **before** starting. If you already have a second physical or virtual monitor, try that separately.

The selected layout is self-reported. Dibs does not install a display driver or change your monitor settings. On the main branch, Stop or a loss of focus ends the run immediately. Start becomes available again once the worker replies. If the worker times out, reopen Dibs. In v0.1.0-alpha.1, you may also need to reopen Dibs after cancelling mid-round.

## Experiment 02 · Two browser tabs

From the repository root run `python -m http.server 8765 --bind 127.0.0.1 --directory browser` and open `http://127.0.0.1:8765/`. This experiment ships in source only. Open the worker once, return to the first tab and press Start. Type the sample over ten seconds. Stop the server with Ctrl+C when finished.

Both pages cooperate through BroadcastChannel. The worker reads a random marker from local storage, updates its own field without requesting focus and replies with the value. The typing tab removes the marker when the trial ends. A crash can leave a random marker behind. Only use disposable sample text.

A pass needs ten verified replies from an unfocused worker, exact text and at least two replies within one second of input. Hidden counts replies where the browser reported the worker tab hidden. A separate visible window can be unfocused too. This tests same-origin storage and scripted form updates. Existing logins, unrelated sites and desktop input routing remain untested.

## Experiment 03 · Choose a tab

1. From the source checkout, open `chrome://extensions`, turn on Developer mode and select **Load unpacked**. Pick the `extension` folder containing [manifest.json](extension/manifest.json).
2. Run `python -m http.server 8765 --bind 127.0.0.1 --directory browser`. Open `http://127.0.0.1:8765/scratch.html` twice in the same Chrome window.
3. Click the empty pad in one tab and press **Ctrl+Shift+Y** (**Command+Shift+Y** on Mac). If the shortcut is taken, assign it in `chrome://extensions/shortcuts`.
4. When the Dibs notice appears, switch to the other tab within 20 seconds. Type there for about 15 seconds. Return to the first tab and look for ten numbered lines. Returning early stops the run. Press Escape before switching to cancel.
5. Close the pads, stop the server with Ctrl+C and remove the unpacked extension when done.

Use disposable scratchpads only. The extension requests activeTab and scripting when you invoke it. It writes fixed sample lines to the selected top-level textarea and emits input events. Sites can observe or autosave those edits. It skips nonempty fields and forms, leaves partial output in place and never submits. It requires a hidden tab, so two visible windows do not qualify. This experiment uses your browser profile but does not test authenticated apps or connect an AI agent.

## Experiment 04 · Send a draft from an MCP agent

Use a local agent client that supports MCP over stdio. This experiment adds a tool for that client. It does not change ChatGPT's built-in computer control or require a browser login.

1. Load the extension as in Experiment 03, or reload it after pulling these changes. Use version 0.4.0 or later.
2. In the repository root run `python -m venv .venv`. On Windows run `.venv\Scripts\python.exe -m pip install -r agent/requirements.txt`. On macOS or Linux use `.venv/bin/python` as the interpreter.
3. Add a stdio server named **dibs** to your agent client. Use the absolute virtual environment Python path as the command and the absolute path to [agent/server.py](agent/server.py) as its only argument. For clients using an mcpServers JSON object, adapt this Windows example.

```json
{
  "mcpServers": {
    "dibs": {
      "command": "C:/projects/Dibs/.venv/Scripts/python.exe",
      "args": ["C:/projects/Dibs/agent/server.py"]
    }
  }
}
```

4. Ask the agent to “Call open_pad once and show me the private link. Wait for me.” Open that link locally in Chrome. Click the empty pad, use the shortcut and switch to the agent tab within 20 seconds. Leave the pad hidden in the same window.
5. Ask “Check pad_status. When armed, call send_draft with a three-line checklist for testing Dibs, then check pad_status until delivered or stopped.” Return to review. A queued or dispatched result alone does not confirm delivery. If interrupted, check the pad before retrying.

Each link lasts two minutes from creation. Opening another pad replaces the old session. Returning early stops pending writes. A completed edit remains on the page. A closed tab may leave the server waiting until expiry. Keep links and drafts disposable. The link contains a temporary capability that can appear in client logs, chat or browser history. A client with the link can claim the pad. The bridge binds to loopback and sends one draft of up to 2,000 characters. No tool reads the pad or submits its contents.

Run `python checks/agent_smoke.py` in the virtual environment to check stdio and loopback delivery. CI also exercises the real extension in Chrome with a deterministic MCP client.

## Reading a result

- **Passed** requires 10 verified replies, an exact final sentence, printable key releases within the preceding second of at least two replies, and no detected focus loss.
- **Inconclusive** means the evidence was incomplete. A typo or finishing too quickly can cause this.
- **Interrupted** means the field lost focus, the test stopped or the target failed verification.

The report contains relative event times, counts, layout and verdict. Only type the test sentence. The app checks the text locally and excludes it from the report.

This measures a standard EDIT control. It does not prove that pixels stay fresh, that every transient focus change was detected, or that Chrome, Electron or ChatGPT's built-in controller can do the same. No AI client is connected yet.

<a id="roadmap"></a>
## 🗺 Roadmap

- [x] Verify targeted replies across processes and build a Windows test bundle.
- [ ] Compare covered, minimized, Task View and extended-display results on real machines.
- [x] Test two tabs in one browser profile with disposable data.
- [x] Target a selected tab from a browser extension on a script-free page.
- [ ] Measure whether a virtual monitor improves rendering with the preview closed.
- [x] Deliver one draft through local MCP to a selected agent pad.
- [x] Connect to an existing tab and verify multiple edits against a disposable sign-in.

## 🤝 Pick your first contribution

| Interested in | Start here |
|---|---|
| Windows testing | [Share a layout result](https://github.com/Anasabubakar/Dibs/issues/new?template=experiment.yml) |
| Python | Test timing boundaries in [experiment.py](experiment.py) and [test_experiment.py](test_experiment.py) |
| Native controls | Review the target checks and timeouts in [native.py](native.py) |
| Packaging | Reproduce the [build](build.py) and verify its checksum |

Read the [contribution guide](CONTRIBUTING.md), [code of conduct](CODE_OF_CONDUCT.md) and [security policy](SECURITY.md).

### Contributors

<a href="https://github.com/Anasabubakar/Dibs/graphs/contributors"><img src="https://contrib.rocks/image?repo=Anasabubakar/Dibs" alt="Dibs contributors"></a>

## 📦 Releases and tags

[Release notes](CHANGELOG.md) · [All tags](https://github.com/Anasabubakar/Dibs/tags) · [Manual release checklist](docs/releases.md) · [Build artifacts](https://github.com/Anasabubakar/Dibs/actions/workflows/ci.yml)

## License

[MIT](LICENSE) · Anas Abubakar
