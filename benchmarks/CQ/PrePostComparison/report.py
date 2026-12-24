"""Combine native run reports. Repeated runs supersede only the matching tool and case."""
import argparse
import csv
from os.path import relpath
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent
PROPERTIES = {
    "LF-BOOL": "布林乘積項的 XOR 回饋清除量子標記",
    "LF-FLAG": "指定 Pauli 故障後恢復編碼態，清空輔助位元及錯誤標記",
    "LF-GHZ": "量測相鄰 Bell pair 的 parity 後，以 prefix XOR 修正為 GHZ",
    "LF-INJECT": "在 Bell pair 上實現 T，清空 magic ancilla",
    "LF-LRCX": "保留 reference 的遠端 CNOT，清空輔助 qubits",
    "LF-MBQC": "自適應量測回饋在 Bell pair 上實現 H T H",
    "LF-QFT": "指定 Fourier 輸入的半古典 inverse QFT 讀值正確",
    "LF-REP": "允許的翻轉樣式全部恢復為原編碼 Bell 態，syndrome ancilla 歸零",
    "LF-SWAP": "兩段 teleportation 的 Pauli 回饋保留 Bell pair",
    "LF-W": "依 parity 標記保留 3:1 加權態的偶或奇子空間投影，清空 GHZ 控制",
    "CTRL-UNITARY": "從全零輸入準備 GHZ-4，保留相對相位",
    "CTRL-READOUT": "測量後的兩個基底分支各自得到正確的讀出結果",
    "Examples": "古典更新、分支、量測寫回或 forget 的指定輸入輸出",
}

def property_of(name):
    if "/" in name:
        family = name.split("/")[0]
        if name.endswith("replace-odd-state-with-W"):
            return "偶分支為加權偶投影，奇分支為等幅 W 態"
        if name.endswith("wrong-color"):
            return "forget 後的量子 color sequence 必須與 post 匹配"
        if name.endswith("read-after-forget"):
            return "診斷 forget 後讀取已刪除的古典位元"
        if name.endswith("native-rotation-probe"):
            return "診斷非 dyadic Ry 角度是否支援"
        return PROPERTIES[family]
    for prefix, prop in [
        ("teleportation-z-", "Pauli frame 的 Z 讀出落在輸入所允許的支撐集"),
        ("teleportation-chain-", "10-hop teleportation 保留量子態及 reference"),
        ("teleportation-qubit-", "傳送輸入並在重用的兩條線上建立新 Bell pair"),
        ("teleportation-reuse-", "傳送輸入並在重用的兩條線上建立新 Bell pair"),
        ("teleportation-", "將輸入態傳給 Bob，保留與 reference 的相干性"),
        ("remote-cnot-", "遠端 CNOT 正確作用於兩個輸入及其 reference"),
        ("repetition-qec-", "修正指定的 data[0] bit flip 並保留編碼態及邏輯相位"),
        ("logical-t-", "在三位元 repetition code 上實現邏輯 T"),
        ("magic-ty-", "實現 Ry(π/4) 並保留 reference 相干性"),
        ("dynamic-ghz8-", "七個 parity 量測與 prefix correction 產生 GHZ-8"),
        ("hqbricks-exact-qpe-", "所有基底 eigenstate 的精確 phase bits 必須等於輸入標籤"),
        ("hqbricks-teleportation-", "平行 teleportation 保留整個輸入 register 與 reference"),
        ("qubit-reuse-", "所有讀出字串都落在原始電路的可達集合"),
        ("caqr-", "所有讀出字串都落在原始電路的可達集合"),
    ]:
        if name.startswith(prefix):
            return prop
    raise ValueError(name)

def load(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))

def merge(paths):
    records = {}
    for path in paths:
        for data in load(path):
            name = data["case"]
            row = records.setdefault(name,dict(case=name,group=data["group"],expected=data["expected"],
                                                property=property_of(name)))
            if row["expected"] != data["expected"]:
                raise ValueError(name)
            for tool in ("autoq", "hq", "irene"):
                if data.get(tool+"_status"):
                    for key in list(row):
                        if key.startswith(tool+"_"):
                            del row[key]
            row.update({k:v for k,v in data.items() if v and k not in ("case","group","expected")})
    return records

def guided(rows,path):
    for row in load(path):
        for key in ("status","ms","wall_ms","runs"):
            rows[row["case"]]["hq_guided_"+key] = row["hq_"+key]

def write(path,rows):
    fields = list(dict.fromkeys(k for row in rows.values() for k in row))
    with path.open("w",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows[k] for k in sorted(rows))

