# 原生 CQ 驗證逐案結果

每個欄位列出判定和工具內部時間。逾時、記憶體上限及診斷列出 wall time。HQbricks 的未證明包含負例與未能化簡的正例。帶提示的結果另列。完整時間、狀態、原因、記憶體與 states/transitions 在 CSV。

[實驗方法](README.md) · [論文案例](paper-results.csv) · [本地案例](family-results.csv)

## 論文案例

| 案例 | 性質 | AutoQ | HQbricks | HQbricks 有提示 | IRENE |
|---|---|---:|---:|---:|---:|
| [`caqr-committed-bv-n10`](cases/caqr-committed-bv-n10/program.qasm) | 所有讀出字串都落在原始電路的可達集合 | 通過 24.220 ms | 已證明 807.903 ms | — | — |
| [`caqr-generated-bv-n10`](cases/caqr-generated-bv-n10/program.qasm) | 所有讀出字串都落在原始電路的可達集合 | 通過 20.884 ms | 已證明 814.732 ms | — | — |
| [`caqr-generated-cc-n10`](cases/caqr-generated-cc-n10/program.qasm) | 所有讀出字串都落在原始電路的可達集合 | 通過 22.826 ms | 已證明 21.652 ms | — | — |
| [`dynamic-ghz8-prefix-correction`](cases/dynamic-ghz8-prefix-correction/program.qasm) | 七個 parity 量測與 prefix correction 產生 GHZ-8 | 通過 46.595 ms | 未證明 12.848 ms | 已證明 0.136 ms | — |
| [`dynamic-ghz8-wrong-prefix`](cases/dynamic-ghz8-wrong-prefix/program.qasm) | 七個 parity 量測與 prefix correction 產生 GHZ-8 | 拒絕 46.515 ms | 未證明 10.498 ms | 未證明 0.099 ms | — |
| [`hqbricks-exact-qpe-n1`](cases/hqbricks-exact-qpe-n1/program.qasm) | 所有基底 eigenstate 的精確 phase bits 必須等於輸入標籤 | 通過 26.510 ms | 已證明 0.018 ms | — | — |
| [`hqbricks-exact-qpe-n2`](cases/hqbricks-exact-qpe-n2/program.qasm) | 所有基底 eigenstate 的精確 phase bits 必須等於輸入標籤 | 通過 54.637 ms | 已證明 0.025 ms | — | — |
| [`hqbricks-exact-qpe-n3`](cases/hqbricks-exact-qpe-n3/program.qasm) | 所有基底 eigenstate 的精確 phase bits 必須等於輸入標籤 | 通過 118.706 ms | 已證明 0.033 ms | — | — |
| [`hqbricks-teleportation-n2`](cases/hqbricks-teleportation-n2/program.qasm) | 平行 teleportation 保留整個輸入 register 與 reference | 通過 13.615 ms | 已證明 0.033 ms | — | — |
| [`hqbricks-teleportation-n4`](cases/hqbricks-teleportation-n4/program.qasm) | 平行 teleportation 保留整個輸入 register 與 reference | 通過 310.721 ms | 已證明 0.046 ms | — | — |
| [`logical-t-gate-teleportation`](cases/logical-t-gate-teleportation/program.qasm) | 在三位元 repetition code 上實現邏輯 T | 通過 179.511 ms | 不支援 0.239 ms | — | — |
| [`logical-t-wrong-correction`](cases/logical-t-wrong-correction/program.qasm) | 在三位元 repetition code 上實現邏輯 T | 拒絕 30.099 ms | 不支援 0.226 ms | — | — |
| [`magic-ty-injection`](cases/magic-ty-injection/program.qasm) | 實現 Ry(π/4) 並保留 reference 相干性 | 通過 2.184 ms | 不支援 0.314 ms | — | — |
| [`magic-ty-wrong-feedforward`](cases/magic-ty-wrong-feedforward/program.qasm) | 實現 Ry(π/4) 並保留 reference 相干性 | 拒絕 2.119 ms | 不支援 0.286 ms | — | — |
| [`qubit-reuse-random-clifford-t-0001`](cases/qubit-reuse-random-clifford-t-0001/program.qasm) | 所有讀出字串都落在原始電路的可達集合 | 通過 14.053 ms | 已證明 0.013 ms | — | — |
| [`qubit-reuse-random-clifford-t-0002`](cases/qubit-reuse-random-clifford-t-0002/program.qasm) | 所有讀出字串都落在原始電路的可達集合 | 通過 15.587 ms | 已證明 0.033 ms | — | — |
| [`qubit-reuse-random-clifford-t-0003`](cases/qubit-reuse-random-clifford-t-0003/program.qasm) | 所有讀出字串都落在原始電路的可達集合 | 通過 14.918 ms | 已證明 0.060 ms | — | — |
| [`qubit-reuse-random-clifford-t-0004`](cases/qubit-reuse-random-clifford-t-0004/program.qasm) | 所有讀出字串都落在原始電路的可達集合 | 通過 67.242 ms | 已證明 1.833 ms | — | — |
| [`qubit-reuse-random-clifford-t-0005`](cases/qubit-reuse-random-clifford-t-0005/program.qasm) | 所有讀出字串都落在原始電路的可達集合 | 通過 46.770 ms | 已證明 40.052 ms | — | — |
| [`qubit-reuse-random-clifford-t-0006`](cases/qubit-reuse-random-clifford-t-0006/program.qasm) | 所有讀出字串都落在原始電路的可達集合 | 通過 25.716 ms | 已證明 0.189 ms | — | — |
| [`qubit-reuse-random-clifford-t-0007`](cases/qubit-reuse-random-clifford-t-0007/program.qasm) | 所有讀出字串都落在原始電路的可達集合 | 通過 43.823 ms | 已證明 0.479 ms | — | — |
| [`qubit-reuse-random-clifford-t-0008`](cases/qubit-reuse-random-clifford-t-0008/program.qasm) | 所有讀出字串都落在原始電路的可達集合 | 通過 53.172 ms | 已證明 4.976 ms | — | — |
| [`qubit-reuse-random-clifford-t-0009`](cases/qubit-reuse-random-clifford-t-0009/program.qasm) | 所有讀出字串都落在原始電路的可達集合 | 通過 86.401 ms | 已證明 103.177 ms | — | — |
| [`qubit-reuse-random-clifford-t-0010`](cases/qubit-reuse-random-clifford-t-0010/program.qasm) | 所有讀出字串都落在原始電路的可達集合 | 通過 345.896 ms | 已證明 182.833 ms | — | — |
| [`remote-cnot-gate-teleportation`](cases/remote-cnot-gate-teleportation/program.qasm) | 遠端 CNOT 正確作用於兩個輸入及其 reference | 通過 4.956 ms | 已證明 0.315 ms | — | — |
| [`remote-cnot-wrong-backward-parity`](cases/remote-cnot-wrong-backward-parity/program.qasm) | 遠端 CNOT 正確作用於兩個輸入及其 reference | 拒絕 4.269 ms | 未證明 0.382 ms | — | — |
| [`repetition-qec-logical-phase-bug`](cases/repetition-qec-logical-phase-bug/program.qasm) | 修正指定的 data[0] bit flip 並保留編碼態及邏輯相位 | 拒絕 68.226 ms | 未證明 0.092 ms | — | — |
| [`repetition-qec-single-bit-flip`](cases/repetition-qec-single-bit-flip/program.qasm) | 修正指定的 data[0] bit flip 並保留編碼態及邏輯相位 | 通過 89.347 ms | 已證明 0.061 ms | — | — |
| [`teleportation-chain-missing-deep-phase`](cases/teleportation-chain-missing-deep-phase/program.qasm) | 10-hop teleportation 保留量子態及 reference | 拒絕 287.448 ms | 記憶體上限 8.188 s | — | — |
| [`teleportation-chain-pauli-frame`](cases/teleportation-chain-pauli-frame/program.qasm) | 10-hop teleportation 保留量子態及 reference | 通過 283.366 ms | 記憶體上限 6.845 s | — | — |
| [`teleportation-identity`](cases/teleportation-identity/program.qasm) | 將輸入態傳給 Bob，保留與 reference 的相干性 | 通過 2.279 ms | 已證明 0.177 ms | — | — |
| [`teleportation-missing-phase-correction`](cases/teleportation-missing-phase-correction/program.qasm) | 將輸入態傳給 Bob，保留與 reference 的相干性 | 拒絕 2.056 ms | 未證明 0.154 ms | — | — |
| [`teleportation-qubit-reuse`](cases/teleportation-qubit-reuse/program.qasm) | 傳送輸入並在重用的兩條線上建立新 Bell pair | 通過 146.307 ms | 已證明 0.393 ms | — | — |
| [`teleportation-reuse-overwritten-history`](cases/teleportation-reuse-overwritten-history/program.qasm) | 傳送輸入並在重用的兩條線上建立新 Bell pair | 拒絕 78.532 ms | 未證明 0.477 ms | — | — |
| [`teleportation-z-pauli-frame`](cases/teleportation-z-pauli-frame/program.qasm) | Pauli frame 的 Z 讀出落在輸入所允許的支撐集 | 通過 85.908 ms | 已證明 0.102 ms | — | — |

