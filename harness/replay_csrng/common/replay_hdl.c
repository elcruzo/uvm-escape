// PROBE: C definitions of the UVM HDL backdoor imports. The scoreboard's only uvm_hdl_read target is
// tb.dut.u_csrng_core.cmd_arb_idx_q; the testbench publishes the value with replay_set_arb_idx().
#include <string.h>
#include "svdpi.h"
#ifdef __cplusplus
extern "C" {
#endif
static unsigned int g_arb_idx = 0;
static int g_reads = 0;
void replay_set_arb_idx(int v) { g_arb_idx = (unsigned int)v; }
int replay_get_reads(void) { return g_reads; }
int uvm_hdl_check_path(const char *path) { return strstr(path, "cmd_arb_idx_q") != 0; }
int uvm_hdl_read(const char *path, svLogicVecVal *value) {
  for (int i = 0; i < 32; i++) { value[i].aval = 0; value[i].bval = 0; }
  value[0].aval = g_arb_idx; g_reads++;
  return 1;
}
int uvm_hdl_deposit(const char *path, const svLogicVecVal *value) { return 0; }
int uvm_hdl_force(const char *path, const svLogicVecVal *value) { return 0; }
int uvm_hdl_release_and_read(const char *path, svLogicVecVal *value) { return 0; }
int uvm_hdl_release(const char *path) { return 0; }
void *uvm_polling_create(const char *name, int sv_key) { return 0; }
void uvm_polling_set_enable_callback(void *hnd, int enable) {}
int uvm_polling_get_callback_enable(void *hnd) { return 0; }
int uvm_polling_setup_notifier(const char *fullname) { return 0; }
void uvm_polling_process_changelist(void) {}
int uvm_hdl_signal_size(const char *path) { return 0; }
#ifdef __cplusplus
}
#endif
