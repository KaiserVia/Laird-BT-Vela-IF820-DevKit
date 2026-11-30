#!/usr/bin/env python3
"""usb_plug.py - USB-Kabel von Hand ab- und anstecken, das Skript beobachtet und prueft.

Ablauf: Der Anwender zieht das Kabel ab und steckt es wieder an (Abstand ca. 20 s, Anzahl --n). Das Skript
- erkennt jedes Verschwinden/Erscheinen des USB-COM-Ports (Seriennummer), misst die Zeit bis zur Anmeldung,
- prueft nach jedem Anstecken das Menue (Hauptmenue -> Infoseite -> zurueck, Version, Schlafzaehler),
- laesst bei jedem zweiten Durchgang das Geraet bis zum Abziehen ununterbrochen ausgeben (Abziehen waehrend
  einer Ausgabe, wie beim Kunden mitten in einem Menue/Download),
- liest parallel das RS232-Terminal mit: erscheint dort das Startbanner ("Version 5."), hat das Geraet neu
  gestartet (Absturz/Watchdog) - das waere ein Fehler.

  python usb_plug.py --n 10 --out Testreports/usb/plug.txt
"""
import argparse, os, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import usb_test as u  # noqa: E402
import serial  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int, default=10, help="Anzahl Anstecken")
ap.add_argument("--rs232", default="COM3")
ap.add_argument("--max-min", type=float, default=20.0, help="Abbruch nach so vielen Minuten")
ap.add_argument("--out", required=True)
a = ap.parse_args()
u.LOG = open(a.out, "a", encoding="utf-8")

reboots = []


def rs232_watch():
    try:
        s = serial.Serial(a.rs232, 115200, timeout=0.3)
    except Exception as e:
        u.log(f"RS232 {a.rs232} nicht offen ({e}) - Neustart-Erkennung nur ueber USB")
        return
    u.log(f"RS232 {a.rs232} offen, Neustart-Erkennung aktiv")
    buf = b""
    while True:
        d = s.read(256)
        if d:
            buf = (buf + d)[-400:]
            if b"Version 5." in buf and b"Via traffic" in buf:
                buf = b""
                # Dasselbe Banner kommt auch, wenn das RS232-Kabel angesteckt wird (Terminalwechsel). Deshalb erst
                # ab dem ersten Abziehen des USB-Kabels als Neustart werten (Lauf 2026-11-30: Fehlalarm beim
                # Anstecken von RS232 vor Durchgang 1).
                if any(e[1] == "weg" for e in w.events):
                    u.log("!!! RS232: Startbanner gesehen -> Geraet hat NEU GESTARTET")
                    reboots.append(time.time())
                else:
                    u.log("RS232: Banner vor dem ersten Abziehen (z. B. RS232 angesteckt) - kein Neustart")


w = u.Watcher(); w.start()
threading.Thread(target=rs232_watch, daemon=True).start()
t_start = time.time(); n_da = 0; results = []
u.log(f"Bereit: bitte Kabel {a.n}x abziehen und wieder anstecken (ca. alle 20 s)")


def wait_kind(kind, timeout):
    t0 = time.time(); seen = len(w.events)
    while time.time() - t0 < timeout:
        if len(w.events) > seen:
            for e in w.events[seen:]:
                if e[1] == kind:
                    return e[0]
            seen = len(w.events)
        time.sleep(0.05)
    return None


while n_da < a.n and time.time() - t_start < a.max_min * 60:
    stream = (n_da % 2 == 1)                 # jeder zweite Durchgang: Ausgabe laeuft beim Abziehen
    ps = u.usb_ports()
    if ps and stream:
        dev = next(iter(ps))
        u.log(f"Durchgang {n_da+1}: Ausgabe laeuft, jetzt abziehen")
        try:
            with serial.Serial(dev, 115200, timeout=0.1) as s:
                s.dtr = True
                while u.usb_ports():
                    s.write(b"6"); u.read_for(s, 0.4); s.write(b"9"); u.read_for(s, 0.4)
        except Exception as e:
            u.log(f"   Port beim Abziehen weg ({type(e).__name__}) - erwartet")
    elif ps:
        u.log(f"Durchgang {n_da+1}: Leerlauf, jetzt abziehen")
    t_weg = wait_kind("weg", a.max_min * 60 - (time.time() - t_start)) if u.usb_ports() else time.time()
    if t_weg is None:
        break
    t_da = wait_kind("da", 300)
    if t_da is None:
        u.log("kein Anstecken innerhalb 5 min - Ende"); break
    n_da += 1
    time.sleep(1.0)
    ps = u.usb_ports()
    r = u.menu_check(next(iter(ps))) if ps else {"menu": False, "fehler": "Port nach Anstecken wieder weg"}
    r.update({"durchgang": n_da, "mit_ausgabe": stream, "ab_s": round(t_da - t_weg, 1)})
    r["ok"] = bool(r.get("menu")) and not reboots
    results.append(r)
    u.log(f"Durchgang {n_da}: {r}")

ok = sum(1 for r in results if r["ok"])
u.log(f"ENDE: {ok}/{len(results)} ok, Neustarts laut RS232: {len(reboots)}, Port-Ereignisse: {len(w.events)}")
w.stop = True
