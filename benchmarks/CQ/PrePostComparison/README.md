# 原生 pre/post 比較

[逐案結果與時間](RESULTS.md) · [論文案例 CSV](paper-results.csv) · [AutoQ 全部 75 案 CSV](family-results.csv)

本次實驗以 AutoQ 原生 `ver` 檢查單一 root 的 pre/post。HQbricks 執行原生 HPS 並使用 `Assertion.hps_satisfies` 或原生 `Concretization.hps_proba_cmem` 檢查指定事件的機率是否恰好為 1。IRENE 以原生 worker 比較參考程式和待測程式的指定輸出。Python 負責產生規格、整理及計時。

## 驗證範圍

- [論文案例](cases/) 共 35 組。IRENE 的 Hybrid-QASM 取 17 組，Qubit Reuse 取全部 10 組，另取 CaQR 有實際重用的 3 筆，其中兩筆 BV 相同。HQbricks 包含 1、2、3 位元 exact QPE 和 2、4 qubit 平行 teleportation。兩個 RUS 案例含無界 while。兩個 inverse QFT 與兩個 MBQC 案例需要 π/8 旋轉，兩個 amplitude damping 案例需要非 dyadic 角度。IPE 需要 fixed-width angle 的回饋運算。這些超出本次 AutoQ FiveTuple 和程式語法的範圍。HQbricks 的 approximate QPE、bounded RUS 和 noisy QEC 需要機率下界。此輪聚焦前面討論的案例集，未納入 IRENE 的整批 SQbricks 生成電路或其他純量子套件。
- 論文中的任意單 qubit 輸入以六個配置表示，包含 0、1、+、−、+i 和 Bell pair。Remote CNOT 有十個配置，包含兩組 Bell pair 與兩資料 qubits 間的糾纏。選擇位元和 color mask 一起區分配置。量測紀錄在最後一次使用後清除，無關的量子線在最後一次量測後復位。保留所有指定輸出與 reference。若投影可能是全零向量，post 的單一共同振幅參數 `a` 允許它等於零。每一棵非零輸出樹仍須符合指定的相對振幅。GHZ 和 qubit reuse 的原始初始狀態固定為全零。
- 帶有多個純態輸入的 HQbricks 版本逐一執行這些輸入。Exact QPE 與平行 teleportation 使用 HQbricks 原始的 symbolic verification 函式。它們的輸入表示及線路數和 AutoQ 有別。Qubit Reuse、CaQR 和 Pauli frame 測的是輸出支撐集的包含關係。讀出允許集合由參考程式的精確終端振幅支撐集建立。AutoQ 編譯一段確定性的 classical 判定，將不允許的字串標記為錯誤。HQbricks 檢查允許字串總機率恰好為 1。這三類測試不涵蓋完整輸出分布。
- [本地案例索引](../cases.json) 的 75 組包含 44 個正式案例、11 個 factored、10 個 scaling 和 10 個 examples。LF-REP 的外部測試透過額外量測產生所有錯誤模式，再對超出半數的模式取補集。所得集合精確涵蓋所有允許的錯誤樣式，包含空錯誤。LF-REP n=13 有 4,096 種輸入。IRENE 比較所有資料、reference 與原本的輔助線。HQbricks 使用相同目標或其逆準備加上零讀出。外部工具對有明確 classical store 的小範例逐一檢查每個 store。
- LF-W 的初態每個資料位振幅比為 3:1。以兩個輔助 qubits 的 Hadamard、CCX、Hadamard 和零結果投影精確準備。只有成功準備時才計算違例。以正交投影檢查各資料位的目標態。錯誤 W 規格的奇分支另外檢查相鄰 SWAP 對稱性及 Hamming weight 1。外部測試以單一違例 bit 表達條件，保留原本允許的任意非零分支尺度。這組轉譯增加額外 qubits 和量測。
- IRENE 的 `eq` 和 `neq` 指的是上述參考程式與候選程式的可觀測輸出。HQbricks 的 `no-proof` 表示 assertion 沒有證明，可能有錯誤的輸出，也可能是符號式未化簡。原生 HQbricks 無法處理部分複數相位的向量加法時標記 `unsupported`。使用 `Rewrite.Change_var` 的 GHZ 結果另列 guided 欄。外部工具沒有 sLSTA 的顏色序列，因此 `forget-wrong-color` 及 `read-after-forget` 僅能在 AutoQ 執行。

## 計時與重跑

Mac mini Apple M6，24 GB，macOS 27.0.1。每次執行上限 60 秒，主程序 RSS 上限 6 GiB。小型案例取 3 次或 5 次中位數，超過 2 秒者保留單次。部分工作重疊執行。CSV 列出各自的 run count、wall time 與 RSS。AutoQ 的核心時間涵蓋 execution、graph preparation 與 inclusion。量子閘與量測時間包含在 execution 裡。HQbricks 的內部時間包含原生符號執行與檢查。IRENE 使用其 worker 回報的工具時間，包含解析與比較。不同編碼的時間宜作為案例觀察。

