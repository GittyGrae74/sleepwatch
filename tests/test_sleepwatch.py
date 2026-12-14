# SPDX-License-Identifier: GPL-3.0-or-later
"""Logic tests for Sleepwatch:  make test   (or  python3 -m unittest discover tests)

Safe to run on your own desktop while Sleepwatch is running: HOME points at a
temporary folder, and the clock, idle timer, media players, windows, alarm sound
and pactl are all faked. Nothing opens, plays or changes volume.
"""
import importlib.machinery
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import threading
import atexit
import time as real_time
import types
import unittest

HOME = tempfile.mkdtemp(prefix="sleepwatch-test-")
atexit.register(shutil.rmtree, HOME, True)
os.environ["HOME"] = HOME  # before loading: the module works out its paths from HOME
sys.dont_write_bytecode = True

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "sleepwatch")
_loader = importlib.machinery.SourceFileLoader("sleepwatch_under_test", SRC)
sw = importlib.util.module_from_spec(importlib.util.spec_from_loader(_loader.name, _loader))
_loader.exec_module(sw)
assert sw.HOME == HOME, "refusing to run against the real home folder"


class Clock:
    """Stands in for the time module inside sleepwatch."""
    def __init__(self):
        self.t = 1_800_000_000.0
        self.CLOCK_MONOTONIC = real_time.CLOCK_MONOTONIC

    def time(self):
        return self.t

    def sleep(self, sec):
        self.t += sec

    def clock_gettime(self, which):
        return real_time.clock_gettime(which)


class FakeMixer:
    """Stands in for pactl: streams are {index: [volumes, name, pid]}."""
    def __init__(self, delay=0.0):
        self.streams = {}
        self.delay = delay
        self.lock = threading.Lock()

    def add(self, index, vol, name="firefox", pid="100"):
        self.streams[index] = [[vol, vol], name, pid]

    def vol(self, index):
        return self.streams[index][0][0]

    def list(self):
        with self.lock:
            return [(i, list(v), n, p) for i, (v, n, p) in self.streams.items()]

    def set(self, index, vols):
        if self.delay:
            real_time.sleep(self.delay)
        with self.lock:
            if index in self.streams:
                self.streams[index][0] = [round(v) for v in vols]


class Base(unittest.TestCase):
    def setUp(self):
        for d in (sw.DATA_DIR, sw.CONFIG_DIR):
            shutil.rmtree(d, ignore_errors=True)
        self.clock = Clock()
        sw.time = self.clock
        self.last_input = self.clock.t
        self.in_hours = True
        self.mixer = FakeMixer()
        self.played = []
        self.app = self.make_app()

    def tearDown(self):
        sw.time = real_time

    def make_app(self):
        app = sw.SleepWatch()
        app.ducker = sw.Ducker(self.mixer.list, self.mixer.set, threaded=False)
        app.idle_seconds = lambda: self.clock.t - self.last_input
        app.in_watch_window = lambda now: self.in_hours
        app.play_alarm = lambda path=None: self.played.append(path)
        app.stop_alarm = lambda: None
        app.show_alarm_window = lambda: None
        app.close_alarm_window = lambda: None
        app.play_soft = lambda path, volume: None
        app.notify = lambda *a: None
        app.asked = []
        app.ask_about_audio = lambda player, title: app.asked.append((player, title))

        def show_check_box():
            app.check_box = True
            app.check_shown_at = self.clock.t
            app.check_countdown = types.SimpleNamespace(set_text=lambda t: None)

        def close_check_box():
            app.check_box = None

        def show_orb(on_click=None):
            app.orb_win = True

        def close_orb():
            app.orb_win = None
        app.show_check_box, app.close_check_box = show_check_box, close_check_box
        app.show_orb, app.close_orb = show_orb, close_orb
        return app

    # helpers
    def wait(self, sec, step=1.0, fast=True, ticks=True):
        """Let `sec` seconds pass, running the 1 s and 10 s timers as the app would."""
        end = self.clock.t + sec
        while self.clock.t < end - 1e-9:
            self.clock.t = min(end, self.clock.t + step)
            if fast:
                self.app.fast_tick()
            if ticks and int(self.clock.t) % sw.CHECK_EVERY_SEC == 0:
                self.app.tick()

    def move(self):
        self.last_input = self.clock.t

    def limit(self):
        return self.app.cfg["idle_limit_min"] * 60


