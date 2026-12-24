open Hqbricks
open Yojson.Basic.Util

let ( ~$ ) = Prog.Base.i_of_int
let i_of_int = Prog.Base.i_of_int
let qreg = Prog.Base.qreg
let creg = Prog.Base.creg
let qbit_val = Prog.Base.qbit_val
let cbit_val = Prog.Base.cbit_val
let b_true = Prog.Base.b_true
let b_false = Prog.Base.b_false
let b_not = Prog.Base.b_not
let b_and = Prog.Base.b_and
let b_xor = Prog.Base.b_xor

module G = Gate_set_impl.Clifford_k

let qname i = "q" ^ string_of_int i
let cname i = "c" ^ string_of_int i
let q i = qreg (qname i) ~$1
let c i = creg (cname i) ~$1
let seq = List.fold_left Prog.seq Prog.skip

let rec boolean = function
  | `List [ `String "bit"; `Int i ] -> cbit_val (c i) ~$0
  | `List [ `String "literal"; `Bool b ] -> if b then b_true else b_false
  | `List [ `String "not"; a ] -> b_not (boolean a)
  | `List [ `String op; a; b ] ->
      let a, b = (boolean a, boolean b) in
      (match op with
      | "and" -> b_and a b
      | "or" -> b_not (b_and (b_not a) (b_not b))
      | "ne" | "xor" -> b_xor a b
      | "eq" -> b_not (b_xor a b)
      | _ -> failwith ("Unsupported Boolean operator " ^ op))
  | _ -> failwith "Malformed Boolean expression"

let controlled gate i j = Prog.if_b_then_p (qbit_val (q i) ~$0) (Prog.Gate (gate (q j)))

(* This HQbricks revision has a SetCReg AST but no evaluator case for it.
   Use the public guard and HPS memory API for deterministic classical writes. *)
let assignment i value =
  let key = (cname i, 0) in
  let evaluate ?(k = Hps.Hket.one) ?var_val:_ ?metrics:_ (hps : Hps.t) =
    let old = Hps.Mem.find key (List.hd hps.output.cmem_stack) in
    let stored = Hps.Hket.(xor (mul old (neg k)) (if value then k else zero)) in
    Hps.add_cmem key stored hps
  in
  Prog.Gate
    { name = "adapter assignment"; qreg_params = []; params = []; evaluate;
      with_params = (fun _ _ -> invalid_arg "Assignment has no gate parameters");
      inverse = (fun () -> invalid_arg "Assignment is not reversible") }

let measure_keep i j =
  seq [ Prog.meas (q i) (c j); Prog.init_qreg (q i);
        Prog.if_b_then_p (cbit_val (c j) ~$0) (Prog.Gate (G.x (q i))) ]

let rec statement = function
  | `List [ `String "if"; condition; `List yes; `List no ] ->
      Prog.if_else (boolean condition) (block yes) (block no)
  | `List [ `String "set"; `Int i; `Bool v ] ->
      assignment i v
  | `List [ `String "measure"; `Int i; `Int j ] -> measure_keep i j
  | `List [ `String "h"; `Int i ] -> Prog.Gate (G.h (q i))
  | `List [ `String "x"; `Int i ] -> Prog.Gate (G.x (q i))
  | `List [ `String "z"; `Int i ] -> Prog.Gate (G.z (q i))
  | `List [ `String "cx"; `Int i; `Int j ] -> controlled G.x i j
  | `List [ `String "cz"; `Int i; `Int j ] -> controlled G.z i j
  | `List [ `String "ccx"; `Int i; `Int j; `Int k ] ->
      Prog.if_b_then_p (b_and (qbit_val (q i) ~$0) (qbit_val (q j) ~$0))
        (Prog.Gate (G.x (q k)))
  | `List [ `String "swap"; `Int i; `Int j ] -> seq [ controlled G.x i j; controlled G.x j i; controlled G.x i j ]
  | `List [ `String "p"; `Int i; `String turns ] ->
      let turn = Q.of_string turns in
      let n = Z.to_int (Q.num turn) in
      let exponent = Z.numbits (Q.den turn) - 1 in
      let gate = Prog.Gate (G.rz (i_of_int (if n < 0 then -exponent else exponent)) (q i)) in
      seq (List.init (abs n) (fun _ -> gate))
  | _ -> failwith "Unsupported circuit instruction"

