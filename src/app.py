#!/usr/bin/python3 -I
"""Controle de ventilação do DCM3A-4. A bandeja usa GTK e a janela usa shadcn/ui local."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("AyatanaAppIndicator3", "0.1")
from gi.repository import Gtk, Gdk, Gio, GLib, AyatanaAppIndicator3 as AppIndicator  # noqa: E402

ASSETS = Path("/usr/local/share/ventoinha-daten")
PREF = Path("/var/lib/daten-ventoinha/perfil")
START = Path(GLib.get_user_config_dir()) / "autostart/ventoinha-daten-painel.desktop"
UNIT = "daten-ventoinha.service"
HELPER = "/usr/local/sbin/daten-ventoinha"
SYS = "/usr/bin/systemctl"
INITFILE = "[Desktop Entry]\nType=Application\nVersion=1.0\nName=Ventoinha Daten no painel\nComment=Mostrar o controle da ventoinha ao entrar no Xubuntu\nExec=/usr/local/bin/ventoinha-daten --bandeja\nTryExec=/usr/local/bin/ventoinha-daten\nIcon=/usr/local/share/ventoinha-daten/ventoinha-daten.svg\nOnlyShowIn=XFCE;\nStartupNotify=false\nTerminal=false\nHidden=false\n"
ACTIONS = (
    "forte",
    "silencioso",
    "status",
    "rememberOn",
    "rememberOff",
    "trayOn",
    "trayOff",
)


def saved():
    try:
        mode = PREF.read_text().strip()
        return mode if mode in ("forte", "silencioso") else ""
    except OSError:
        return ""


def autostart():
    try:
        return "Hidden=true" not in START.read_text()
    except OSError:
        return False


def set_start(value):
    START.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if START.exists():
        text = START.read_text()
        if "Exec=/usr/local/bin/ventoinha-daten --bandeja\n" not in text:
            raise RuntimeError(
                "A entrada de início foi personalizada. Verifique as configurações do Xubuntu."
            )
        text = re.sub(r"(?m)^Hidden=.*\n?", "", text).rstrip() + "\n"
    else:
        text = INITFILE.replace("Hidden=false\n", "")
    text += "Hidden=" + ("false" if value else "true") + "\n"
    with tempfile.NamedTemporaryFile(mode="w", dir=START.parent, delete=False) as tmp:
        tmp.write(text)
        tmp.flush()
        os.fchmod(tmp.fileno(), 0o644)
    os.replace(tmp.name, START)


def remember():
    return (
        subprocess.run([SYS, "is-enabled", "--quiet", UNIT], timeout=5).returncode == 0
    )


def parse_reading(line, when):
    m = re.fullmatch(
        r"(Forte \(básico\)|Silencioso) \| (\d+) °C \| (\d+) RPM", line.strip()
    )
    if not m:
        raise ValueError("Não foi possível ler a rotação.")
    return when, ("forte" if m[1].startswith("Forte") else "silencioso"), int(m[3])


def last_service_reading():
    try:
        p = subprocess.run(
            [
                "/usr/bin/journalctl",
                "-q",
                "-b",
                "--no-pager",
                "-o",
                "json",
                "--output-fields=MESSAGE",
                "-u",
                UNIT,
                "-u",
                "daten-ventoinha-sono.service",
                "--grep= RPM$",
                "-n",
                "1",
            ],
            capture_output=True,
            text=True,
            timeout=3,
        )
        data = json.loads(p.stdout)
        return parse_reading(data["MESSAGE"], int(data["__REALTIME_TIMESTAMP"]) / 1e6)
    except (KeyError, TypeError, OSError, ValueError, subprocess.TimeoutExpired):
        return None


def measure():
    for name in Path("/sys/class/hwmon").glob("hwmon*/name"):
        try:
            if name.read_text().strip() == "k10temp":
                raw = int(name.with_name("temp1_input").read_text())
                if 0 < raw < 120000:
                    return int(raw / 1000 + 0.5)
        except (ValueError, OSError):
            continue
    return None


def request(action):
    if action in ("trayOn", "trayOff"):
        enabled = action == "trayOn"
        set_start(enabled)
        return (
            "Início na barra ativado."
            if enabled
            else "No próximo login, o ícone ficará oculto."
        ), None
    if action in ("rememberOn", "rememberOff"):
        cmd = [SYS, "enable" if action == "rememberOn" else "disable", "--now", UNIT]
    elif action in ("forte", "silencioso", "status"):
        cmd = [HELPER, action]
    else:
        raise ValueError("Opção inválida.")
    p = subprocess.run(
        ["/usr/bin/pkexec", "--disable-internal-agent", *cmd],
        capture_output=True,
        text=True,
        timeout=145,
    )
    if p.returncode in (126, 127):
        raise RuntimeError("Autenticação cancelada ou indisponível.")
    if p.returncode:
        raise RuntimeError(
            (p.stderr.strip() or "O sistema não confirmou a operação.")[-180:]
        )
    if action.startswith("remember"):
        return (
            "Restauração ativada."
            if action == "rememberOn"
            else "Restauração desativada."
        ), last_service_reading()
    reading = parse_reading(p.stdout, time.time())
    if action == "status":
        return "Leitura atualizada.", reading
    return (
        "Modo forte ativado." if action == "forte" else "Modo silencioso ativado."
    ), reading


# A barra inteira é uma decoração local da janela. O GTK cuida dos gestos,
# do menu de contexto, dos atalhos e do redimensionamento pelas bordas.
CHROME_CSS = b"""
window#datenpanel {background: #0d0e10; color: #f5f5f6;}
window#datenpanel decoration {border-radius: 13px 13px 0 0; border: 1px solid #34383d; box-shadow: 0 7px 17px rgba(0,0,0,0.40);}
window#datenpanel.solid-csd decoration {border-radius:0; border:1px solid #34383d; box-shadow:none; padding:0;}
window#datenpanel.solid-csd headerbar#datenbar {border-radius:0;}
window#datenpanel.maximized decoration {border: 0; border-radius: 0; box-shadow: none;}
headerbar#datenbar {
  min-height: 73px; border: 0; background: #0d0e10; color:#f4f5f6; box-shadow:none;
  padding: 0 12px 0 23px; border-radius: 12px 12px 0 0; text-shadow: none;
  font-family: Geist, sans-serif;
}
window.maximized headerbar#datenbar {border-radius:0; border-bottom:1px solid #26282d;}
headerbar#datenbar label {padding:0; text-shadow:none; color:#f5f6f7;}
headerbar#datenbar .daten-title {font-size:19px; font-weight:600; letter-spacing:-0.45px;}
headerbar#datenbar .daten-sub {font-size:12px; font-weight:400; color:#a5a7b0;}
headerbar#datenbar .daten-mark {min-height:40px; min-width:40px; background:#152a28;
 border:1px solid #2b4946; border-radius:12px; padding:0;}
