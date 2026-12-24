open Hqbricks

module G = Gate_set_impl.Clifford_k

let evaluate program input =
  Evaluator.evaluate_prog program input
    ~rewrite_settings:Evaluator.all_auto ~print:Evaluator.Pr_none

let teleportation missing_phase =
  let open Prog in
  let reference = qreg "ref" ~$1 in
  let input = qreg "input" ~$1 in
  let alice = qreg "alice" ~$1 in
  let bob = qreg "bob" ~$1 in
  let m_input = creg "m_input" ~$1 in
  let m_alice = creg "m_alice" ~$1 in
  let bell target =
    init_qreg reference -- init_qreg target -- (reference |> G.h)
    -- (qbit_val reference ~$0 => (target |> G.x))
  in
  let pre = evaluate (bell input) Hps.one in
  let post = evaluate (bell bob) Hps.one in
  let program =
    init_qreg alice -- init_qreg bob -- (alice |> G.h)
    -- (qbit_val alice ~$0 => (bob |> G.x))
    -- (qbit_val input ~$0 => (alice |> G.x))
    -- (input |> G.h) -- (input -@ m_input) -- (alice -@ m_alice)
    -- (cbit_val m_alice ~$0 => (bob |> G.x))
    -- (if missing_phase then skip else cbit_val m_input ~$0 => (bob |> G.z))
  in
  (pre, program, post)

let ghz8 wrong_prefix =
  let open Prog in
  let data = qreg "data" ~$8 in
  let ancilla = qreg "ancilla" ~$7 in
  let syndrome = creg "syndrome" ~$7 in
  let chain commands = List.fold_left seq skip commands in
  let idx = i_of_int in
  let layer shift =
    chain (List.init 7 (fun i ->
        qbit_val data (idx Stdlib.(i + shift))
        => (q_idx ancilla (idx i) |> G.x)))
  in
  let prefix i =
    let bits = List.filter (fun j -> Stdlib.(not (wrong_prefix && i = 7 && j = 3)))
        (List.init i Fun.id) in
    List.fold_left (fun parity j -> b_xor parity (cbit_val syndrome (idx j))) b_false bits
  in
  let feedback =
    chain (List.init 7 (fun i ->
        let j = Stdlib.(i + 1) in
        prefix j => (q_idx data (idx j) |> G.x)))
  in
  let pre = evaluate (init_qreg data -- init_qreg ancilla) Hps.one in
  let prepare_target =
    init_qreg data -- (q_idx data ~$0 |> G.h)
    -- chain (List.init 7 (fun i ->
         qbit_val data ~$0 => (q_idx data (idx Stdlib.(i + 1)) |> G.x)))
  in
  let post = evaluate prepare_target Hps.one in
  let program =
    (data |> G.h) -- layer 0 -- layer 1 -- (ancilla -@ syndrome) -- feedback
  in
  (pre, program, post)

(* Make measurement path variables coincide with their recorded outcomes.
   The native Discard rule then checks whether the record factors out. *)
let align_history name actual =
  let path i = Hps.Hket.of_var (Hps.Var.Y i) in
  let steps =
    match name with
    | "teleportation" | "missing-phase" -> [ 1 ]
    | "dynamic-ghz8" | "wrong-prefix" -> List.init 7 (fun i -> 7 - i)
    | _ -> assert false
  in
  List.fold_left (fun hps i ->
    let value = Hps.Hket.xor (path i) (path (i - 1)) in
    match Rewrite.Change_var.check_and_apply i value hps with
    | Ok hps -> hps
    | Error message -> failwith message) actual steps

let () =
  let name = Sys.argv.(1) in
  let pre, program, post =
    match name with
    | "teleportation" -> teleportation false
    | "missing-phase" -> teleportation true
    | "dynamic-ghz8" -> ghz8 false
    | "wrong-prefix" -> ghz8 true
    | _ -> invalid_arg "unknown pre/post case"
  in
  let start = Unix.gettimeofday () in
  let actual = evaluate program pre in
  let auto = Assertion.hps_satisfies post actual in
  let auto_elapsed = Unix.gettimeofday () -. start in
  let retry = Unix.gettimeofday () in
  let aligned = Assertion.hps_satisfies post (align_history name actual) in
  let guided_elapsed = Unix.gettimeofday () -. retry in
  Printf.printf "%s automatic=%b %.6fs guided=%b %.6fs\n"
    name auto auto_elapsed aligned guided_elapsed