class SleepDetection(Base):
    def test_awake_until_the_limit(self):
        self.wait(self.limit() - 20)
        self.assertEqual(self.app.state, sw.AWAKE)
        self.assertFalse(self.app.ringing)

    def test_asleep_at_the_limit_rings(self):
        start = self.last_input
        self.wait(self.limit() + 10)
        self.assertEqual(self.app.state, sw.ASLEEP)
        self.assertTrue(self.app.ringing)
        self.assertEqual(self.app.ring_reason, "sleep")
        self.assertAlmostEqual(self.app.sleep_start, start, delta=1)

    def test_no_sleep_detected_outside_hours(self):
        self.in_hours = False
        self.wait(self.limit() + 60)
        self.assertEqual(self.app.state, sw.AWAKE)
        self.assertFalse(self.app.ringing)

    def test_alarm_off_still_records_the_sleep(self):
        self.app.cfg["alarm_enabled"] = False
        self.wait(self.limit() + 10)
        self.assertEqual(self.app.state, sw.ASLEEP)
        self.assertFalse(self.app.ringing)

    def test_waking_logs_the_sleep(self):
        start = self.last_input
        self.app.cfg["alarm_enabled"] = False
        self.wait(self.limit() + 300)
        self.move()
        self.wait(10)
        self.assertEqual(self.app.state, sw.AWAKE)
        with open(sw.SLEEPS_FILE) as f:
            a, b = (float(x) for x in f.read().split(","))
        self.assertAlmostEqual(a, start, delta=1)
        self.assertAlmostEqual(b, start + self.limit() + 300, delta=10)

    def test_end_of_hours_stops_the_alarm(self):
        self.wait(self.limit() + 10)
        self.assertTrue(self.app.ringing)
        self.in_hours = False
        self.wait(10)
        self.assertFalse(self.app.ringing)


class AlarmAndChecks(Base):
    def ring(self):
        self.wait(self.limit() + 10)
        self.assertTrue(self.app.ringing)

    def test_input_stops_the_alarm_and_starts_checks(self):
        self.ring()
        self.wait(5)
        self.move()
        self.wait(1, ticks=False)
        self.assertFalse(self.app.ringing)
        self.assertEqual(self.app.check_no, 1)

    def test_input_in_the_first_half_second_is_ignored(self):
        self.ring()
        self.app.ring_started = self.clock.t
        self.clock.t += 0.3
        self.move()
        self.app.fast_tick()
        self.assertTrue(self.app.ringing)

    def test_three_checks_then_done(self):
        self.ring()
        self.move()
        self.wait(1, ticks=False)
        interval = self.app.cfg["check_interval_min"] * 60
        for n in (1, 2, 3):
            self.assertEqual(self.app.check_no, n)
            self.wait(interval + self.app.cfg["check_quiet_sec"])
            self.assertTrue(self.app.check_box, f"check {n} should show")
            self.app.check_clicked()
            self.move()
        self.assertEqual(self.app.check_no, 0)
        self.assertFalse(self.app.ringing)

    def test_check_waits_for_a_quiet_spell(self):
        self.ring()
        self.move()
        self.wait(1, ticks=False)
        for _ in range(self.app.cfg["check_interval_min"] * 60 + 120):
            self.move()  # busy the whole time
            self.wait(1)
        self.assertFalse(self.app.check_box)

    def test_missed_check_rings_again(self):
        self.ring()
        self.move()
        self.wait(1, ticks=False)
        self.wait(self.app.cfg["check_interval_min"] * 60 + self.app.cfg["check_quiet_sec"])
        self.assertTrue(self.app.check_box)
        self.wait(sw.CHECK_TIMEOUT_SEC + 1)
        self.assertTrue(self.app.ringing)
        self.assertEqual(self.app.ring_reason, "missed check")

    def test_test_alarm_has_no_checks(self):
        self.app.start_ringing("test")
        self.wait(5, ticks=False)
        self.move()
        self.wait(1, ticks=False)
        self.assertFalse(self.app.ringing)
        self.assertEqual(self.app.check_no, 0)


