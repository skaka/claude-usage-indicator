#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════╗
║         Claude Usage Indicator — Linux Mint MATE     ║
║                                                      ║
║  🔴 Red logo  = Peak hours (standard usage)          ║
║  🟢 Green logo = 2× Usage boost — off-peak           ║
║                                                      ║
║  Peak hours: 5am–11am PT, Monday–Friday              ║
║                                                      ║
║  No extra dependencies — uses only pre-installed     ║
║  libraries on Linux Mint MATE                        ║
╚══════════════════════════════════════════════════════╝

Usage:
  python3 pt_indicator.py          ← install & launch
  python3 pt_indicator.py --remove ← uninstall everything
  python3 pt_indicator.py --run    ← run directly (internal)
"""

import sys, os, subprocess, datetime, math, struct, zlib

# ══════════════════════════════════════════════════════════════════════════════
#  Configuration
# ══════════════════════════════════════════════════════════════════════════════

INSTALL_PATH  = os.path.expanduser("~/.local/bin/pt_indicator.py")
AUTOSTART_DIR = os.path.expanduser("~/.config/autostart")
DESKTOP_FILE  = os.path.join(AUTOSTART_DIR, "pt-indicator.desktop")
ICON_BUSY     = "/tmp/pt_busy.png"
ICON_FREE     = "/tmp/pt_free.png"
THIS_FILE     = os.path.abspath(__file__)
UPDATE_SECS   = 20

BUSY_START    = 5    # 5am PT
BUSY_END      = 11   # 11am PT
BUSY_DAYS     = {0, 1, 2, 3, 4}  # Mon–Fri
DAYS_EN       = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]


# ══════════════════════════════════════════════════════════════════════════════
#  PT timezone calculation — stdlib only, no pytz required
# ══════════════════════════════════════════════════════════════════════════════

def get_pt_offset():
    """
    Determines the PT offset from UTC without pytz:
    - PST = UTC-8  (November → March)
    - PDT = UTC-7  (March → November)
    US DST: starts 2nd Sunday of March, ends 1st Sunday of November
    """
    now_utc = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    year    = now_utc.year

    # Second Sunday of March
    march1  = datetime.datetime(year, 3, 1)
    days_to_sun = (6 - march1.weekday()) % 7
    dst_start   = march1 + datetime.timedelta(days=days_to_sun + 7)
    dst_start   = dst_start.replace(hour=2)

    # First Sunday of November
    nov1    = datetime.datetime(year, 11, 1)
    days_to_sun = (6 - nov1.weekday()) % 7
    dst_end = nov1 + datetime.timedelta(days=days_to_sun)
    dst_end = dst_end.replace(hour=2)

    is_dst = dst_start <= now_utc < dst_end
    return -7 if is_dst else -8, is_dst


def get_state():
    """Returns (is_busy, pt_now, is_dst)"""
    utc_offset, is_dst = get_pt_offset()
    now_utc = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    now_pt  = now_utc + datetime.timedelta(hours=utc_offset)

    busy = (now_pt.weekday() in BUSY_DAYS) and (BUSY_START <= now_pt.hour < BUSY_END)
    return busy, now_pt, is_dst


def get_local_time():
    """Local time (+3 AST)"""
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(hours=3)


def time_until_next(busy, now_pt):
    """Time remaining until the next status change"""
    if busy:
        target = now_pt.replace(hour=BUSY_END, minute=0, second=0, microsecond=0)
    else:
        if now_pt.weekday() in BUSY_DAYS and now_pt.hour < BUSY_START:
            target = now_pt.replace(hour=BUSY_START, minute=0, second=0, microsecond=0)
        else:
            days = 1
            while True:
                cand = now_pt + datetime.timedelta(days=days)
                if cand.weekday() in BUSY_DAYS:
                    target = cand.replace(hour=BUSY_START, minute=0, second=0, microsecond=0)
                    break
                days += 1
    delta = target - now_pt
    total = max(0, int(delta.total_seconds()))
    h, r  = divmod(total, 3600)
    m     = r // 60
    return f"{h}h {m}m" if h else f"{m}m"


# ══════════════════════════════════════════════════════════════════════════════
#  Anthropic logo — embedded, no external files required
#  Stored as a zlib-compressed, base64-encoded alpha mask
# ══════════════════════════════════════════════════════════════════════════════

import base64

_LOGO_SIZE   = 24
_LOGO_MASK_B64 = (
    "eNqFUbtOQkEQnVluBCzEqFFena+KoL8h8dGZSOz9BYIxxGgUY2FjJxXGBK1MfHR2"
    "tkLjIzEKcvfM/oYDXNQKZ4qzsztnzu4eokHBxhhWDOCfYB5Kp9JhpnA6mRr6JXhU"
    "aL239ohj9WaroGXQTsMNEXmLMR1BGlHmfvsqfM08cUZhpU8wdAVfLG51dQO5VOht"
    "z1lxp9Yhy7QB68/2DjzagdRjj07KxCMvwHZ3EFO0LtinAvCiymXIU1fZoxWxsuDN"
    "w3aUs7Cy3CEYqkFqSqxIV/muUxnN6TbkJLeWO9QrZZjyqjxDxqMifOv0Xc76OCAe"
    "fQWK5HHkSSBBuGdVPlblCPMS4C7OKppVAdaJF3XeEtM58BB81A1wTYbvgSrNtx22"
    "TDgUCoXNpg7MEG3CtedKzY/nePfhTGONz89dVa43v0pT8cTEjxFjicSkwngqGe8Z"
    "0DfiF/iv00HBA9z/BvBNows="
)

def _png_chunk(name, data):
    c = zlib.crc32(name + data) & 0xFFFFFFFF
    return struct.pack('>I', len(data)) + name + data + struct.pack('>I', c)

def _make_logo_png(color_rgb, path):
    """
    Builds a PNG of the Anthropic logo in the given color.
    The alpha mask is embedded in the source — no external file needed.
    """
    cr, cg, cb = color_rgb
    size = _LOGO_SIZE

    # Decompress the alpha mask
    compressed = base64.b64decode(_LOGO_MASK_B64)
    mask = list(zlib.decompress(compressed))

    # Build PNG rows
    raw = b''
    for row in range(size):
        raw += b'\x00'
        for col in range(size):
            a = mask[row * size + col]
            raw += bytes([cr, cg, cb, a])

    compressed_idat = zlib.compress(raw, 9)
    png  = b'\x89PNG\r\n\x1a\n'
    png += _png_chunk(b'IHDR', struct.pack('>IIBBBBB', size, size, 8, 6, 0, 0, 0))
    png += _png_chunk(b'IDAT', compressed_idat)
    png += _png_chunk(b'IEND', b'')

    with open(path, 'wb') as f:
        f.write(png)

def make_busy_png(path, size=24):
    """Anthropic logo in red — peak hours active"""
    _make_logo_png((210, 30, 30), path)

def make_free_png(path, size=24):
    """Anthropic logo in green — off-peak, 2× usage available"""
    _make_logo_png((25, 170, 50), path)


# ══════════════════════════════════════════════════════════════════════════════
#  Uninstall mode  --remove
# ══════════════════════════════════════════════════════════════════════════════

def do_remove():
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("  Removing Claude Usage Indicator")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

    r = subprocess.run(["pkill", "-f", "pt_indicator.py"], capture_output=True)
    print("✓ Indicator stopped" if r.returncode == 0 else "  (was not running)")

    for f in [DESKTOP_FILE, INSTALL_PATH, ICON_BUSY, ICON_FREE]:
        if os.path.isfile(f):
            os.remove(f)
            print(f"✓ Deleted: {f}")

    print("\n✅ Uninstall complete")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    sys.exit(0)


# ══════════════════════════════════════════════════════════════════════════════
#  Install mode
# ══════════════════════════════════════════════════════════════════════════════

def do_install():
    import shutil
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("  Installing Claude Usage Indicator")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

    # [1] Copy script
    print("\n[1/3] Copying script...")
    os.makedirs(os.path.dirname(INSTALL_PATH), exist_ok=True)
    shutil.copy2(THIS_FILE, INSTALL_PATH)
    os.chmod(INSTALL_PATH, 0o755)
    print(f"✓ {INSTALL_PATH}")

    # [2] Configure autostart
    print("\n[2/3] Setting up autostart...")
    os.makedirs(AUTOSTART_DIR, exist_ok=True)
    with open(DESKTOP_FILE, "w") as f:
        f.write(f"""[Desktop Entry]