## 本地正式案例

| 案例 | 性質 | AutoQ | HQbricks | HQbricks 有提示 | IRENE |
|---|---|---:|---:|---:|---:|
| [`CTRL-READOUT/flip-before-readout`](../CTRL-READOUT/flip-before-readout/program.qasm) | 測量後的兩個基底分支各自得到正確的讀出結果 | 通過 18.978 ms | 已證明 0.014 ms | — | 等價 0.394 ms |
| [`CTRL-READOUT/original`](../CTRL-READOUT/original/program.qasm) | 測量後的兩個基底分支各自得到正確的讀出結果 | 通過 19.437 ms | 已證明 0.012 ms | — | 等價 0.384 ms |
| [`CTRL-UNITARY/good`](../CTRL-UNITARY/good/program.qasm) | 從全零輸入準備 GHZ-4，保留相對相位 | 通過 0.205 ms | 已證明 0.005 ms | — | 等價 0.222 ms |
| [`CTRL-UNITARY/relative-Z`](../CTRL-UNITARY/relative-Z/program.qasm) | 從全零輸入準備 GHZ-4，保留相對相位 | 拒絕 0.224 ms | 未證明 0.012 ms | — | 不等價 19.696 ms |
| [`LF-BOOL/k1-good`](../LF-BOOL/k1-good/program.qasm) | 布林乘積項的 XOR 回饋清除量子標記 | 通過 0.321 ms | 已證明 0.023 ms | — | 等價 0.436 ms |
| [`LF-BOOL/k1-omit-term`](../LF-BOOL/k1-omit-term/program.qasm) | 布林乘積項的 XOR 回饋清除量子標記 | 拒絕 0.308 ms | 未證明 0.026 ms | — | 不等價 14.258 ms |
| [`LF-BOOL/k2-good`](../LF-BOOL/k2-good/program.qasm) | 布林乘積項的 XOR 回饋清除量子標記 | 通過 0.951 ms | 已證明 0.041 ms | — | 等價 1.180 ms |
| [`LF-BOOL/k2-omit-term`](../LF-BOOL/k2-omit-term/program.qasm) | 布林乘積項的 XOR 回饋清除量子標記 | 拒絕 0.955 ms | 未證明 0.073 ms | — | 不等價 14.242 ms |
| [`LF-FLAG/after-b-IZ`](../LF-FLAG/after-b-IZ/program.qasm) | 指定 Pauli 故障後恢復編碼態，清空輔助位元及錯誤標記 | 通過 26.056 ms | 不支援 649.608 ms | — | 等價 140.014 ms |
| [`LF-FLAG/after-b-XZ`](../LF-FLAG/after-b-XZ/program.qasm) | 指定 Pauli 故障後恢復編碼態，清空輔助位元及錯誤標記 | 通過 25.597 ms | 不支援 927.343 ms | — | 等價 141.983 ms |
| [`LF-FLAG/after-b-YZ`](../LF-FLAG/after-b-YZ/program.qasm) | 指定 Pauli 故障後恢復編碼態，清空輔助位元及錯誤標記 | 通過 26.587 ms | 不支援 910.510 ms | — | 等價 131.187 ms |
| [`LF-FLAG/after-b-ZZ`](../LF-FLAG/after-b-ZZ/program.qasm) | 指定 Pauli 故障後恢復編碼態，清空輔助位元及錯誤標記 | 通過 25.421 ms | 不支援 655.441 ms | — | 等價 131.162 ms |
| [`LF-FLAG/after-c-IZ`](../LF-FLAG/after-c-IZ/program.qasm) | 指定 Pauli 故障後恢復編碼態，清空輔助位元及錯誤標記 | 通過 25.278 ms | 不支援 692.880 ms | — | 等價 101.331 ms |
| [`LF-FLAG/after-c-XZ`](../LF-FLAG/after-c-XZ/program.qasm) | 指定 Pauli 故障後恢復編碼態，清空輔助位元及錯誤標記 | 通過 26.272 ms | 不支援 761.010 ms | — | 等價 123.062 ms |
| [`LF-FLAG/after-c-YZ`](../LF-FLAG/after-c-YZ/program.qasm) | 指定 Pauli 故障後恢復編碼態，清空輔助位元及錯誤標記 | 通過 25.564 ms | 不支援 753.118 ms | — | 等價 117.410 ms |
| [`LF-FLAG/after-c-ZZ`](../LF-FLAG/after-c-ZZ/program.qasm) | 指定 Pauli 故障後恢復編碼態，清空輔助位元及錯誤標記 | 通過 25.940 ms | 不支援 655.746 ms | — | 等價 124.019 ms |
| [`LF-FLAG/no-fault`](../LF-FLAG/no-fault/program.qasm) | 指定 Pauli 故障後恢復編碼態，清空輔助位元及錯誤標記 | 通過 23.039 ms | 已證明 1.442 ms | — | 等價 5.859 ms |
| [`LF-FLAG/omit-hook-recovery`](../LF-FLAG/omit-hook-recovery/program.qasm) | 指定 Pauli 故障後恢復編碼態，清空輔助位元及錯誤標記 | 拒絕 27.194 ms | 逾時 60.007 s | — | 不等價 2.101 ms |
| [`LF-GHZ/n4-good`](../LF-GHZ/n4-good/program.qasm) | 量測相鄰 Bell pair 的 parity 後，以 prefix XOR 修正為 GHZ | 通過 0.335 ms | 未證明 0.033 ms | 已證明 0.012 ms | 等價 6.671 ms |
| [`LF-GHZ/n4-omit-X`](../LF-GHZ/n4-omit-X/program.qasm) | 量測相鄰 Bell pair 的 parity 後，以 prefix XOR 修正為 GHZ | 拒絕 0.354 ms | 未證明 0.027 ms | 未證明 0.007 ms | 不等價 0.288 ms |
| [`LF-GHZ/n6-good`](../LF-GHZ/n6-good/program.qasm) | 量測相鄰 Bell pair 的 parity 後，以 prefix XOR 修正為 GHZ | 通過 0.706 ms | 已證明 0.059 ms | 未證明 0.023 ms | 等價 0.555 ms |
| [`LF-GHZ/n6-omit-X`](../LF-GHZ/n6-omit-X/program.qasm) | 量測相鄰 Bell pair 的 parity 後，以 prefix XOR 修正為 GHZ | 拒絕 0.746 ms | 未證明 0.065 ms | 未證明 0.018 ms | 不等價 0.449 ms |
| [`LF-GHZ/n8-good`](../LF-GHZ/n8-good/program.qasm) | 量測相鄰 Bell pair 的 parity 後，以 prefix XOR 修正為 GHZ | 通過 1.379 ms | 未證明 0.204 ms | 未證明 0.034 ms | 等價 0.965 ms |
| [`LF-GHZ/n8-omit-X`](../LF-GHZ/n8-omit-X/program.qasm) | 量測相鄰 Bell pair 的 parity 後，以 prefix XOR 修正為 GHZ | 拒絕 1.501 ms | 未證明 0.185 ms | 未證明 0.029 ms | 不等價 16.249 ms |
| [`LF-INJECT/good`](../LF-INJECT/good/program.qasm) | 在 Bell pair 上實現 T，清空 magic ancilla | 通過 0.239 ms | 不支援 0.020 ms | — | 等價 6.389 ms |
| [`LF-INJECT/omit-S`](../LF-INJECT/omit-S/program.qasm) | 在 Bell pair 上實現 T，清空 magic ancilla | 拒絕 0.260 ms | 不支援 0.018 ms | — | 不等價 14.051 ms |
| [`LF-LRCX/good`](../LF-LRCX/good/program.qasm) | 保留 reference 的遠端 CNOT，清空輔助 qubits | 通過 2.440 ms | 已證明 0.388 ms | — | 等價 2.453 ms |
| [`LF-LRCX/omit-phase-parity`](../LF-LRCX/omit-phase-parity/program.qasm) | 保留 reference 的遠端 CNOT，清空輔助 qubits | 拒絕 2.565 ms | 未證明 0.344 ms | — | 不等價 16.609 ms |
| [`LF-MBQC/constant-angle-sign`](../LF-MBQC/constant-angle-sign/program.qasm) | 自適應量測回饋在 Bell pair 上實現 H T H | 拒絕 0.841 ms | 不支援 0.060 ms | — | 不等價 25.396 ms |
| [`LF-MBQC/good`](../LF-MBQC/good/program.qasm) | 自適應量測回饋在 Bell pair 上實現 H T H | 通過 0.872 ms | 已證明 0.056 ms | — | 等價 9.814 ms |
| [`LF-QFT/n2-omit-feedback`](../LF-QFT/n2-omit-feedback/program.qasm) | 指定 Fourier 輸入的半古典 inverse QFT 讀值正確 | 拒絕 16.943 ms | 不支援 0.025 ms | — | 不等價 14.299 ms |
| [`LF-QFT/n2-support`](../LF-QFT/n2-support/program.qasm) | 指定 Fourier 輸入的半古典 inverse QFT 讀值正確 | 通過 16.010 ms | 已證明 0.022 ms | — | 等價 0.385 ms |
| [`LF-QFT/n3-omit-Tdg-feedback`](../LF-QFT/n3-omit-Tdg-feedback/program.qasm) | 指定 Fourier 輸入的半古典 inverse QFT 讀值正確 | 拒絕 17.161 ms | 不支援 0.037 ms | — | 不等價 14.186 ms |
| [`LF-QFT/n3-support`](../LF-QFT/n3-support/program.qasm) | 指定 Fourier 輸入的半古典 inverse QFT 讀值正確 | 通過 17.149 ms | 已證明 0.032 ms | — | 等價 0.571 ms |
| [`LF-REP/n3-good`](../LF-REP/n3-good/program.qasm) | 允許的翻轉樣式全部恢復為原編碼 Bell 態，syndrome ancilla 歸零 | 通過 15.049 ms | 已證明 0.110 ms | — | 等價 8.529 ms |
| [`LF-REP/n3-threshold-plus-one`](../LF-REP/n3-threshold-plus-one/program.qasm) | 允許的翻轉樣式全部恢復為原編碼 Bell 態，syndrome ancilla 歸零 | 拒絕 16.103 ms | 未證明 0.183 ms | — | 不等價 17.249 ms |
| [`LF-REP/n5-good`](../LF-REP/n5-good/program.qasm) | 允許的翻轉樣式全部恢復為原編碼 Bell 態，syndrome ancilla 歸零 | 通過 28.457 ms | 已證明 1.517 ms | — | 等價 12.025 ms |
| [`LF-REP/n5-threshold-plus-one`](../LF-REP/n5-threshold-plus-one/program.qasm) | 允許的翻轉樣式全部恢復為原編碼 Bell 態，syndrome ancilla 歸零 | 拒絕 28.330 ms | 未證明 3.995 ms | — | 不等價 37.862 ms |
| [`LF-SWAP/forget-first-X-byproduct`](../LF-SWAP/forget-first-X-byproduct/program.qasm) | 兩段 teleportation 的 Pauli 回饋保留 Bell pair | 拒絕 2.048 ms | 未證明 0.198 ms | — | 不等價 30.734 ms |
| [`LF-SWAP/good`](../LF-SWAP/good/program.qasm) | 兩段 teleportation 的 Pauli 回饋保留 Bell pair | 通過 1.986 ms | 已證明 0.187 ms | — | 等價 2.281 ms |
| [`LF-W/native-rotation-probe`](../LF-W/native-rotation-probe/program.qasm) | 診斷非 dyadic Ry 角度是否支援 | 診斷 8.592 ms | 不支援 | — | 不支援 |
| [`LF-W/omit-CZ`](../LF-W/omit-CZ/program.qasm) | 依 parity 標記保留 3:1 加權態的偶或奇子空間投影，清空 GHZ 控制 | 拒絕 22.726 ms | 逾時 60.039 s | — | 未判定 28.975 s |
| [`LF-W/replace-odd-state-with-W`](../LF-W/replace-odd-state-with-W/program.qasm) | 偶分支為加權偶投影，奇分支為等幅 W 態 | 拒絕 16.414 ms | 逾時 60.079 s | — | 逾時 60.008 s |
| [`LF-W/seeded-parity`](../LF-W/seeded-parity/program.qasm) | 依 parity 標記保留 3:1 加權態的偶或奇子空間投影，清空 GHZ 控制 | 通過 32.253 ms | 逾時 60.050 s | — | 未判定 31.945 s |

