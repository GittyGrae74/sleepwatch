# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks on the real desktop:  make desktop-check

Needs a running sound server (PipeWire or PulseAudio) and a display. Uses a
temporary HOME, and changes the volume of one silent test stream only. Draws the
main and Inspect windows off screen and saves them as PNGs in a temporary folder
to look at by eye.
"""
import importlib.machinery, importlib.util, json, os, subprocess, sys, tempfile, time, types

HOME = tempfile.mkdtemp(prefix="sleepwatch-desktop-")
os.environ["HOME"] = HOME
sys.dont_write_bytecode = True
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "sleepwatch")
OUT = os.path.join(HOME, "pictures")
os.makedirs(OUT)

loader = importlib.machinery.SourceFileLoader("sw", SRC)
spec = importlib.util.spec_from_loader("sw", loader)
sw = importlib.util.module_from_spec(spec)
loader.exec_module(sw)
assert sw.HOME == HOME, "refusing to run against the real home folder"
sw.APP_ID = "local.sleepwatch.test"
from gi.repository import Gtk, GLib, Gst  # noqa: E402

ok = True
def check(name, cond, extra=""):
    global ok
    ok &= bool(cond)
    print(("PASS " if cond else "FAIL ") + name + (f"  [{extra}]" if extra else ""))

# --- ticks and range limits
for span, width in ((600, 1100), (3 * 3600, 1100), (12 * 3600, 1100), (3 * 86400, 1100), (60 * 86400, 1100)):
    step, label, _ = sw.auto_ticks(span, width)
    check(f"ticks for {span/3600:g} h", span / step <= max(8, width / 14) and (label is None or span / label <= width / 75),
          f"tick {step}s label {label}")
now = time.time()
a, b = sw.SleepWatch.clamp_range(now - 60, now)
check("clamp: at least 10 min", abs((b - a) - 600) < 1 and b <= now + 1)
a, b = sw.SleepWatch.clamp_range(now - 1800, now + 3600)
check("clamp: not past now", b <= now + 1 and abs((b - a) - 5400) < 1)
a, b = sw.SleepWatch.clamp_range(now - 200 * 86400, now - 199 * 86400)
check("clamp: not before kept history", a >= now - sw.KEEP_DAYS * 86400 - 1 and abs(b - a - 86400) < 1)
a, b = sw.SleepWatch.clamp_range(now - 500 * 86400, now)
check("clamp: at most the kept history", b - a <= sw.KEEP_DAYS * 86400 + 1)

# --- lowering other sound, on a silent test stream only
Gst.init(None)
TONE = """
import gi; gi.require_version("Gst", "1.0"); from gi.repository import Gst, GLib
Gst.init(None)
p = Gst.parse_launch('audiotestsrc volume=0 is-live=true ! pulsesink '
                     'stream-properties="props,application.name=sw-test-stream"')