class Ducking(Base):
    def setUp(self):
        super().setUp()
        self.mixer.add(1, 60000)
        self.mixer.add(2, 30000, name="spotify", pid="200")
        self.d = self.app.ducker

    def test_lowers_saves_and_restores(self):
        self.d.start(0.2)
        self.assertEqual((self.mixer.vol(1), self.mixer.vol(2)), (12000, 6000))
        self.assertTrue(os.path.exists(sw.DUCK_FILE))
        self.d.stop()
        self.assertEqual((self.mixer.vol(1), self.mixer.vol(2)), (60000, 30000))
        self.assertFalse(os.path.exists(sw.DUCK_FILE))

    def test_not_lowered_twice(self):
        self.d.start(0.2)
        self.d.scan()
        self.assertEqual(self.mixer.vol(1), 12000)
        self.d.stop()
        self.assertEqual(self.mixer.vol(1), 60000)

    def test_new_sound_lowered_on_scan(self):
        self.d.start(0.2)
        self.mixer.add(3, 50000)
        self.d.scan()
        self.assertEqual(self.mixer.vol(3), 10000)
        self.d.stop()
        self.assertEqual(self.mixer.vol(3), 50000)

    def test_scan_after_stop_does_nothing(self):
        self.d.start(0.2)
        self.d.stop()
        self.mixer.add(3, 50000)
        self.d.scan()
        self.assertEqual(self.mixer.vol(3), 50000)

    def test_a_replaced_stream_is_left_alone(self):
        self.d.start(0.2)
        self.mixer.streams[1] = [[40000, 40000], "firefox", "999"]  # same index, new process
        self.d.stop()
        self.assertEqual(self.mixer.vol(1), 40000)
        self.assertEqual(self.mixer.vol(2), 30000)

    def test_recovers_after_a_crash(self):
        self.d.start(0.2)
        fresh = sw.Ducker(self.mixer.list, self.mixer.set, threaded=False)
        fresh.recover()
        self.assertEqual((self.mixer.vol(1), self.mixer.vol(2)), (60000, 30000))
        self.assertFalse(os.path.exists(sw.DUCK_FILE))

    def test_recovers_from_a_beta2_file(self):
        self.mixer.set(1, [9000, 9000])
        os.makedirs(sw.DATA_DIR, exist_ok=True)
        with open(sw.DUCK_FILE, "w") as f:
            json.dump({"1": [[60000, 60000], "firefox"]}, f)  # no pid in beta 2
        sw.Ducker(self.mixer.list, self.mixer.set, threaded=False).recover()
        self.assertEqual(self.mixer.vol(1), 60000)

    def test_rising_alarm_lowers_other_sound_gradually(self):
        self.app.start_ringing("test")
        first = self.mixer.vol(1)
        self.assertGreater(first, 50000)  # starts only a little lower
        while self.app.ramp_step():
            pass
        self.assertEqual(self.mixer.vol(1), 12000)  # 20% at the end
        self.app.stop_ringing()
        self.assertEqual(self.mixer.vol(1), 60000)

    def test_setting_off_leaves_sound_alone(self):
        self.app.cfg["duck_others"] = False
        self.app.start_ringing("test")
        self.app.stop_ringing()
        self.assertEqual(self.mixer.vol(1), 60000)

    def test_new_sound_caught_while_ringing(self):
        self.app.cfg["ramp"] = False
        self.app.start_ringing("test")
        self.mixer.add(3, 50000)
        self.wait(sw.DUCK_SCAN_SEC + 1, ticks=False)
        self.assertEqual(self.mixer.vol(3), 10000)

    def test_worker_keeps_order_even_when_pactl_is_slow(self):
        slow = FakeMixer(delay=0.02)
        slow.add(1, 60000)
        d = sw.Ducker(slow.list, slow.set, threaded=True, subscribe=False)
        t0 = real_time.monotonic()
        d.start(0.1)
        for f in (0.2, 0.3, 0.4, 0.5):
            d.set_factor(f)
        d.stop()
        self.assertLess(real_time.monotonic() - t0, 0.01, "the main thread must not wait")
        d.close()
        self.assertEqual(slow.vol(1), 60000, "a late step must not land after the restore")