## 緊湊 LF-REP

| 案例 | 性質 | AutoQ | HQbricks | HQbricks 有提示 | IRENE |
|---|---|---:|---:|---:|---:|
| [`LF-REP/factored-n11-good`](../LF-REP/factored-n11-good/program.qasm) | 允許的翻轉樣式全部恢復為原編碼 Bell 態，syndrome ancilla 歸零 | 通過 1.783 s | 已證明 14.741 s | — | 等價 1.239 s |
| [`LF-REP/factored-n13-good`](../LF-REP/factored-n13-good/program.qasm) | 允許的翻轉樣式全部恢復為原編碼 Bell 態，syndrome ancilla 歸零 | 通過 10.017 s | 逾時 60.002 s | — | 等價 9.148 s |
| [`LF-REP/factored-n13-threshold-plus-one`](../LF-REP/factored-n13-threshold-plus-one/program.qasm) | 允許的翻轉樣式全部恢復為原編碼 Bell 態，syndrome ancilla 歸零 | 拒絕 10.051 s | 逾時 60.005 s | — | 未判定 9.559 s |
| [`LF-REP/factored-n3-good`](../LF-REP/factored-n3-good/program.qasm) | 允許的翻轉樣式全部恢復為原編碼 Bell 態，syndrome ancilla 歸零 | 通過 14.951 ms | 已證明 0.109 ms | — | 等價 6.478 ms |
| [`LF-REP/factored-n3-threshold-plus-one`](../LF-REP/factored-n3-threshold-plus-one/program.qasm) | 允許的翻轉樣式全部恢復為原編碼 Bell 態，syndrome ancilla 歸零 | 拒絕 15.618 ms | 未證明 0.194 ms | — | 不等價 17.231 ms |
| [`LF-REP/factored-n5-good`](../LF-REP/factored-n5-good/program.qasm) | 允許的翻轉樣式全部恢復為原編碼 Bell 態，syndrome ancilla 歸零 | 通過 21.356 ms | 已證明 1.543 ms | — | 等價 12.024 ms |
| [`LF-REP/factored-n5-threshold-plus-one`](../LF-REP/factored-n5-threshold-plus-one/program.qasm) | 允許的翻轉樣式全部恢復為原編碼 Bell 態，syndrome ancilla 歸零 | 拒絕 22.338 ms | 未證明 3.994 ms | — | 不等價 36.112 ms |
| [`LF-REP/factored-n7-good`](../LF-REP/factored-n7-good/program.qasm) | 允許的翻轉樣式全部恢復為原編碼 Bell 態，syndrome ancilla 歸零 | 通過 62.404 ms | 已證明 25.302 ms | — | 等價 32.762 ms |
| [`LF-REP/factored-n7-threshold-plus-one`](../LF-REP/factored-n7-threshold-plus-one/program.qasm) | 允許的翻轉樣式全部恢復為原編碼 Bell 態，syndrome ancilla 歸零 | 拒絕 64.866 ms | 未證明 78.958 ms | — | 不等價 417.810 ms |
| [`LF-REP/factored-n9-good`](../LF-REP/factored-n9-good/program.qasm) | 允許的翻轉樣式全部恢復為原編碼 Bell 態，syndrome ancilla 歸零 | 通過 305.507 ms | 已證明 774.664 ms | — | 等價 189.017 ms |
| [`LF-REP/factored-n9-threshold-plus-one`](../LF-REP/factored-n9-threshold-plus-one/program.qasm) | 允許的翻轉樣式全部恢復為原編碼 Bell 態，syndrome ancilla 歸零 | 拒絕 313.249 ms | 未證明 1.789 s | — | 未判定 205.713 ms |

