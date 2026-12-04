#!/usr/bin/env python3
"""Responsive, zero-wrap live prefill/decode speed and hardware telemetry monitor for Strata."""
import argparse
import datetime
import json
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

try:
    import colorama
    colorama.just_fix_windows_console()
except ImportError:
    colorama = None  # intentional: optional dependency on non-colorama environments

try:
    import psutil
except ImportError:
    psutil = None  # intentional: RAM readout is optional when psutil is absent

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
MAGENTA = "\033[95m"
WHITE = "\033[97m"

ANSI_RE = re.compile(r"\033\[[0-9;?]*[a-zA-Z]")


def vis_len(s: str) -> int:
    return len(ANSI_RE.sub("", s))


def clip_ansi(s: str, max_w: int) -> str:
    """Truncate string containing ANSI escapes so visible width never exceeds max_w."""
    if max_w <= 0:
        return ""
    if vis_len(s) <= max_w:
        return s
    out = []
    vis = 0
    i = 0
    n = len(s)
    while i < n and vis < max_w:
        if s[i] == "\033":
            m = ANSI_RE.match(s, i)
            if m:
                out.append(m.group(0))
                i = m.end()
                continue
        out.append(s[i])
        vis += 1
        i += 1
    out.append(RESET)
    return "".join(out)