and block statements = seq (List.map statement statements)

let bit ket =
  if Hps.Hket.is_zero ket then 0
  else if Hps.Hket.is_one ket then 1
  else failwith "Path output still contains a symbolic bit"

let fraction n d = Q.to_string (Q.make n d)
let expr op args = `List (`String op :: args)
let rational value = expr "r" [ `String value ]

let rec encode_scalar = function
  | Hps.Scalar.SFrac (n, d) -> rational (fraction n d)
  | SBool b -> rational (string_of_int (bit b))
  | Sqrt a -> expr "sqrt" [ encode_scalar a ]
  | SAdd (a, b) -> expr "+" [ encode_scalar a; encode_scalar b ]
  | SMul (a, b) -> expr "*" [ encode_scalar a; encode_scalar b ]
  | SPowB (a, b) -> if bit b = 0 then rational "1" else encode_scalar a
  | SNeg a -> expr "neg" [ encode_scalar a ]
  | SInv a -> expr "inv" [ encode_scalar a ]
  | Cos (AFrac (n, d)) -> expr "cos" [ `String (fraction n d) ]
  | Sin (AFrac (n, d)) -> expr "sin" [ `String (fraction n d) ]
  | _ -> failwith "Unsupported non-exact HPS scalar"

let write_paths nq nc (hps : Hps.t) =
  let open Hps in
  let write_path zeros =
    let scalar = Scalar.simp (Scalar.set_all_y zeros hps.scalar) in
    if not (Scalar.eq_zero scalar) then (
      let phase = Phase.set_all_y zeros hps.phase in
      if not (Phase.is_const phase) then failwith "HPS phase still contains variables";
      let turns = Phase.fold (fun _ coef sum -> Q.add (Dyadic1.to_q coef) sum) phase Q.zero in
      let qmem = Mem.set_all_y zeros hps.output.qmem in
      let basis = ref Z.zero in
      for i = 0 to nq - 1 do
        let value = bit (Mem.find (qname i, 0) qmem) in
        basis := Z.add (Z.shift_left !basis 1) (Z.of_int value)
      done;
      let bits =
        if nc = 0 then ""
        else
          let mem = Mem.set_all_y zeros (List.hd hps.output.cmem_stack) in
          String.init nc (fun i -> if bit (Mem.find (cname i, 0) mem) = 1 then '1' else '0')
      in
      let value = `Assoc [ ("bits", `String bits); ("basis", `String (Z.to_string !basis));
                           ("phase", `String (Q.to_string turns)); ("scalar", encode_scalar scalar) ] in
      Printf.printf "H %s\n" (Yojson.Basic.to_string value))
  in
  let rec enumerate support zeros =
    match support with
    | [] -> write_path zeros
    | y :: remaining ->
        enumerate remaining (Y_set.add y zeros);
        enumerate remaining zeros
  in
  enumerate (Support.to_list hps.support) Y_set.empty

let () =
  let request = Yojson.Basic.from_file Sys.argv.(1) in
  let nq = member "qubits" request |> to_int in
  let nc = member "bits" request |> to_int in
  let program =
    seq (List.init nq (fun i -> Prog.init_qreg (q i))
         @ [ block (member "operations" request |> to_list) ])
  in
  let initial =
    List.fold_left (fun hps i -> Hps.add_cmem (cname i, 0) Hps.Hket.zero hps)
      Hps.one (List.init nc Fun.id)
  in
  let rewrite_settings =
    if Array.length Sys.argv > 2 && Sys.argv.(2) = "--no-rewrites" then Evaluator.no_rewrite
    else Evaluator.all_auto
  in
  let hps =
    Evaluator.evaluate_prog ~rewrite_settings ~print:Evaluator.Pr_none program initial
  in
  write_paths nq nc hps
