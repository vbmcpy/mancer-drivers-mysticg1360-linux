#!/usr/bin/env python3
"""MANCER para Linux: envia temp/uso da CPU e GPU para o display do water cooler.

Protocolo (extraído do MANCER V1.1.exe + SendTemp.exe do Windows):
  dispositivo USB HID 0xAA88:0x8666, output report de 24 bytes:
  [0]=report id 0, [1]=CPU °C, [2]=GPU °C, [3]=CPU %, [4]=RAM %, [5]=0, [6]=GPU %, resto 0.

Uso:  sudo ./mancer-linux.py            (loop, 1x por segundo)
      ./mancer-linux.py --print         (só mostra os valores, não envia)
      ./mancer-linux.py --selftest
Ajuste fino (calibração) por variável de ambiente:
  MANCER_CPU_OFFSET=-3   soma N °C à CPU (Tctl de alguns Ryzen lê +10/+20)
  MANCER_GPU_OFFSET=0
  MANCER_INTERVAL=1
"""
import glob, os, shutil, subprocess, sys, time

VID, PID = 0xAA88, 0x8666
REPORT_LEN = 24


def rd(path, default=None):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return default


def hwmon(names):
    """Primeiro diretório hwmon cujo 'name' está em names (na ordem de preferência)."""
    found = {rd(d + "/name"): d for d in glob.glob("/sys/class/hwmon/hwmon*")}
    for n in names:
        if n in found:
            return found[n]
    return None


def temp_by_label(d, labels):
    for inp in sorted(glob.glob(d + "/temp*_input")):
        if rd(inp.replace("_input", "_label"), "") in labels:
            return int(rd(inp)) / 1000
    v = rd(d + "/temp1_input")
    return int(v) / 1000 if v else None


def cpu_temp():
    d = hwmon(["k10temp", "zenpower", "coretemp"])
    if d:
        return temp_by_label(d, ("Tctl", "Tdie", "Package id 0")) or 0
    for z in glob.glob("/sys/class/thermal/thermal_zone*"):
        if rd(z + "/type") in ("x86_pkg_temp", "cpu-thermal"):
            return int(rd(z + "/temp")) / 1000
    return 0


def nvidia():
    if not shutil.which("nvidia-smi"):
        return None
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu,utilization.gpu",
                              "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=3).stdout
        t, u = out.splitlines()[0].split(",")
        return float(t), float(u)
    except Exception:
        return None


def gpu():
    d = hwmon(["amdgpu", "radeon", "nouveau"])
    if d:
        busy = rd(os.path.realpath(d + "/device") + "/gpu_busy_percent", 0)
        return temp_by_label(d, ("edge",)) or 0, float(busy)
    return nvidia() or (0, 0)


_prev = None
def cpu_pct():
    global _prev
    v = [int(x) for x in rd("/proc/stat").splitlines()[0].split()[1:]]
    idle, total = v[3] + v[4], sum(v)
    p, _prev = _prev, (idle, total)
    if not p or total == p[1]:
        return 0
    return 100 * (1 - (idle - p[0]) / (total - p[1]))


def ram_pct():
    m = {l.split(":")[0]: int(l.split()[1]) for l in rd("/proc/meminfo").splitlines()}
    return 100 * (1 - m["MemAvailable"] / m["MemTotal"])


def clamp(x):
    return max(0, min(255, int(round(x))))


def packet(cpu_t, gpu_t, cpu_p, ram_p, gpu_p):
    b = bytearray(REPORT_LEN)
    b[1:7] = bytes([clamp(cpu_t), clamp(gpu_t), clamp(cpu_p), clamp(ram_p), 0, clamp(gpu_p)])
    return bytes(b)


def find_hidraw():
    want = "HID_ID=0003:%08X:%08X" % (VID, PID)
    for d in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
        if want in (rd(d + "/device/uevent", "") or "").upper():
            return "/dev/" + os.path.basename(d)
    return None


def read_all():
    gt, gp = gpu()
    return (cpu_temp() + float(os.environ.get("MANCER_CPU_OFFSET", 0)),
            gt + float(os.environ.get("MANCER_GPU_OFFSET", 0)), cpu_pct(), ram_pct(), gp)


def selftest():
    p = packet(65.6, 40, 12.4, 55, 300)
    assert len(p) == 24 and p[0] == 0
    assert list(p[1:7]) == [66, 40, 12, 55, 0, 255] and not any(p[7:])
    assert packet(-5, 0, 0, 0, 0)[1] == 0
    print("selftest ok")


def main():
    if "--selftest" in sys.argv:
        return selftest()
    only_print = "--print" in sys.argv
    interval = float(os.environ.get("MANCER_INTERVAL", 1))
    cpu_pct()  # primeira leitura só arma o delta
    fd = None
    while True:
        time.sleep(interval)
        vals = read_all()
        if only_print:
            print("CPU %.1f°C  GPU %.1f°C  CPU %.0f%%  RAM %.0f%%  GPU %.0f%%" % vals, flush=True)
            continue
        try:
            if fd is None:
                dev = find_hidraw()
                if not dev:
                    print("cooler AA88:8666 não encontrado, tentando de novo...", file=sys.stderr, flush=True)
                    time.sleep(4)
                    continue
                fd = os.open(dev, os.O_WRONLY)
                print("conectado em", dev, flush=True)
            os.write(fd, packet(*vals))
        except OSError as e:  # cooler desconectado / suspensão: reabre no próximo ciclo
            print("erro USB:", e, file=sys.stderr, flush=True)
            if fd is not None:
                os.close(fd)
            fd = None


if __name__ == "__main__":
    main()
