; E11 Finding A as an SMT query. The verdict semantics (both branches are uvm_info, severity 0)
; are transcribed by hand from simpleadder_scoreboard.sv:47-53; the solver does not derive them.
(set-logic QF_LIA)
(declare-const a Int) (declare-const b Int) (declare-const y Int)
(assert (and (<= 0 a 3) (<= 0 b 3) (<= 0 y 7)))
(define-fun correct () Bool (= (+ a b) y))
; severity of the message emitted by compare(): 0 = UVM_INFO, 2 = UVM_ERROR
(define-fun severity () Int (ite correct 0 0))
(define-fun checker_error () Bool (>= severity 2))
(assert (and (not correct) (not checker_error)))   ; escape: spec violated, no error
(check-sat)
(get-value (a b y severity))