p.set_state(Gst.State.PLAYING); GLib.MainLoop().run()
"""
tone = subprocess.Popen([sys.executable, "-I", "-c", TONE])
time.sleep(2.0)
real_streams = sw.other_streams
def only_test():
    return [s for s in real_streams() if s[2] == "sw-test-stream"]
mine = only_test()
check("test stream found", len(mine) == 1, str(mine))

def vols(idx):
    return next((v for i, v, n, p in real_streams() if i == idx), None)

app = sw.SleepWatch()
if mine:
    idx, before, _, _ = mine[0]
    # PipeWire remembers each app's last volume: start from a known full volume, so
    # the late stream below begins there too
    sw.set_stream_volume(idx, [65536] * len(before))
    time.sleep(0.3)
    before = vols(idx)
    d = sw.Ducker(only_test, threaded=False)
    d.start(0.2)
    low = vols(idx)
    check("lowered to about 20%", low and all(abs(v - b * 0.2) < 700 for v, b in zip(low, before)), f"{before} -> {low}")
    check("saved for crash recovery", os.path.exists(sw.DUCK_FILE))
    d.scan()  # again while ringing: must not lower twice
    check("not lowered twice", vols(idx) == low)
    # pretend we crashed: a new instance restores from the file at startup
    sw.Ducker(only_test, threaded=False).recover()
    check("restored after a crash", vols(idx) == before, f"{vols(idx)}")
    check("recovery file removed", not os.path.exists(sw.DUCK_FILE))
tone.terminate()
tone.wait()

# a sound that starts while the alarm rings is lowered at once (pactl subscribe)
d = sw.Ducker(only_test)  # threaded, with pactl subscribe
d.start(0.2)
time.sleep(0.5)
tone = subprocess.Popen([sys.executable, "-I", "-c", TONE])
time.sleep(1.5)
late = only_test()
check("late sound lowered within 1.5 s", late and vols(late[0][0]) and
      all(abs(v - 0.2 * 65536) < 700 for v in vols(late[0][0])), str(late))
d.close()
check("late sound put back", late and all(abs(v - 65536) < 700 for v in vols(late[0][0])),
      str(late and vols(late[0][0])))
tone.terminate()
tone.wait()

# --- alarm volume applied to the players (no sound: player is stopped at once)
app.cfg["alarm_volume"] = 140
app.play_alarm(sw.FALLBACK_SOUND)
check("alarm volume 140% on the player", abs(app.player.get_property("volume") - 1.4) < 1e-6)
app.stop_alarm()
app.start_mix_player(sw.FALLBACK_SOUND)
v = app.mix_players[0].get_property("volume")
check("mix volume scaled", 0.5 * 1.4 - 1e-6 <= v <= 1.0 * 1.4 + 1e-6, f"{v:.2f}")
app.stop_alarm()
app.cfg["alarm_volume"] = 100

# --- windows, drawn off screen
RealWin, RealAppWin = Gtk.Window, Gtk.ApplicationWindow
class Off(Gtk.OffscreenWindow):
    def present(self):  # present() on an off-screen window crashes GTK; nothing to raise
        pass
    def set_transient_for(self, parent):
        pass
Gtk.Window = Off
Gtk.ApplicationWindow = lambda application=None, **kw: Off(**kw)
app.indicator = None

def pump(sec=0.6):
    end = time.time() + sec
    while time.time() < end:
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)
        time.sleep(0.02)

app.build_window()
app.window.set_default_size(1366, 740)
app.window.show_all()
pump()
# the main window scrolls; draw its whole content in one tall off-screen window
content = app.window.get_child().get_child().get_child()
content.get_parent().remove(content)
tall = Off()
tall.set_default_size(1366, 980)
tall.add(content)
tall.show_all()
pump()
tall.get_pixbuf().savev(os.path.join(OUT, "main.png"), "png", [], [])

# settings tiles: every option has hover help, and the summaries follow the settings
missing = []
def walk(widget, tile):
    if isinstance(widget, (Gtk.SpinButton, Gtk.CheckButton, Gtk.ComboBox, Gtk.Scale,
                           Gtk.Button, Gtk.ColorButton)) and not widget.get_tooltip_text():
        missing.append(f"{tile}: {type(widget).__name__} {getattr(widget, 'get_label', lambda: '')()}")
    if isinstance(widget, Gtk.Container) and not isinstance(widget, (Gtk.ComboBox, Gtk.SpinButton,
                                                                       Gtk.Button)):
        for c in widget.get_children():
            walk(c, tile)
for (key, *_), pop in zip(app.TILES, app.popovers):
    walk(pop.get_child(), key)
check("every option has hover help", not missing, "; ".join(missing))
check("six tiles, each with a box", len(app.popovers) == 6 and len(app.tile_summaries) == 6)
app.set_setting("idle_limit_min", 20)
app.set_setting("duck_others", False)
check("tile summaries follow the settings",
      "after 20 min" in app.tile_summaries["when"].get_text()
      and app.tile_summaries["others"].get_text().startswith("Left alone"),
      f"{app.tile_summaries['when'].get_text()} | {app.tile_summaries['others'].get_text()}")
app.set_setting("check_mode", False)  # as the tray menu does
check("check mode from the tray shows in its box",
      app.settings_widgets["check_mode"].get_active() is False)

win = app.open_inspect()
pump()
area = app.areas[-1]
check("inspect opens on last night", area.t1 - area.t0 >= 1800, f"{(area.t1-area.t0)/3600:.1f} h")
win.get_pixbuf().savev(os.path.join(OUT, "inspect_night.png"), "png", [], [])

# drag across the 36-hour graph opens a new inspect window for that part
g36 = next(a for a in app.areas if a.kind == "36h")
x0, x1, _, _ = app.graph_geometry(g36)
n = len(app.inspect_windows)
ev = lambda x: types.SimpleNamespace(button=1, type=sw.Gdk.EventType.BUTTON_PRESS, x=x)
app.drag_begin(g36, ev(x0 + (x1 - x0) * 0.40))
app.drag_motion(g36, ev(x0 + (x1 - x0) * 0.55))
app.drag_end(g36, ev(x0 + (x1 - x0) * 0.55))
pump()
check("drag on 36h graph opens inspect", len(app.inspect_windows) == n + 1)
dragged = app.areas[-1]
check("dragged range about 5.4 h", abs((dragged.t1 - dragged.t0) - 0.15 * 36 * 3600) < 120,
      f"{(dragged.t1-dragged.t0)/3600:.2f} h")
# zoom into 3 hours to see minute marks
dragged.set_range(dragged.t0, dragged.t0 + 3 * 3600)
pump()
app.inspect_windows[-1].get_pixbuf().savev(os.path.join(OUT, "inspect_3h.png"), "png", [], [])
# whole kept history
dragged.set_range(time.time() - 400 * 86400, time.time())
pump()
check("zoomed fully out = kept history", abs((dragged.t1 - dragged.t0) - sw.KEEP_DAYS * 86400) < 5)
app.inspect_windows[-1].get_pixbuf().savev(os.path.join(OUT, "inspect_all.png"), "png", [], [])

Gtk.Window, Gtk.ApplicationWindow = RealWin, RealAppWin
print(f"Pictures to look at: {OUT}")
print("ALL PASS" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