def format_result(row, tool):
    status = row.get(tool+"_status","")
    if not status:
        return "—"
    label = {"OK":"通過", "failed":"拒絕", "error":"診斷", "eq":"等價", "neq":"不等價",
             "no-proof":"未證明", "proved":"已證明", "memory_limit":"記憶體上限",
             "timeout":"逾時", "unsupported":"不支援", "unknown":"未判定"}[status]
    ms = row.get(tool+"_ms") or row.get(tool+"_wall_ms")
    if not ms:
        return label
    value = float(ms)
    return label + (f" {value/1000:.3f} s" if value>=1000 else f" {value:.3f} ms")


def report(paper,local,output):
    method = relpath(ROOT/"README.md", output)
    lines = ["# 原生 CQ 驗證逐案結果", "",
             "每個欄位列出判定和工具內部時間。逾時、記憶體上限及診斷列出 wall time。"
             "HQbricks 的未證明包含負例與未能化簡的正例。帶提示的結果另列。"
             "完整時間、狀態、原因、記憶體與 states/transitions 在 CSV。", "",
             f"[實驗方法]({method}) · [論文案例](paper-results.csv) · [本地案例](family-results.csv)", ""]
    for title,rows,group in [("論文案例",paper,"paper"),("本地正式案例",local,"suite"),
                             ("緊湊 LF-REP",local,"factored"),("規模測試",local,"scaling"),
                             ("操作與診斷範例",local,"examples")]:
        lines += ["## "+title, "", "| 案例 | 性質 | AutoQ | HQbricks | HQbricks 有提示 | IRENE |",
                  "|---|---|---:|---:|---:|---:|"]
        for name,row in sorted(rows.items()):
            if row["group"]==group:
                case = relpath((ROOT/"cases" if group=="paper" else ROOT.parent)/name, output)
                values = [f"[`{name}`]({case}/program.qasm)",row["property"]]
                values.extend(format_result(row,t) for t in ("autoq","hq","hq_guided","irene"))
                lines.append("| "+" | ".join(values)+" |")
        lines.append("")
    lines += ["## AutoQ 的時間分布", "", "以 execution、graph preparation 和 inclusion 三段的總時間為分母。"
              "量子閘和量測是 execution 的子項。剩餘時間包含古典控制、reduction、圖準備和統計開銷。", "",
              "| 案例 | 總時間 | 量子閘 | 量測 | 執行合計 | Inclusion |",
              "|---|---:|---:|---:|---:|---:|"]
    for name in ["LF-GHZ/n8-good","LF-GHZ/scale-n28"]+[f"LF-REP/factored-n{n}-good" for n in (3,5,7,9,11,13)]:
        row=local[name]
        if "autoq_ms" not in row:
            continue
        values=[name,f"{float(row['autoq_ms']):.3f} ms"]
        for key in ("gates","measurement","execution","inclusion"):
            pct = float(row["autoq_"+key+"_pct"])
            values.append(f"{pct:.3f}%" if pct < 0.01 or pct > 99.99 else f"{pct:.2f}%")
        lines.append("| "+" | ".join(values)+" |")
    (output/"RESULTS.md").write_text("\n".join(lines)+"\n")


def main(folder, output):
    def reports(*names):
        return [folder/(name+".csv") for name in names]
    if (folder/"paper.csv").exists():
        paper = merge(reports("paper"))
        local = merge(reports("families"))
        guided(local,folder/"guided.csv")
    else:
        paper = merge(reports("autoq","hq","parallel"))
        local = merge(reports("local-autoq","local-irene3","local-hq3","local-irene4","local-extra6",
                              "w-irene","w-extra","w-hq"))
        guided(local,folder/"local-guided.csv")
    guided(paper,folder/"paper-guided.csv")
    assert set(local)==set(json.loads((ROOT.parent/"cases.json").read_text()))
    assert set(paper)=={p.name for p in (ROOT/"cases").iterdir()}
    for rows in (paper, local):
        for name,row in rows.items():
            if row["autoq_status"] not in ("timeout", "memory_limit"):
                assert row["autoq_status"]==row["expected"], name
            if row.get("irene_status") in ("eq","neq"):
                assert row["irene_status"]==("eq" if row["expected"]=="OK" else "neq"),name
            if row["hq_status"]=="proved":
                assert row["expected"]=="OK", name
    output.mkdir(parents=True, exist_ok=True)
    write(output/"paper-results.csv",paper)
    write(output/"family-results.csv",local)
    report(paper,local,output)

if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs",type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    main(args.runs, args.output or args.runs)
