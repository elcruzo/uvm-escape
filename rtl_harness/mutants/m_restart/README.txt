m_restart: base=master, file=pwm_core.sv
Fault: one spurious clear of the phase counter 301 clocks after the counter start, CNTR_EN still asserted; clr_phase_cntr (the monitor's start pulse) pulses with it. Contrived (injected glitch).