Type=Application
Name=Claude Usage Indicator
Comment=Anthropic PT peak hours indicator
Exec=python3 {INSTALL_PATH} --run
Terminal=false
StartupNotify=false
X-GNOME-Autostart-enabled=true
""")
    print(f"✓ {DESKTOP_FILE}")

    # [3] Launch now
    print("\n[3/3] Launching indicator...")
    subprocess.run(["pkill", "-f", "pt_indicator.py"], capture_output=True)
    import time; time.sleep(0.5)
    subprocess.Popen(
        ["python3", INSTALL_PATH, "--run"],
        stdout=open("/tmp/pt_indicator.log", "w"),
        stderr=subprocess.STDOUT,
        start_new_session=True
    )
    time.sleep(2)

    ok = subprocess.run(["pgrep", "-f", "pt_indicator.py"], capture_output=True).returncode == 0

    print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    if ok:
        print("  ✅ Indicator is running — check your system tray!")
    else:
        print("  ⚠  Launch failed — check: cat /tmp/pt_indicator.log")
    print("\n  🔴 Red logo  = Peak hours 5am–11am PT (Mon–Fri)")
    print("  🟢 Green logo = 2× Usage boost — off-peak")
    print("\n  Timezone offset:")
    _, is_dst = get_pt_offset()
    diff = 10 if is_dst else 11
    tz   = "PDT (summer)" if is_dst else "PST (winter)"
    print(f"   5am  PT = {5  + diff}:00 your local time  ({tz})")
    print(f"   11am PT = {11 + diff}:00 your local time  ({tz})")
    print("\n  To uninstall:")
    print(f"  python3 {INSTALL_PATH} --remove")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    sys.exit(0)


# ══════════════════════════════════════════════════════════════════════════════
#  Run mode  --run
# ══════════════════════════════════════════════════════════════════════════════

def time_until_next_detailed(busy, now_pt):
    """
    Returns a dict with full time-remaining breakdown:
    days, hours, mins, label, target_day, target_pt
    """
    if busy:
        target = now_pt.replace(hour=BUSY_END, minute=0, second=0, microsecond=0)
    else:
        if now_pt.weekday() in BUSY_DAYS and now_pt.hour < BUSY_START:
            target = now_pt.replace(hour=BUSY_START, minute=0, second=0, microsecond=0)
        else:
            days = 1
            while True:
                cand = now_pt + datetime.timedelta(days=days)
                if cand.weekday() in BUSY_DAYS:
                    target = cand.replace(hour=BUSY_START, minute=0, second=0, microsecond=0)
                    break
                days += 1

    delta     = target - now_pt
    total_s   = max(0, int(delta.total_seconds()))
    d         = total_s // 86400
    h         = (total_s % 86400) // 3600
    m         = (total_s % 3600) // 60

    parts = []
    if d: parts.append(f"{d}d")
    if h: parts.append(f"{h}h")
    if m or not parts: parts.append(f"{m}m")

    return {"days": d, "hours": h, "mins": m, "label": " ".join(parts),
            "target_day": DAYS_EN[target.weekday()],
            "target_pt":  target.strftime("%I:%M %p")}


def show_center_notification(busy, now_pt, is_dst):
    """
    Centered on-screen notification that auto-dismisses after 6 seconds
    or on click.
    """
    import gi
    gi.require_version('Gtk', '3.0')
    from gi.repository import Gtk, Gdk, GLib

    info   = time_until_next_detailed(busy, now_pt)
    tz_lbl = "PDT" if is_dst else "PST"
    diff   = 10 if is_dst else 11

    if busy:
        icon_ch  = "🚫"
        bg_color = "#c0392b"
        title    = "Peak Hours — Standard Usage"
        body     = (f"2× Boost ✅ starts in:\n\n"
                    f"  {info['label']}\n\n"
                    f"  ({info['target_day']} — {info['target_pt']} {tz_lbl})\n"
                    f"  = {info['target_pt'].replace('AM','').replace('PM','')}+{diff} your time")
    else:
        icon_ch  = "✅"
        bg_color = "#27ae60"
        title    = "Off-Peak — 2× Usage Boost Active!"
        if info["days"] >= 1:
            body = (f"Peak hours 🚫 resume in:\n\n"
                    f"  {info['label']}\n\n"
                    f"  ({info['target_day']} — {info['target_pt']} {tz_lbl})\n"
                    f"  ≈ {info['hours']+diff}:00 your local time")
        else:
            body = (f"Peak hours 🚫 resume in:\n\n"
                    f"  {info['label']}\n\n"
                    f"  ({info['target_day']} — {info['target_pt']} {tz_lbl})\n"
                    f"  = {info['target_pt'].replace('AM','').replace('PM','')}+{diff} your time")

    # Build window
    win = Gtk.Window(type=Gtk.WindowType.POPUP)
    win.set_decorated(False)
    win.set_keep_above(True)
    win.set_app_paintable(True)

    # Try RGBA for transparency
    screen  = win.get_screen()
    visual  = screen.get_rgba_visual()
    if visual:
        win.set_visual(visual)

    outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
    outer.set_margin_top(24)
    outer.set_margin_bottom(24)
    outer.set_margin_start(32)
    outer.set_margin_end(32)

    # Large icon
    lbl_icon = Gtk.Label(label=icon_ch)
    lbl_icon.set_markup(f'<span font="48">{icon_ch}</span>')
    outer.pack_start(lbl_icon, False, False, 0)

    # Title
    lbl_title = Gtk.Label()
    lbl_title.set_markup(f'<span font="16" weight="bold" color="white">{title}</span>')
    lbl_title.set_margin_top(8)
    outer.pack_start(lbl_title, False, False, 0)

    # Separator
    sep = Gtk.Separator()
    sep.set_margin_top(10)
    sep.set_margin_bottom(10)
    outer.pack_start(sep, False, False, 0)

    # Detail text
    lbl_body = Gtk.Label(label=body)
    lbl_body.set_markup(f'<span font="13" color="white">{body}</span>')
    lbl_body.set_justify(Gtk.Justification.CENTER)
    lbl_body.set_line_wrap(True)
    outer.pack_start(lbl_body, False, False, 0)

    # Dismiss hint
    lbl_hint = Gtk.Label()
    lbl_hint.set_markup('<span font="10" color="#dddddd">Click to dismiss</span>')
    lbl_hint.set_margin_top(14)
    outer.pack_start(lbl_hint, False, False, 0)

    # Colored background via CSS
    css = f"""
    window {{
        background-color: {bg_color};
        border-radius: 16px;
        border: 2px solid rgba(255,255,255,0.3);
    }}
    """
    provider = Gtk.CssProvider()
    provider.load_from_data(css.encode())
    win.get_style_context().add_provider(provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    win.add(outer)

    # Center on screen
    win.show_all()
    win.set_position(Gtk.WindowPosition.CENTER_ALWAYS)
    win.present()

    # Dismiss on click
    win.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
    win.connect("button-press-event", lambda w, e: w.destroy())

    # Auto-dismiss after 6 seconds
    GLib.timeout_add_seconds(6, lambda: win.destroy() or False)


def run_indicator():
    import gi
    gi.require_version('Gtk', '3.0')
    from gi.repository import Gtk, GLib

    # Render icons on startup
    make_busy_png(ICON_BUSY)
    make_free_png(ICON_FREE)

    # Detect indicator library: Ayatana (modern Ubuntu/Mint) or classic AppIndicator3
    AppIndicator3 = None
    try:
        gi.require_version('AyatanaAppIndicator3', '0.1')
        from gi.repository import AyatanaAppIndicator3
        AppIndicator3 = AyatanaAppIndicator3
    except Exception:
        try:
            gi.require_version('AppIndicator3', '0.1')
            from gi.repository import AppIndicator3 as _ai
            AppIndicator3 = _ai
        except Exception:
            pass
    use_appindicator = AppIndicator3 is not None

    # Helper: refresh menu item labels
    def refresh_menu(busy, now_pt, is_dst, mi_status, mi_pt, mi_local, mi_remain):
        tz_lbl    = "PDT" if is_dst else "PST"
        diff      = 10 if is_dst else 11
        pt_str    = now_pt.strftime("%I:%M %p")
        local_str = get_local_time().strftime("%I:%M %p")
        day       = DAYS_EN[now_pt.weekday()]
        remain    = time_until_next(busy, now_pt)
        if busy:
            mi_status.set_label("🚫  Peak Hours — Standard Usage")
            mi_remain.set_label(f"⏱  Boost available in {remain}")
        else:
            mi_status.set_label("✅  Off-Peak — 2× Usage Boost Active!")
            mi_remain.set_label(f"⏱  Peak hours resume in {remain}")
        mi_pt.set_label(f"🌎  PT now:       {pt_str} {tz_lbl}  ({day})")
        mi_local.set_label(f"🕐  Your time:   {local_str}  (PT+{diff})")

    # Right-click menu: quit only
    def build_right_menu():
        menu = Gtk.Menu()
        mi_quit = Gtk.MenuItem(label="✖  Quit Indicator")
        mi_quit.connect("activate", lambda _: Gtk.main_quit())
        menu.append(mi_quit)
        menu.show_all()
        return menu

    # Left-click menu: status info
    def build_left_menu():
        menu = Gtk.Menu()
        mi_status = Gtk.MenuItem(label="..."); mi_status.set_sensitive(False)
        menu.append(mi_status)
        menu.append(Gtk.SeparatorMenuItem())
        mi_pt    = Gtk.MenuItem(label=""); mi_pt.set_sensitive(False)
        mi_local = Gtk.MenuItem(label=""); mi_local.set_sensitive(False)
        menu.append(mi_pt)
        menu.append(mi_local)
        menu.append(Gtk.SeparatorMenuItem())
        mi_remain = Gtk.MenuItem(label=""); mi_remain.set_sensitive(False)
        menu.append(mi_remain)
        menu.append(Gtk.SeparatorMenuItem())
        mi_info = Gtk.MenuItem(label="Peak hours: 5am–11am PT (Mon–Fri)")
        mi_info.set_sensitive(False)
        menu.append(mi_info)
        menu.show_all()
        return menu, mi_status, mi_pt, mi_local, mi_remain

    if use_appindicator:
        # AppIndicator only supports right-click menu natively
        # We combine all actions into one menu with clear sections
        menu = Gtk.Menu()

        mi_status = Gtk.MenuItem(label="..."); mi_status.set_sensitive(False)
        menu.append(mi_status)
        menu.append(Gtk.SeparatorMenuItem())

        mi_pt    = Gtk.MenuItem(label=""); mi_pt.set_sensitive(False)
        mi_local = Gtk.MenuItem(label=""); mi_local.set_sensitive(False)
        menu.append(mi_pt)
        menu.append(mi_local)
        menu.append(Gtk.SeparatorMenuItem())

        mi_remain = Gtk.MenuItem(label=""); mi_remain.set_sensitive(False)
        menu.append(mi_remain)
        menu.append(Gtk.SeparatorMenuItem())

        mi_info = Gtk.MenuItem(label="Peak hours: 5am–11am PT (Mon–Fri)")
        mi_info.set_sensitive(False)
        menu.append(mi_info)
        menu.append(Gtk.SeparatorMenuItem())

        # Show time-remaining notification
        mi_notify = Gtk.MenuItem(label="🔔  Show Time Remaining")
        def on_notify(_):
            busy, now_pt, is_dst = get_state()
            show_center_notification(busy, now_pt, is_dst)
        mi_notify.connect("activate", on_notify)
        menu.append(mi_notify)
        menu.append(Gtk.SeparatorMenuItem())

        # Quit
        mi_quit = Gtk.MenuItem(label="✖  Quit Indicator")
        mi_quit.connect("activate", lambda _: Gtk.main_quit())
        menu.append(mi_quit)

        menu.show_all()

        ind = AppIndicator3.Indicator.new(
            "pt-usage", ICON_FREE,
            AppIndicator3.IndicatorCategory.APPLICATION_STATUS
        )
        ind.set_status(AppIndicator3.IndicatorStatus.ACTIVE)
        ind.set_label("", "")
        ind.set_menu(menu)

        # secondary-activate (middle-click) triggers notification
        try:
            ind.connect("secondary-activate", lambda *a: on_notify(None))
        except Exception:
            pass

        def update():
            try:
                busy, now_pt, is_dst = get_state()
                ind.set_icon(ICON_BUSY if busy else ICON_FREE)
                refresh_menu(busy, now_pt, is_dst, mi_status, mi_pt, mi_local, mi_remain)
            except Exception as e:
                print(f"[pt_indicator] {e}")
            return True

        update()
        GLib.timeout_add_seconds(UPDATE_SECS, update)

    else:
        # Fallback: Gtk.StatusIcon — supports left and right click natively
        icon = Gtk.StatusIcon()
        icon.set_visible(True)

        right_menu                               = build_right_menu()
        left_menu, mi_status, mi_pt, mi_local, mi_remain = build_left_menu()

        def on_click(icon, button, time):
            busy, now_pt, is_dst = get_state()
            if button == 1:
                # Left click → centered notification
                show_center_notification(busy, now_pt, is_dst)
            elif button == 3:
                # Right click → quit menu
                right_menu.popup(None, None, None, None, button, time)

        icon.connect("button-press-event", on_click)

        def update():
            try:
                busy, now_pt, is_dst = get_state()
                icon.set_from_file(ICON_BUSY if busy else ICON_FREE)
                remain = time_until_next(busy, now_pt)
                tz_lbl = "PDT" if is_dst else "PST"
                pt_str = now_pt.strftime("%I:%M %p")
                icon.set_tooltip_text(
                    f"{'🚫 Peak Hours' if busy else '✅ 2× Usage Boost'} | PT: {pt_str} {tz_lbl}\n"
                    f"Left-click for details  |  Right-click to quit"
                )
                refresh_menu(busy, now_pt, is_dst, mi_status, mi_pt, mi_local, mi_remain)
            except Exception as e:
                print(f"[pt_indicator] {e}")
            return True

        update()
        GLib.timeout_add_seconds(UPDATE_SECS, update)

    Gtk.main()


# ══════════════════════════════════════════════════════════════════════════════
#  Entry point
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    args = set(sys.argv[1:])

    if "--remove" in args:
        do_remove()

    if "--run" in args:
        run_indicator()

    # Already installed?
    if os.path.isfile(INSTALL_PATH):
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print("  Claude Usage Indicator — Already installed")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print("\n  Choose an option:")
        print("  [1] Uninstall — remove everything")
        print("  [2] Reinstall / update")
        print("  [3] Launch only")
        print("  [4] Cancel")
        print()
        try:
            choice = input("  Your choice [1/2/3/4]: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n  Cancelled.")
            sys.exit(0)

        if   choice == "1": do_remove()
        elif choice == "2": do_install()
        elif choice == "3": run_indicator()
        else:
            print("  Cancelled.")
            sys.exit(0)
    else:
        do_install()
