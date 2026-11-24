#!/usr/bin/env python3
"""Construct inventory of the four checkers (monitor and scoreboard sources, master version).

  python3 tools/extract/inventory.py            # markdown table on stdout,
                                                # results/extraction/inventory.json

Counts are textual: comments are removed, then each pattern is counted per file with a regular
expression. A count is the number of occurrences in the source text, not of executions and not
of elaborated instances. The first occurrence per IP is given as file:line.
"""
import collections, json, pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[2]
A = "artifacts/opentitan_"
FILES = collections.OrderedDict([
    ("pwm", [A + "pwm/master/pwm_monitor/pwm_monitor.sv", A + "pwm/master/dv/env/pwm_scoreboard.sv"]),
    ("pattgen", [A + "pattgen/master/pattgen_agent/pattgen_monitor.sv", A + "pattgen/master/dv/env/pattgen_scoreboard.sv"]),
    ("spi_host", [A + "spi_host/master/spi_agent/spi_monitor.sv", A + "spi_host/master/dv/env/spi_host_scoreboard.sv"]),
    ("csrng", [A + "csrng/master/csrng_agent/csrng_monitor.sv", A + "csrng/master/push_pull_agent/push_pull_monitor.sv",
               A + "csrng/master/dv/env/csrng_scoreboard.sv"]),
])
P = collections.OrderedDict([
    ("forever loop", r"\bforever\b"),
    ("@(posedge|negedge ...) on a signal", r"@\s*\(\s*(posedge|negedge)\b"),
    ("@(clocking block) / @(cb)", r"@\s*\(?\s*[\w.]*\b(cb|mon_cb|host_cb|device_cb|\w+_cb)\b"),
    ("@(expr) level change, other", r"@\s*\((?!\s*(posedge|negedge)\b)(?![\w.\s]*\b\w*cb\b)"),
    ("# delay (statement)", r"(?<![\w\)\]])\s#\s*(\d|\(|[a-zA-Z_])(?![^;\n]*\)\s*\w+\s*[;(=\[])"),
    ("fork", r"\bfork\b(?!\s*;)"),
    ("join_none", r"\bjoin_none\b"),
    ("join_any", r"\bjoin_any\b"),
    ("join (all)", r"\bjoin\b(?!_)"),
    ("disable fork", r"\bdisable\s+fork\b"),
    ("wait fork", r"\bwait\s+fork\b"),
    ("DV_SPINWAIT / DV_SPINWAIT_EXIT / DV_WAIT", r"`DV_(SPINWAIT\w*|WAIT\w*)"),
    ("wait(cond)", r"\bwait\s*\("),
    ("TLM analysis fifo declaration", r"\buvm_tlm_analysis_fifo\b"),
    ("fifo .get / .peek / .try_get / .used", r"\.\s*(get|peek|try_get|try_peek|used|is_empty)\s*\("),
    ("analysis port .write", r"\.\s*write\s*\("),
    ("mailbox / semaphore / named event", r"\b(mailbox|semaphore)\b|^\s*event\s+\w|->\s*\w+\s*;"),
    ("queue declaration [$]", r"\[\s*\$\s*(:\s*\w+\s*)?\]"),
    ("associative array declaration", r"\b\w+\s*\[\s*(string|int|uint|bit\s*\[[^\]]*\]|\w+_e|\w+_t|\*)\s*\]\s*(\[[^\]]*\]\s*)*[;=]"),
    ("queue / array method (push, pop, size, delete, exists)", r"\.\s*(push_back|push_front|pop_front|pop_back|size|delete|exists|insert)\s*\(?"),
    ("virtual interface access (vif.)", r"\b\w*vif\s*\.\s*\w+"),
    ("uvm_config_db", r"\buvm_config_db\b"),
    ("RAL mirror read (get_mirrored_value, `gmv, get_field_val)", r"\bget_mirrored_value\b|`gmv\b|\bget_field_val\b|\bget_reg_fld_mirror_value\b"),
    ("RAL predict", r"\.\s*predict\s*\("),
    ("RAL lookup by address / name (get_reg_by_offset, get_name)", r"\bget_reg_by_offset\b|csr\.get_name\s*\("),
    ("backdoor / uvm_hdl_read / csr_peek", r"\buvm_hdl_(read|check_path|deposit|force)\b|\bcsr_peek\b|\bbackdoor\b|UVM_BACKDOOR"),
    ("DPI call or import", r'import\s+"DPI|\b\w*_dpi_\w+\s*\(|\bc_dpi\w*|\baes_model_pkg\b|\bsv_dpi\w*'),
    ("`uvm_error", r"`uvm_error\b"),
    ("`uvm_fatal", r"`uvm_fatal\b"),
    ("`DV_CHECK* (error or fatal)", r"`DV_CHECK\w*"),
    ("`DV_EOT_PRINT* (end-of-test queue check)", r"`DV_EOT_PRINT\w*"),
    ("uvm_object compare()", r"\.\s*compare\s*\("),
    ("dynamic allocation (type_id::create, new)", r"::\s*type_id\s*::\s*create\b|=\s*new\b"),
    ("$cast / `downcast", r"\$cast\b|`downcast\b"),
    ("real time ($time, $realtime, time/realtime variable)", r"\$(real)?time\b|^\s*(real)?time\s+\w"),
    ("randomisation in checker ($urandom, randomize, std::randomize)", r"\$urandom\w*|\brandomize\s*\("),
    ("coverage sample", r"\.\s*sample\s*\("),
    ("case on CSR name (string)", r"\bcase\s*\(\s*csr\.get_name\s*\(\s*\)\s*\)"),
    ("process handle / disable <label>", r"\bprocess\s*::|\bdisable\s+(?!fork)\w+"),
])


def strip(text):
    text = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    return "\n".join(re.sub(r"//.*$", "", l) for l in text.split("\n"))


def main():
    res = collections.OrderedDict()
    sizes = {}
    for ip, files in FILES.items():
        sizes[ip] = 0
        for f in files:
            text = strip((ROOT / f).read_text())
            sizes[ip] += text.count("\n") + 1
            lines = text.split("\n")
            for name, pat in P.items():
                r = res.setdefault(name, collections.OrderedDict()).setdefault(ip, dict(count=0, first=None))
                for i, l in enumerate(lines, 1):
                    k = len(re.findall(pat, l))
                    if k:
                        r["count"] += k
                        r["first"] = r["first"] or f"{pathlib.Path(f).name}:{i}"
    (ROOT / "results/extraction/inventory.json").write_text(json.dumps(dict(files=FILES, lines=sizes, constructs=res), indent=1) + "\n")
    print("| Construct | " + " | ".join(FILES) + " |")
    print("|---|" + "---|" * len(FILES))
    print("| Source lines (monitor + scoreboard files) | " + " | ".join(str(sizes[ip]) for ip in FILES) + " |")
    for name, per in res.items():
        print(f"| {name} | " + " | ".join(f"{per[ip]['count']}" + (f" (`{per[ip]['first']}`)" if per[ip]["first"] else "")
                                           for ip in FILES) + " |")


if __name__ == "__main__":
    main()