class VideoMode(Base):
    def play(self, title="A video", kind="video"):
        self.app.media_latest = (kind, "firefox", title)

    def test_video_pauses_the_sleep_rule(self):
        self.play()
        self.wait(self.limit() + 60, fast=False)
        self.assertEqual(self.app.state, sw.AWAKE)
        self.assertIsNotNone(self.app.video)

    def test_moving_answers_an_orb(self):
        self.play()
        self.wait(self.app.video_avg_min() * 60 + 10)
        self.assertTrue(self.app.orb_win)
        self.wait(5, ticks=False)
        self.move()
        self.wait(1, ticks=False)
        self.assertFalse(self.app.orb_win)
        self.assertEqual(self.app.orbs_ignored, 0)
        self.assertGreater(self.app.orb_snooze_until, self.clock.t)

    def test_ignored_orbs_lead_to_the_alarm(self):
        self.play()
        self.wait(self.app.video_avg_min() * 60 + 10)
        self.wait(sw.ORB_EVERY * sw.ORBS_BEFORE_COUNTDOWN + 10)
        self.assertIsNotNone(self.app.countdown_start)
        self.assertFalse(self.app.ringing)
        self.wait(self.limit() / 2 + 2)
        self.assertTrue(self.app.ringing)

    def test_autoplay_keeps_one_session_but_records_each_video(self):
        self.play("First")
        self.wait(600)
        start = self.app.video["start"]
        self.play("Second")
        self.wait(400)
        self.assertEqual(self.app.video["start"], start, "orb timing must carry on")
        self.app.media_latest = None
        self.wait(sw.VIDEO_GONE_SEC + 20)
        self.assertIsNone(self.app.video)
        lengths = sorted(self.app.learned_lengths())  # minutes, give or take a 10 s check
        self.assertEqual(len(lengths), 2)
        self.assertAlmostEqual(lengths[0], 400 / 60, delta=0.4)
        self.assertAlmostEqual(lengths[1], 600 / 60, delta=0.4)

    def test_short_videos_not_learned(self):
        self.play("Short")
        self.wait(60)
        self.play("Long")
        self.wait(300)
        self.app.media_latest = None
        self.wait(sw.VIDEO_GONE_SEC + 20)
        lengths = self.app.learned_lengths()
        self.assertEqual(len(lengths), 1)
        self.assertAlmostEqual(lengths[0], 5, delta=0.4)

    def test_music_ignored_by_default(self):
        self.play(kind="audio")
        self.wait(self.limit() + 20)
        self.assertIsNone(self.app.video)
        self.assertEqual(self.app.state, sw.ASLEEP)

    def test_music_counted_when_set(self):
        self.app.cfg["audio_mode"] = "count"
        self.play(kind="audio")
        self.wait(self.limit() + 20, fast=False)
        self.assertIsNotNone(self.app.video)
        self.assertEqual(self.app.state, sw.AWAKE)


if __name__ == "__main__":
    unittest.main()
