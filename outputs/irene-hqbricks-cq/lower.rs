// Build as a second binary in the official irene-experiment-worker package.
use irene::{frontend::{openqasm2, openqasm3}, ir::*, utils::load_openqasm_source};
use serde_json::{Value, json};
use std::{env, path::Path};

fn number(value: &NumericExpr) -> Value {
    use NumericExprKind::*;
    match &value.kind {
        Rational(v) => json!(["r", v.to_string()]),
        Constant(c) => json!(["const", format!("{c:?}")]),
        Input(id) => json!(["input", id.0]),
        Neg(a) => json!(["neg", number(a)]),
        Add(a,b) => json!(["+", number(a), number(b)]),
        Sub(a,b) => json!(["-", number(a), number(b)]),
        Mul(a,b) => json!(["*", number(a), number(b)]),
        Div(a,b) => json!(["/", number(a), number(b)]),
    }
}

fn boolean(value: &ClassicalExpr) -> Value {
    use ClassicalExprKind::*;
    match &value.kind {
        Bool(v) => json!(["literal", v]),
        Bit(v) => json!(["bit", [v.register.0, v.index]]),
        Not(a) => json!(["not", boolean(a)]),
        Eq(a,b) => json!(["eq", boolean(a), boolean(b)]),
        And(a,b) => json!(["and", boolean(a), boolean(b)]),
        Or(a,b) => json!(["or", boolean(a), boolean(b)]),
        Xor(a,b) => json!(["xor", boolean(a), boolean(b)]),
    }
}

fn registers(values: &[Register]) -> Vec<Value> {
    values.iter().map(|r| json!([r.id.0, r.name, r.width])).collect()
}

fn block(b: &Block) -> Value {
    let ops: Vec<Value> = b.statements.iter().map(|stmt| {
        use StatementKind::*;
        match &stmt.kind {
            Reset(q) => json!(["reset", [q.register.0, q.index]]),
            Apply { gate, parameters, qubits } => json!([
                "gate", format!("{gate:?}"),
                qubits.iter().map(|q| [q.register.0,q.index]).collect::<Vec<_>>(),
                parameters.iter().map(number).collect::<Vec<_>>()
            ]),
            Measure { qubit, target } => json!([
                "measure", [qubit.register.0, qubit.index], [target.register.0,target.index]
            ]),
            Assign { target, value } => json!(["assign", [target.register.0,target.index], boolean(value)]),
            If { condition, then_branch, else_branch } =>
                json!(["if", boolean(condition), block(then_branch), block(else_branch)]),
            Scope(body) => json!(["scope", block(body)]),
        }
    }).collect();
    json!([registers(&b.classical_registers), ops])
}

fn run() -> Result<(), String> {
    let path = env::args().nth(1).ok_or("expected QASM file")?;
    let source = load_openqasm_source(Path::new(&path)).map_err(|e| e.to_string())?;
    let program = match source.version.major {
        2 => openqasm2::parse_str(&source.text, &path).map_err(|e| e.to_string()),
        3 => openqasm3::parse_str(&source.text, &path).map_err(|e| e.to_string()),
        _ => return Err("unsupported QASM version".into())
    }?;
    if !program.numeric_inputs.is_empty() {
        return Err("numeric inputs are outside the comparison adapter".into());
    }
    println!("{}", json!({
        "qubits": registers(&program.quantum_registers),
        "bits": registers(&program.classical_registers),
        "body": block(&program.body),
    }));
    Ok(())
}

fn main() {
    if let Err(error) = run() {
        eprintln!("{error}");
        std::process::exit(1);
    }
}