def fetch_json(url: str, timeout: float = 1.5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
        return None


def sample_gpu():
    try:
        r = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=memory.used,memory.total,temperature.gpu,power.draw,utilization.gpu",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=1.5,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if r.returncode == 0 and r.stdout.strip():
            parts = [x.strip() for x in r.stdout.strip().splitlines()[0].split(",")]
            if len(parts) >= 5:
                return {
                    "used_mib": float(parts[0]),
                    "total_mib": float(parts[1]),
                    "temp": parts[2],
                    "power": parts[3],
                    "util": parts[4],
                }
    except (OSError, subprocess.SubprocessError, ValueError):
        return None  # intentional: GPU telemetry is optional when nvidia-smi is unavailable
    return None


def fmt_k(n) -> str:
    n = int(n or 0)
    if n >= 10000:
        return f"{n/1000:.1f}k"
    if n >= 1000:
        return f"{n/1000:.2f}k"
    return str(n)


def fmt_ts(epoch) -> str:
    if not epoch:
        return "--:--:--"
    try:
        return datetime.datetime.fromtimestamp(float(epoch)).strftime("%H:%M:%S")
    except (TypeError, ValueError, OSError):
        return "--:--:--"


def speed_col(v: float, write: bool = True) -> str:
    if write:
        return GREEN if v >= 100 else (YELLOW if v >= 60 else RED)
    return CYAN if v >= 1000 else (YELLOW if v >= 400 else DIM)


def render_lines(metrics, gpu, url: str, cols: int, rows: int) -> list[str]:
    w = max(48, min(cols - 1, 108))
    sep = f"{DIM}" + ("-" * w) + RESET
    now_str = datetime.datetime.now().strftime("%H:%M:%S")
    lines: list[str] = []

    if not metrics:
        lines.append(f"{BOLD}{CYAN}STRATA TELEMETRY{RESET} {DIM}({now_str}){RESET}")
        lines.append(sep)
        lines.append(f"{YELLOW} Waiting for server: {url}/metrics{RESET}")
        lines.append(f"{DIM} Live prefill and decode speeds appear once the server starts. (Exit: Ctrl+C){RESET}")
        return [clip_ansi(ln, w) for ln in lines[: max(4, rows - 1)]]

    eng = metrics.get("engine") or {}
    live = metrics.get("live") or {}
    reqs = metrics.get("requests") or []
    cc = metrics.get("conversation_cache") or {}
    totals = metrics.get("totals") or {}

    model = eng.get("model", "model")
    ctx = eng.get("max_context") or eng.get("context") or 0
    exp_slots = eng.get("expert_slots", 0)
    exp_mib = eng.get("expert_cache_mib", 0)
    workers = eng.get("pool_workers", 0)

    hdr = f"{BOLD}{CYAN}STRATA{RESET} {WHITE}{model}{RESET} {DIM}| ctx {fmt_k(ctx)} | {now_str}{RESET}"
    lines.append(hdr)
    lines.append(sep)

    state = (live.get("state") or "idle").lower()
    phase = live.get("phase") or ""
    if state != "idle":
        gen = live.get("generated") or 0
        tok_s = live.get("tok_s") or live.get("tok_s_mean") or 0.0
        pf_s = live.get("prefill_tok_s_mean") or 0.0
        p_toks = live.get("prompt_total") or live.get("prompt_tokens") or 0
        reused = live.get("reused") or 0
        p_read = live.get("prompt_read") or 0
        cpct = (100.0 * reused / p_toks) if p_toks > 0 else 0.0
        st_col = GREEN if gen > 0 else CYAN
        phase_txt = f"/{phase}" if phase else ""
        lines.append(
            f" {BOLD}{st_col}[LIVE {state.upper()}{phase_txt}]{RESET} "
            f"Decode: {BOLD}{speed_col(tok_s, True)}{tok_s:5.1f} t/s{RESET} | "
            f"Prefill: {BOLD}{speed_col(pf_s, False)}{pf_s:6.0f} t/s{RESET}"
        )
        lines.append(
            f" {DIM}Generated:{RESET} {BOLD}{gen}{RESET} tok | "
            f"{DIM}Ctx:{RESET} {fmt_k(p_toks)} ({DIM}cch:{RESET} {fmt_k(reused)} {cpct:.0f}%, {DIM}new:{RESET} {fmt_k(p_read)})"
        )
    else:
        if reqs:
            last = reqs[0]
            ptot = last.get("prompt_total") or last.get("prompt_tokens") or 0
            reus = last.get("reused") or 0
            cpct = (100.0 * reus / ptot) if ptot > 0 else 0.0
            p_ms = last.get("prompt_ms") or 0.0
            p_rd = last.get("prompt_read") or 0
            pf_rate = (p_rd / (p_ms / 1000.0)) if (p_ms > 0 and p_rd > 0) else 0.0
            out_n = last.get("output_tokens") or last.get("engine_generated") or 0
            dec_rate = last.get("decode_tok_s") or 0.0
            hit = (last.get("hit_rate") or 0.0) * 100.0
            doff = last.get("drafts_offered") or 0
            dacc = last.get("drafts_accepted") or 0
            dpct = (100.0 * dacc / doff) if doff > 0 else 0.0
            finish = (last.get("finish") or "").lower()
            is_cancel = finish in ("disconnect", "cancel", "cancelled", "abort", "error")
            if is_cancel and out_n == 0:
                prev_ok = next(
                    (
                        x for x in reqs[1:]
                        if (x.get("output_tokens") or x.get("engine_generated") or 0) > 0
                        and (x.get("decode_tok_s") or 0) > 0
                    ),
                    None,
                )
                prev_txt = ""
                if prev_ok:
                    pdec = prev_ok.get("decode_tok_s") or 0.0
                    prev_txt = f" | Prev Decode: {BOLD}{speed_col(pdec, True)}{pdec:5.1f} t/s{RESET}"
                lines.append(
                    f" {DIM}[IDLE]{RESET} {YELLOW}Last Request: CANCELLED ({last.get('duration_s') or 0:.1f}s){RESET}{prev_txt}"
                )
                lines.append(
                    f" {DIM}Last Turn:{RESET} VRAM Hit {CYAN}{hit:4.1f}%{RESET} | "
                    f"Ctx {fmt_k(ptot)} (cch {fmt_k(reus)}, {cpct:.0f}%) | {YELLOW}0 tok (cancel){RESET}"
                )
            else:
                pf_txt = f"{speed_col(pf_rate, False)}{pf_rate:6.0f} t/s" if pf_rate > 0 else f"{GREEN} cache"
                lines.append(
                    f" {DIM}[IDLE]{RESET} Last Decode: {BOLD}{speed_col(dec_rate, True)}{dec_rate:5.1f} t/s{RESET} | "
                    f"Last Prefill: {BOLD}{pf_txt}{RESET}"
                )
                lines.append(
                    f" {DIM}Last Turn:{RESET} VRAM Hit {CYAN}{hit:4.1f}%{RESET} | "
                    f"MTP {MAGENTA}{dpct:4.1f}%{RESET} ({dacc}/{doff}) | "
                    f"Ctx {fmt_k(ptot)} (cch {fmt_k(reus)}, {cpct:.0f}%)"
                )
        else:
            lines.append(f" {DIM}[IDLE] Waiting for requests...{RESET}")
            lines.append(f" {DIM}Send a prompt from OpenCode or {url}/{RESET}")

    lines.append(sep)

    if gpu:
        lines.append(
            f" {DIM}GPU:{RESET} {BOLD}{gpu['used_mib']/1024:.2f}/{gpu['total_mib']/1024:.1f}G{RESET} "
            f"{gpu['temp']}C {gpu['power']}W | "
            f"{DIM}Experts:{RESET} {CYAN}{exp_slots:,}{RESET} ({exp_mib/1024:.1f}G, {workers}t)"
        )
    else:
        lines.append(f" {DIM}VRAM Experts:{RESET} {CYAN}{exp_slots:,}{RESET} ({exp_mib/1024:.1f}G, {workers}t)")

    ram_txt = ""
    if psutil:
        vm = psutil.virtual_memory()
        ram_txt = f"{DIM}RAM:{RESET} {BOLD}{vm.used/(1024**3):.1f}/{vm.total/(1024**3):.1f}G{RESET} ({GREEN}{vm.available/(1024**3):.1f}G free{RESET}) | "
    cc_used_g = (cc.get("bytes") or 0) / (1024 ** 3)
    cc_bud_g = (cc.get("budget_mib") or 0) / 1024.0
    cc_parked = cc.get("parked") or 0
    cc_slots = cc.get("slots") or 0
    cc_ev = cc.get("evictions") or 0
    tot_reused = totals.get("reused") or cc.get("reused_tokens") or 0
    tot_prompt = totals.get("prompt_tokens") or cc.get("prompt_tokens") or 0
    tot_cpct = (100.0 * tot_reused / tot_prompt) if tot_prompt > 0 else 0.0
    ev_txt = f",ev:{cc_ev}" if cc_ev > 0 else ""
    park_s = f"{cc_used_g:.1f}/{cc_bud_g:.0f}G({cc_parked}/{cc_slots}s{ev_txt})" if cc_bud_g > 0 else "off"
    cch_col = GREEN if tot_cpct >= 85 else (YELLOW if tot_cpct >= 60 else DIM)
    lines.append(
        f" {ram_txt}{DIM}Park:{RESET} {park_s} | "
        f"{DIM}Hit:{RESET} {BOLD}{cch_col}{tot_cpct:.0f}%{RESET} ({fmt_k(tot_reused)})"
    )
    lines.append(sep)

    max_rows = max(3, min(12, rows - len(lines) - 4))
    wide = w >= 86
    if wide:
        lines.append(
            f"{BOLD} {'Time':<8} {'Ctx (Cache)':>15} {'Prefill':>9} "
            f"{'Out':>5} {'Decode':>9} {'VRAM%':>6} {'MTP%':>6} {'Dur':>6}{RESET}"
        )
    else:
        lines.append(
            f"{BOLD} {'Time':<5} {'Ctx/Cch':>11} {'Read':>7} {'Write':>7} {'Hit':>5} {'MTP':>5}{RESET}"
        )

    for r in reqs[:max_rows]:
        ts = fmt_ts(r.get("time"))
        ptot = r.get("prompt_total") or r.get("prompt_tokens") or 0
        reus = r.get("reused") or 0
        pread = r.get("prompt_read") or 0
        pms = r.get("prompt_ms") or 0.0
        pf = (pread / (pms / 1000.0)) if (pms > 0 and pread > 0) else 0.0
        out_n = r.get("output_tokens") or r.get("engine_generated") or 0
        dec = r.get("decode_tok_s") or 0.0
        hit = (r.get("hit_rate") or 0.0) * 100.0
        doff = r.get("drafts_offered") or 0
        dacc = r.get("drafts_accepted") or 0
        dpct = (100.0 * dacc / doff) if doff > 0 else 0.0
        dur = r.get("duration_s") or 0.0
        finish = (r.get("finish") or "").lower()
        is_cancel = finish in ("disconnect", "cancel", "cancelled", "abort", "error") and out_n == 0
        dcol = YELLOW if is_cancel else speed_col(dec, True)

        if wide:
            ctx_s = f"{fmt_k(ptot)} ({fmt_k(reus)})"
            if is_cancel:
                pf_s = "  cancel" if pf <= 0 else f"{pf:6.0f}t/s"
                dec_s = f"{YELLOW}{'cancel':>9}{RESET}"
                mtp_s = f"{DIM}{'---':>6}{RESET}"
            else:
                pf_s = f"{pf:6.0f}t/s" if pf > 0 else "   cache"
                dec_s = f"{BOLD}{dcol}{dec:6.1f}t/s{RESET}"
                mtp_s = f"{dpct:5.1f}%"
            lines.append(
                f" {DIM}{ts:<8}{RESET} {ctx_s:>15} {CYAN}{pf_s:>9}{RESET} "
                f"{out_n:>5} {dec_s} {hit:5.1f}% {mtp_s} {dur:5.1f}s"
            )
        else:
            ctx_s = f"{fmt_k(ptot)}/{fmt_k(reus)}"
            if is_cancel:
                pf_s = "cancel" if pf <= 0 else f"{pf:5.0f}"
                dec_s = f"{YELLOW}{'cancel':>7}{RESET}"
                mtp_s = f"{DIM}{'---':>5}{RESET}"
            else:
                pf_s = f"{pf:5.0f}" if pf > 0 else "cache"
                dec_s = f"{BOLD}{dcol}{dec:7.1f}{RESET}"
                mtp_s = f"{dpct:4.0f}%"
            lines.append(
                f" {DIM}{ts[:5]:<5}{RESET} {ctx_s:>11} {CYAN}{pf_s:>7}{RESET} "
                f"{dec_s} {hit:4.0f}% {mtp_s}"
            )

    if not reqs:
        lines.append(f"{DIM} No completed requests yet.{RESET}")

    lines.append(sep)
    lines.append(f"{DIM} Web: {url}/ | 0.4s refresh | Ctrl+C exit{RESET}")
    return [clip_ansi(ln, w) for ln in lines[: max(4, rows - 1)]]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8080")
    ap.add_argument("--interval", type=float, default=0.4)
    args = ap.parse_args()

    url = args.url.rstrip("/")
    gpu = None
    last_gpu = 0.0
    prev_size = (0, 0)
    sys.stdout.write("\033[2J\033[H\033[?25l")
    sys.stdout.flush()
    try:
        while True:
            now = time.monotonic()
            if now - last_gpu >= 2.0:
                gpu = sample_gpu()
                last_gpu = now
            metrics = fetch_json(f"{url}/metrics")
            sz = shutil.get_terminal_size((96, 26))
            size = (sz.columns, sz.lines)
            if size != prev_size:
                sys.stdout.write("\033[2J\033[H")
                prev_size = size
            rendered = render_lines(metrics, gpu, url, sz.columns, sz.lines)
            buf = "\033[H" + "\n".join(ln + "\033[K" for ln in rendered) + "\033[J"
            sys.stdout.write(buf)
            sys.stdout.flush()
            time.sleep(args.interval)
    except KeyboardInterrupt:
        return 0  # intentional: clean Ctrl+C exit restoring cursor in finally
    finally:
        sys.stdout.write("\033[?25h" + RESET + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    raise SystemExit(main())
