// opentab.js: bring an open browser tab to the front, or open the URL.
//
// Looks only in the browser you name (edge, chrome or safari) for a tab whose
// URL starts with the given URL. The first match is selected, its window
// raised and the browser activated. Without a match, or when the browser is
// not running, the URL opens in that browser.
//
// Usage: /usr/bin/osascript -l JavaScript opentab.js <browser> <url>

ObjC.import("Foundation");

const sys = Application.currentApplication();
sys.includeStandardAdditions = true;

const BROWSERS = {
  edge: { name: "Microsoft Edge", kind: "chromium" },
  chrome: { name: "Google Chrome", kind: "chromium" },
  safari: { name: "Safari", kind: "safari" },
};

const USAGE = "usage: osascript -l JavaScript opentab.js <edge|chrome|safari> <url>";

// Drop a trailing "#" or "/" so "https://x.io/vault/#" matches
// "https://x.io/vault/#/record/1" and "https://x.io/vault".
function normalize(url) {
  return url.trim().replace(/[#/]+$/, "");
}

function matches(tabUrl, target) {
  if (!tabUrl) return false;
  const url = normalize(tabUrl).toLowerCase();
  const want = target.toLowerCase();
  if (url === want) return true;
  if (!url.startsWith(want)) return false;
  // The match must end at a URL boundary, so "https://x.io" does not match
  // "https://x.io.other.com".
  return "/?#&".includes(url[want.length]);
}

function focus(browser, app, w, t) {
  const win = app.windows[w];
  try {
    if (browser.kind === "safari") win.miniaturized = false;
    else win.minimized = false;
  } catch (e) {}
  if (browser.kind === "safari") win.currentTab = win.tabs[t];
  else win.activeTabIndex = t + 1;
  win.index = 1;
  app.activate();
}

function run(argv) {
  const browser = BROWSERS[(argv[0] || "").trim().toLowerCase()];
  const url = (argv[1] || "").trim();
  if (!browser || !url) throw new Error(USAGE);
  const target = normalize(url);

  log(`${browser.name} ${url}`);
  try {
    const app = Application(browser.name);
    if (app.running()) {
      const urls = app.windows.tabs.url(); // one call: [[url, ...], ...]
      log(`${urls.map((w) => w.length).join("+")} tabs`);
      for (let w = 0; w < urls.length; w++) {
        for (let t = 0; t < urls[w].length; t++) {
          if (!matches(urls[w][t], target)) continue;
          log(`match ${urls[w][t]}`);
          focus(browser, app, w, t);
          return done(`focused ${browser.name}`);
        }
      }
    } else {
      log("not running");
    }
  } catch (e) {
    // No automation permission or the browser is busy: open a new tab.
    log(String(e));
  }

  sys.doShellScript(`/usr/bin/open -a ${quoted(browser.name)} ${quoted(url)}`);
  return done(`opened in ${browser.name}`);
}

function quoted(s) {
  return "'" + s.replace(/'/g, "'\\''") + "'";
}

// The last run's steps go to ~/Library/Logs/opentab.log (overwritten each
// run), to see why no tab was found when Macro Deck starts the script.
const LOG = [];

function log(line) {
  LOG.push(line);
}

function done(result) {
  log(result);
  try {
    $.NSString.alloc
      .initWithUTF8String(LOG.join("\n") + "\n")
      .writeToFileAtomicallyEncodingError(
        $("~/Library/Logs/opentab.log").stringByExpandingTildeInPath,
        true,
        $.NSUTF8StringEncoding,
        null,
      );
  } catch (e) {}
  return result;
}