headerbar#datenbar button.daten-control {
  min-height:31px; min-width:33px; padding:0; margin:0; background:transparent;
  border:1px solid transparent; border-radius:8px; color:#d9dbdf; outline-offset:-3px;
  box-shadow:none; text-shadow:none; -gtk-icon-shadow:none; transition:background 130ms ease;
}
headerbar#datenbar button.daten-control image {margin:0; padding:0; -gtk-icon-shadow:none;}
headerbar#datenbar button.daten-control:hover {background:#282a30; border-color:#36383f;}
headerbar#datenbar button.daten-control:active {background:#393c44;}
headerbar#datenbar button.daten-close:hover {background:#ce3c4d; border-color:#d74a5a;}
headerbar#datenbar button.daten-close:active {background:#a82535;}
headerbar#datenbar button.daten-refresh {background:#1a1b1e; border:1px solid #34363b; padding:0 11px;}
headerbar#datenbar button.daten-refresh label {font-size:13px; font-weight:500;}
headerbar#datenbar button.daten-refresh:hover {background:#25272c; border-color:#55595e;}
headerbar#datenbar button.daten-refresh:disabled {opacity:0.6;}
headerbar#datenbar separator {min-width:1px; background:#303238; margin:0 10px;}
"""
GLYPHS = {
    "min": '<path d="M3 10h14"/>',
    "max": '<rect x="3.6" y="3.6" width="12.8" height="12.8" rx="2.2"/>',
    "restore": '<path d="M7.2 6V4.5a1.9 1.9 0 0 1 1.9-1.9h6.4a1.9 1.9 0 0 1 1.9 1.9v6.4a1.9 1.9 0 0 1-1.9 1.9H14"/><rect x="2.8" y="6.4" width="10.8" height="10.8" rx="2"/>',
    "close": '<path d="M4 4l12 12M16 4 4 16"/>',
    "refresh": '<path d="M17.3 8A7.5 7.5 0 0 0 4.6 4.8L2 8m0-4.5V8h4.5M2.7 12a7.5 7.5 0 0 0 12.7 3.2L18 12m0 4.5V12h-4.5"/>',
    "fan": '<circle cx="10" cy="10" r="1.9"/><path d="M8.5 8.8C5.2 3.2 9 1.2 12.2 1.9Q13.8 2.4 12.8 4Q11.5 5.9 11.2 8.5M11.2 8.5C16.8 5.2 18.8 9 18.1 12.2Q17.6 13.8 16 12.8Q14.1 11.5 11.5 11.2M11.5 11.2C14.8 16.8 11 18.8 7.8 18.1Q6.2 17.6 7.2 16Q8.5 14.1 8.8 11.5M8.8 11.5C3.2 14.8 1.2 11 1.9 7.8Q2.4 6.2 4 7.2Q5.9 8.5 8.5 8.8"/>',
}


def symbol(name):
    from gi.repository import GdkPixbuf

    size = 24 if name == "fan" else 16
    color = "#60e6ce" if name == "fan" else "#ebedf0"
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" width="{size}" height="{size}" '
        f'fill="none" stroke="{color}" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.6">'
        + GLYPHS[name]
        + "</svg>"
    )
    loader = GdkPixbuf.PixbufLoader.new_with_type("svg")
    loader.write(svg.encode("ascii"))
    loader.close()
    return loader.get_pixbuf()


def decorate(app, win):
    if not getattr(app, "title_style", None):
        app.title_style = Gtk.CssProvider()
        app.title_style.load_from_data(CHROME_CSS)
        Gtk.StyleContext.add_provider_for_screen(
            win.get_screen(),
            app.title_style,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1,
        )
    win.set_name("datenpanel")
    bar = Gtk.HeaderBar()
    bar.set_name("datenbar")
    bar.set_show_close_button(False)
    bar.set_decoration_layout(":")
    bar.set_has_subtitle(False)
    bar.set_custom_title(Gtk.Box())
    win.set_titlebar(bar)
    left = Gtk.Box(spacing=11, valign=Gtk.Align.CENTER)
    logo = Gtk.Image.new_from_pixbuf(symbol("fan"))
    logo.get_style_context().add_class("daten-mark")
    left.add(logo)
    text = Gtk.Box(
        orientation=Gtk.Orientation.VERTICAL, spacing=1, valign=Gtk.Align.CENTER
    )
    for caption, style in [
        ("Ventoinha Daten", "daten-title"),
        ("DCM3A-4   ·   Ryzen 3 PRO 4450U", "daten-sub"),
    ]:
        label = Gtk.Label(label=caption, xalign=0)
        label.get_style_context().add_class(style)
        text.add(label)
    left.add(text)
    bar.pack_start(left)
    right = Gtk.Box(spacing=2, valign=Gtk.Align.CENTER)
    bar.pack_end(right)

    def control(key, title, callback):
        b = Gtk.Button()
        b.set_name("daten-" + key)
        b.get_style_context().add_class("daten-control")
        b.get_style_context().add_class("daten-" + key)
        b.set_tooltip_text(title)
        b.get_accessible().set_name(title)
        b.set_focus_on_click(False)
        b.connect("clicked", lambda *_: callback())
        glyph = Gtk.Image.new_from_pixbuf(symbol(key))
        if key == "refresh":
            inner = Gtk.Box(spacing=7)
            inner.add(glyph)
            inner.add(Gtk.Label(label="Atualizar"))
            b.add(inner)
        else:
            b.add(glyph)
        right.add(b)
        return b, glyph

    app.reload_button, _ = control(
        "refresh", "Atualizar modo e rotação", lambda: app.handle("status")
    )
    app.reload_button.set_sensitive(not app.state["busy"])
    separator = Gtk.Separator(
        orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER
    )
    separator.set_size_request(1, 19)
    right.add(separator)
    control("min", "Minimizar", win.iconify)
    expand, icon = control(
        "max",
        "Maximizar",
        lambda: win.unmaximize() if win.is_maximized() else win.maximize(),
    )
    control("close", "Fechar janela e manter na bandeja", win.close)

    def sync(*args):
        maximized = win.is_maximized()
        title = "Restaurar tamanho" if maximized else "Maximizar"
        icon.set_from_pixbuf(symbol("restore" if maximized else "max"))
        expand.set_tooltip_text(title)
        expand.get_accessible().set_name(title)

    win.connect("notify::is-maximized", sync)
    bar.show_all()


class FanApp(Gtk.Application):
    def __init__(self):
        super().__init__(
            application_id="br.local.VentoinhaDaten",
            flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE,
        )
        self.add_main_option(
            "bandeja",
            0,
            GLib.OptionFlags.NONE,
            GLib.OptionArg.NONE,
            "Abrir só o ícone",
            None,
        )
        self.window = self.view = None
        self.last = None
        self.msg_id = 0
        self.refresh_id = 0
        self.state = dict(
            auto=False,
            tray=False,
            busy=False,
            error=False,
            message="",
            temp=None,
            saved="",
            at="",
            rpm=None,
            readMode="",
        )

    def do_startup(self):
        Gtk.Application.do_startup(self)
        self.hold()
        self.menu = Gtk.Menu()

        def item(text, action=None):
            row = Gtk.MenuItem.new_with_label(text)
            if action is not None:
                row.connect("activate", lambda *_: self.handle(action))
            else:
                row.set_sensitive(False)
            self.menu.append(row)
            return row

        self.header = item("Ventoinha Daten")
        self.saved = item("Modo salvo")
        self.menu.append(Gtk.SeparatorMenuItem())
        control = item("Abrir controles…", "open")
        item("Ativar modo forte", "forte")
        item("Ativar modo silencioso", "silencioso")
        item("Consultar modo e rotação", "status")
        self.menu.append(Gtk.SeparatorMenuItem())
        item("Sair da bandeja", "exit")
        self.menu.show_all()
        self.tray = AppIndicator.Indicator.new_with_path(
            "ventoinha-daten",
            "ventoinha-daten",
            AppIndicator.IndicatorCategory.HARDWARE,
            str(ASSETS),
        )
        self.tray.set_title("Ventoinha Daten")
        self.tray.set_menu(self.menu)
        self.tray.set_secondary_activate_target(control)
        self.tray.set_status(AppIndicator.IndicatorStatus.ACTIVE)
        self.refresh()
        GLib.timeout_add_seconds(10, self.refresh)

    def refresh(self):
        temp = measure()
        mode = saved()
        text = "Ventoinha Daten" + (f"   ·   CPU {temp} °C" if temp is not None else "")
        label = "Modo salvo  ·  " + (mode.capitalize() or "—")
        if text != self.header.get_label():
            self.header.set_label(text)
        if label != self.saved.get_label():
            self.saved.set_label(label)
        if self.state["saved"] != mode:
            self.state["readMode"] = ""
        self.state.update(temp=temp, saved=mode)
        if self.last:
            stamp, profile, rpm = self.last
            self.state.update(at=time.strftime("%H:%M", time.localtime(stamp)), rpm=rpm)
        self.push()
        return True

    def payload(self):
        return json.dumps(self.state, ensure_ascii=True).replace("<", r"\u003c")

    def push(self):
        if self.view:
            self.reload_button.set_sensitive(not self.state["busy"])
            self.view.evaluate_javascript(
                "window.updateDaten?.(" + self.payload() + ");void 0",
                -1,
                None,
                None,
                None,
                None,
                None,
            )

    def closed(self, *args):
        self.window = self.view = self.reload_button = None
        if self.refresh_id:
            GLib.source_remove(self.refresh_id)
            self.refresh_id = 0

    def show_panel(self):
        if self.window:
            self.window.deiconify()
            self.window.present()
            return
        gi.require_version("WebKit2", "4.1")
        from gi.repository import WebKit2

        self.state.update(tray=autostart(), auto=remember(), readMode="")
        self.refresh()
        html = (
            (ASSETS / "painel.html")
            .read_text()
            .replace("/*APP_STATE*/{}", self.payload())
        )
        win = Gtk.ApplicationWindow(application=self, title="Ventoinha Daten")
        win.set_icon_from_file(str(ASSETS / "ventoinha-daten.svg"))
        decorate(self, win)
        win.set_default_size(556, 578)
        win.set_size_request(500, 510)
        win.set_position(Gtk.WindowPosition.CENTER)
        win.connect("destroy", self.closed)
        win.connect("key-press-event", self.keypress)
        view = WebKit2.WebView.new_with_context(WebKit2.WebContext.new_ephemeral())
        bg = Gdk.RGBA()
        bg.parse("#0d0e10")
        view.set_background_color(bg)
        prefs = view.get_settings()
        prefs.set_enable_developer_extras(False)
        prefs.set_enable_write_console_messages_to_stdout(False)
        prefs.set_allow_file_access_from_file_urls(False)
        prefs.set_allow_universal_access_from_file_urls(False)
        prefs.set_javascript_can_open_windows_automatically(False)
        prefs.set_hardware_acceleration_policy(WebKit2.HardwareAccelerationPolicy.NEVER)
        view.connect("context-menu", lambda *_: True)
        view.connect("decide-policy", self.policy)
        manager = view.get_user_content_manager()
        manager.connect("script-message-received::daten", self.receive)
        manager.register_script_message_handler("daten")
        win.add(view)
        self.window, self.view = win, view
        view.load_html(html, None)
        win.show_all()
        win.present()
        self.refresh_id = GLib.timeout_add_seconds(2, self.refresh)
        threading.Thread(target=self.fetch, daemon=True).start()

    def fetch(self):
        result = last_service_reading()
        if result:
            GLib.idle_add(self.update_reading, result)

    def update_reading(self, reading):
        if not self.last or reading[0] > self.last[0]:
            self.last = reading
            self.refresh()
        return False

    def policy(self, view, decision, kind):
        from gi.repository import WebKit2

        if kind in (
            WebKit2.PolicyDecisionType.NAVIGATION_ACTION,
            WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION,
        ):
            uri = decision.get_navigation_action().get_request().get_uri()
            if uri != "about:blank":
                decision.ignore()
                return True
        return False

    def keypress(self, win, event):
        if event.keyval == Gdk.KEY_Escape:
            win.close()
            return True
        return False

    def receive(self, manager, result):
        key = result.get_js_value().to_string()
        if key == "ready":
            self.push()
        elif key == "dismiss":
            self.clear()
        elif key in ACTIONS:
            self.handle(key)

    def handle(self, action):
        if action == "exit":
            if not self.state["busy"]:
                self.tray.set_status(AppIndicator.IndicatorStatus.PASSIVE)
                self.quit()
            return
        self.show_panel()
        if action in ACTIONS and not self.state["busy"]:
            self.clear()
            self.state.update(busy=True)
            self.push()
            threading.Thread(target=self.work, args=(action,), daemon=True).start()

    def work(self, action):
        try:
            msg, reading = request(action)
            GLib.idle_add(self.finish, msg, False, reading)
        except (ValueError, RuntimeError) as e:
            GLib.idle_add(self.finish, str(e), True, None)
        except (OSError, subprocess.TimeoutExpired):
            GLib.idle_add(
                self.finish,
                "O sistema não confirmou a operação. Atualize a leitura.",
                True,
                None,
            )

    def finish(self, msg, error, reading):
        self.state.update(
            busy=False, message=msg, error=error, tray=autostart(), auto=remember()
        )
        if reading:
            self.last = reading
            self.state.update(saved=saved(), readMode=reading[1])
        self.refresh()
        self.msg_id = GLib.timeout_add(5500 if error else 2800, self.clear, True)
        return False

    def clear(self, from_timer=False):
        if self.msg_id and not from_timer:
            GLib.source_remove(self.msg_id)
        self.msg_id = 0
        self.state.update(message="", error=False)
        self.push()
        return False

    def do_command_line(self, cmd):
        if not cmd.get_options_dict().contains("bandeja"):
            self.handle("open")
        return 0


if __name__ == "__main__":
    sys.exit(FanApp().run(sys.argv))