## 規模測試

| 案例 | 性質 | AutoQ | HQbricks | HQbricks 有提示 | IRENE |
|---|---|---:|---:|---:|---:|
| [`LF-GHZ/scale-n12`](../LF-GHZ/scale-n12/program.qasm) | 量測相鄰 Bell pair 的 parity 後，以 prefix XOR 修正為 GHZ | 通過 7.209 ms | 未證明 1.894 ms | 已證明 0.061 ms | 等價 8.391 ms |
| [`LF-GHZ/scale-n16`](../LF-GHZ/scale-n16/program.qasm) | 量測相鄰 Bell pair 的 parity 後，以 prefix XOR 修正為 GHZ | 通過 33.895 ms | 未證明 13.535 ms | 已證明 0.087 ms | 等價 8.526 ms |
| [`LF-GHZ/scale-n20`](../LF-GHZ/scale-n20/program.qasm) | 量測相鄰 Bell pair 的 parity 後，以 prefix XOR 修正為 GHZ | 通過 166.502 ms | 未證明 110.604 ms | 已證明 0.131 ms | 等價 6.521 ms |
| [`LF-GHZ/scale-n24`](../LF-GHZ/scale-n24/program.qasm) | 量測相鄰 Bell pair 的 parity 後，以 prefix XOR 修正為 GHZ | 通過 821.058 ms | 未證明 1.310 s | 已證明 0.197 ms | 等價 9.271 ms |
| [`LF-GHZ/scale-n26`](../LF-GHZ/scale-n26/program.qasm) | 量測相鄰 Bell pair 的 parity 後，以 prefix XOR 修正為 GHZ | 通過 1.838 s | 已證明 820.143 ms | 已證明 0.232 ms | 等價 9.481 ms |
| [`LF-GHZ/scale-n28`](../LF-GHZ/scale-n28/program.qasm) | 量測相鄰 Bell pair 的 parity 後，以 prefix XOR 修正為 GHZ | 通過 4.360 s | 未證明 18.455 s | 已證明 0.272 ms | 等價 9.709 ms |
| [`LF-GHZ/scale-n8`](../LF-GHZ/scale-n8/program.qasm) | 量測相鄰 Bell pair 的 parity 後，以 prefix XOR 修正為 GHZ | 通過 1.565 ms | 未證明 0.180 ms | 已證明 0.029 ms | 等價 8.210 ms |
| [`LF-REP/scale-n5`](../LF-REP/scale-n5/program.qasm) | 允許的翻轉樣式全部恢復為原編碼 Bell 態，syndrome ancilla 歸零 | 通過 20.526 ms | 已證明 0.447 ms | — | 等價 14.610 ms |
| [`LF-REP/scale-n7`](../LF-REP/scale-n7/program.qasm) | 允許的翻轉樣式全部恢復為原編碼 Bell 態，syndrome ancilla 歸零 | 通過 61.055 ms | 已證明 5.123 ms | — | 等價 255.121 ms |
| [`LF-REP/scale-n9`](../LF-REP/scale-n9/program.qasm) | 允許的翻轉樣式全部恢復為原編碼 Bell 態，syndrome ancilla 歸零 | 通過 302.384 ms | 已證明 91.555 ms | — | 未判定 28.157 ms |

