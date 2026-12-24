open Hqbricks
open Yojson.Basic.Util
open Cq_input

let evaluate program input =
  Evaluator.evaluate_prog program input ~rewrite_settings:Evaluator.all_auto ~print:Evaluator.Pr_none

let read_ints name record = member name record |> to_list |> List.map to_int

let initial nq nc prep =
  let input =
    List.fold_left (fun hps i -> Hps.add_cmem (cname i, 0) Hps.Hket.zero hps)
      Hps.one (List.init nc Fun.id)
  in
  let initialize = seq (List.init nq (fun i -> Prog.init_qreg (q i))) in
  evaluate (Prog.seq initialize prep) input

let target qout undo =
  let initialize = seq (List.map (fun i -> Prog.init_qreg (q i)) qout) in
  let prep = Option.get (Prog.inverse_unitary undo) in
  let spec = evaluate (Prog.seq initialize prep) Hps.one in
  spec

(* Retain the entire original measurement record as past memory. The present
   memory contains only the requested outputs, as in the IRENE interface. *)
let observable bits (hps : Hps.t) =
  let current = List.hd hps.output.cmem_stack in
  let visible = List.fold_left (fun mem i ->
      let key = (cname i, 0) in
      Hps.Mem.add key (Hps.Mem.find key current) mem) Hps.Mem.empty bits in
  Hps.set_cmem_stack (visible :: hps.output.cmem_stack) hps

let probability bits allowed hps =
  let hps = observable bits hps in
  let spec word =
    List.mapi (fun j i -> (i, word.[j])) bits
    |> List.fold_left (fun mem (i, value) ->
         Hps.Mem.add (cname i, 0) (if value = '1' then Hps.Hket.one else Hps.Hket.zero) mem)
         Hps.Mem.empty
  in
  let p = List.fold_left (fun sum word ->
      let mass = Concretization.hps_proba_cmem (spec word) hps in
      Hps.Scalar.(simp (SAdd (sum, mass)))) Hps.Scalar.zero allowed in
  if Hps.Scalar.equal p Hps.Scalar.one then "proved"
  else match Hps.Scalar.to_q p with
    | Some value -> "no-proof(" ^ Q.to_string value ^ ")"
    | None -> "no-proof(unsimplified scalar)"

let align_history hps =
  let path i = Hps.Hket.of_var (Hps.Var.Y i) in
  let rec align i hps =
    if i = 0 then hps
    else
      let value = Hps.Hket.xor (path i) (path (i - 1)) in
      match Rewrite.Change_var.check_and_apply i value hps with
      | Ok hps -> align (i - 1) hps
      | Error message -> failwith message
  in
  align (hps.Hps.y_count - 1) hps

let run request =
  let nq = member "qubits" request |> to_int in
  let nc = member "bits" request |> to_int in
  let cout = read_ints "cout" request in
  let qout = read_ints "qout" request in
  let program = block (member "operations" request |> to_list) in
  let probes = member "probes" request |> to_list in
  let total = ref 0. in
  let check probe =
    let label = member "name" probe |> to_string in
    let pre = initial nq nc (block (member "prep" probe |> to_list)) in
    let undo = block (member "undo" probe |> to_list) in
    let post = if cout = [] then Some (target qout undo) else None in
    let allowed = member "allowed" probe |> to_list |> List.map to_string in
    let start = Unix.gettimeofday () in
    let result =
      try
        let actual = evaluate program pre in
        let actual = if Array.length Sys.argv > 2 && Sys.argv.(2) = "--guided"
          then align_history actual else actual in
        match post with
        | None -> probability cout allowed actual
        | Some spec when Assertion.hps_satisfies spec actual -> "proved"
        | Some _ when Array.length Sys.argv > 2 -> "no-proof"
        | Some _ ->
            let projected = evaluate undo actual in
            let record = List.mapi (fun j q -> (q,nc+j)) qout in
            let measure = seq (List.map (fun (i,j) -> Prog.meas (q i) (c j)) record) in
            let measured = evaluate measure projected in
            probability (List.map snd record) [String.make (List.length qout) '0'] measured
      with Failure message -> "unsupported(" ^ message ^ ")"
    in
    total := !total +. (Unix.gettimeofday () -. start);
    Printf.printf "PROBE %s %s\n%!" label result;
    result
  in
  let results = List.map check probes in
  Printf.printf "HQ_TIME %.9f\n" !total;
  Printf.printf "HQ_RESULT %s\n"
    (if List.for_all ((=) "proved") results then "proved"
     else if List.exists (String.starts_with ~prefix:"no-proof") results then "no-proof"
     else "unsupported")

let () =
  if Sys.argv.(1) = "--qpe" then (
    let start = Unix.gettimeofday () in
    Algo_verif.Qpe.verify_symbolic_exact (int_of_string Sys.argv.(2));
    Printf.printf "HQ_TIME %.9f\nHQ_RESULT proved\n" (Unix.gettimeofday () -. start))
  else if Sys.argv.(1) = "--teleportation" then (
    let start = Unix.gettimeofday () in
    Algo_verif.Teleportation.verify (int_of_string Sys.argv.(2));
    Printf.printf "HQ_TIME %.9f\nHQ_RESULT proved\n" (Unix.gettimeofday () -. start))
  else run (Yojson.Basic.from_file Sys.argv.(1))