完整建置與重跑方式見 [CQ 實驗 README](../README.md#reproducing-the-experiments)。在 AutoQ 根目錄完成建置後，執行以下命令。輸出目錄須為新目錄。

```sh
python3 benchmarks/CQ/reproduce.py build/cq-native --suite native
```

`build/cq-native/native/` 會保留兩組原生結果、guided 的獨立紀錄、轉譯後的程式與逐案表格。若只想複查個別案例，可用下方命令。預設會使用已收錄的論文案例，`--case` 依名稱子字串篩選，可以重複指定。單獨重跑本地案例時，先用 `local.py` 產生外部工具的輸入。

```sh
base=benchmarks/CQ/PrePostComparison
hq=build/cq-tools/hqbricks/_build/default/example/native_hq.exe
irene=build/cq-tools/irene/target/release/irene-experiment-worker
python3 "$base/run_native.py" build/bell.csv --autoq build/cli/autoq --hq "$hq" \
  --case teleportation-identity --case teleportation-missing-phase-correction --reps 5
python3 "$base/local.py" build/lf-inputs
python3 "$base/run_native.py" build/rep.csv --local build/lf-inputs \
  --autoq build/cli/autoq --hq "$hq" --irene "$irene" --case LF-REP/factored-n13-good
```

## Pilot comparison of Bell and GHZ specifications

This pilot compares AutoQ's single-root sLSTA verification and HQbricks'
native HPS refinement assertion on two loop-free properties. One teleportation
case is common to the two papers. The other case turns IRENE's dynamic GHZ
equivalence benchmark into a direct state-preparation obligation.

| Case | AutoQ `ver` | AutoQ states / transitions before inclusion | HQbricks automatic | HQbricks with checked rewrite hints |
| --- | --- | ---: | --- | --- |
| Teleportation | Proved | 11 / 11 | No proof | Proved |
| Teleportation, missing phase correction | Failed inclusion | 16 / 16 | No proof | No proof |
| Dynamic GHZ-8 | Proved | 37 / 37 | No proof | Proved |
| Dynamic GHZ-8, wrong prefix parity | Failed inclusion | 50 / 50 | No proof | No proof |

The native HQbricks refinement test is proof-oriented. Its false result records
the absence of a proof from the selected rules. The bad cases have direct
counterexamples. In teleportation, a first measurement result of 1 leaves the
reference and Bob in the minus Bell state when the Z correction is omitted.
In GHZ-8, syndrome bit 3 equal to 1 and the other syndrome bits zero gives
an X error on the last data qubit when that bit is omitted from its correction.

### Specifications

- **Teleportation.** The precondition places the input qubit in a Bell pair
  with a reference qubit. The postcondition requires that same Bell pair
  between the reference and Bob. This proves transfer of arbitrary quantum
  inputs, including their coherence with a reference. The official HQbricks
  example initializes its input with a symbolic basis label and uses native
  `hps_satisfies`. This pilot uses the same Bell specification in both tools.
  [HQbricks example](https://github.com/Qbricks/hqbricks/blob/91bd1bd0225eeb4c76c73b09b948f8eb00c71cce/example/teleportation.ml) ·
  [IRENE cases](https://github.com/WindOctober/Irene/tree/FSE-Ver/benchmarks/openqasm3-programs/programs/teleportation-identity)
- **Dynamic GHZ-8.** The precondition is all zero. The postcondition is the
  normalized eight-qubit GHZ state on the data qubits after the seven adjacent
  parity measurements and classical prefix-parity corrections. AutoQ uses
  variadic `XOR`; HQbricks uses its native Boolean expression tree.
  [IRENE programs and wrong-prefix mutant](https://github.com/WindOctober/Irene/tree/FSE-Ver/benchmarks/openqasm3-programs/programs/dynamic-ghz)

The specified quantum outputs are pure in the positive cases. The AutoQ
encodings reset the measured qubits using the outcome already in the classical
store, then apply `forget;`. The HQbricks measurement consumes the measured
qubits, and the refinement assertion discards the classical outcomes after it
can factor them away. Both test the stated quantum output and allow its
measurement-record probabilities to vary.

The guided HQbricks runs use its checked `Rewrite.Change_var` to express
measurement path variables as the actual measurement outcomes before calling
`Assertion.hps_satisfies`. The Bell case needs one substitution and the GHZ-8
case needs seven. Both tools use their own verification procedures and no
density-matrix comparison is called. The two examples cover functionality. Their small size and different
garbage-handling paths limit runtime comparisons.

The HQbricks paper's approximate QPE, bounded RUS, and noisy QEC include
probability specifications. This pilot does not test those specifications.
An outcome-only test for a variant would express a different obligation.
[HQbricks case studies](https://arxiv.org/html/2604.24578v1#S9)

### Run the pilot

Run from the AutoQ repository root:

```sh
base=benchmarks/CQ/PrePostComparison
for program in "$base"/*/*.qasm; do
    case_dir=${program%/*}
    build/cli/autoq ver --slsta-sizes "$case_dir/pre.slsta" "$program" "$case_dir/post.slsta"
done
```

The [worker setup](../README.md#2-build-the-external-workers) also builds
the pilot executable. The four invocations each report the automatic and
guided assertion results separately.

```sh
pilot=build/cq-tools/hqbricks/_build/default/example/autoq_hqbricks_prepost.exe
for case_name in teleportation missing-phase dynamic-ghz8 wrong-prefix; do
    "$pilot" "$case_name"
done
```