## 操作與診斷範例

| 案例 | 性質 | AutoQ | HQbricks | HQbricks 有提示 | IRENE |
|---|---|---:|---:|---:|---:|
| [`Examples/classical-instructions`](../Examples/classical-instructions/program.qasm) | 古典更新、分支、量測寫回或 forget 的指定輸入輸出 | 通過 0.170 ms | 已證明 0.042 ms | — | 等價 1.297 ms |
| [`Examples/feedback-missing-outcome`](../Examples/feedback-missing-outcome/program.qasm) | 古典更新、分支、量測寫回或 forget 的指定輸入輸出 | 拒絕 0.146 ms | 未證明 0.024 ms | — | 不等價 12.905 ms |
| [`Examples/forget`](../Examples/forget/program.qasm) | 古典更新、分支、量測寫回或 forget 的指定輸入輸出 | 通過 0.067 ms | 已證明 0.025 ms | — | 等價 0.712 ms |
| [`Examples/forget-wrong-color`](../Examples/forget-wrong-color/program.qasm) | forget 後的量子 color sequence 必須與 post 匹配 | 拒絕 0.058 ms | 不支援 | — | 不支援 |
| [`Examples/if-else`](../Examples/if-else/program.qasm) | 古典更新、分支、量測寫回或 forget 的指定輸入輸出 | 通過 0.109 ms | 已證明 0.014 ms | — | 等價 0.426 ms |
| [`Examples/read-after-forget`](../Examples/read-after-forget/program.qasm) | 診斷 forget 後讀取已刪除的古典位元 | 診斷 8.358 ms | 不支援 | — | 不支援 |
| [`Examples/xor`](../Examples/xor/program.qasm) | 古典更新、分支、量測寫回或 forget 的指定輸入輸出 | 通過 0.131 ms | 已證明 0.029 ms | — | 等價 1.002 ms |
| [`LF-GHZ/n8-xor-forget`](../LF-GHZ/n8-xor-forget/program.qasm) | 量測相鄰 Bell pair 的 parity 後，以 prefix XOR 修正為 GHZ | 通過 1.395 ms | 未證明 0.183 ms | 未證明 0.035 ms | 等價 0.970 ms |
| [`LF-REP/n3-classical-decoder`](../LF-REP/n3-classical-decoder/program.qasm) | 允許的翻轉樣式全部恢復為原編碼 Bell 態，syndrome ancilla 歸零 | 通過 0.248 ms | 已證明 0.087 ms | — | 等價 8.506 ms |
| [`LF-REP/n3-nested-feedback`](../LF-REP/n3-nested-feedback/program.qasm) | 允許的翻轉樣式全部恢復為原編碼 Bell 態，syndrome ancilla 歸零 | 通過 14.677 ms | 已證明 0.048 ms | — | 等價 1.311 ms |

## AutoQ 的時間分布

以 execution、graph preparation 和 inclusion 三段的總時間為分母。量子閘和量測是 execution 的子項。剩餘時間包含古典控制、reduction、圖準備和統計開銷。

| 案例 | 總時間 | 量子閘 | 量測 | 執行合計 | Inclusion |
|---|---:|---:|---:|---:|---:|
| LF-GHZ/n8-good | 1.379 ms | 47.87% | 34.25% | 95.16% | 2.97% |
| LF-GHZ/scale-n28 | 4359.547 ms | 41.25% | 38.98% | 99.995% | 0.003% |
| LF-REP/factored-n3-good | 14.951 ms | 2.36% | 1.95% | 5.84% | 93.83% |
| LF-REP/factored-n5-good | 21.356 ms | 12.28% | 14.30% | 32.46% | 66.86% |
| LF-REP/factored-n7-good | 62.404 ms | 27.29% | 35.38% | 72.98% | 26.16% |
| LF-REP/factored-n9-good | 305.507 ms | 36.08% | 43.37% | 91.38% | 7.93% |
| LF-REP/factored-n11-good | 1783.114 ms | 40.44% | 42.09% | 95.86% | 3.56% |
| LF-REP/factored-n13-good | 10017.425 ms | 43.73% | 40.52% | 97.62% | 1.97% |
