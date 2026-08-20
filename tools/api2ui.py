#!/usr/bin/env python3
"""API 포맷 워크플로(*_api.json)를 브라우저 UI가 읽는 포맷으로 변환한다.

위젯 순서·타입·control_after_generate 유무는 추측하지 않고 실행 중인 ComfyUI 의
/object_info 에서 그대로 가져온다. 프론트엔드 버전이 올라가도 이 스크립트를 다시
돌리면 맞는 형태가 나온다.

  ./tools/api2ui.py workflows/wan22_i2v_universal_api.json --title Wan22-I2V-Universal
"""

import argparse
import json
import os
import sys
import urllib.request
import uuid

# 링크로 연결되는 자료형이 아니라 노드 안에서 값을 직접 입력하는 타입들.
SCALAR_WIDGETS = {"INT", "FLOAT", "STRING", "BOOLEAN"}

# 프론트엔드는 이 이름의 INT 위젯에 control_after_generate 를 자동으로 붙인다.
# object_info 에 그렇게 선언돼 있지 않아도 widgets_values 는 칸을 하나 더 쓴다.
AUTO_CONTROL_NAMES = {"seed", "noise_seed"}


def object_info(master):
    with urllib.request.urlopen(master + "/object_info", timeout=60) as r:
        return json.loads(r.read().decode())


def widget_plan(spec):
    """노드 정의에서 (입력 순서, 위젯 여부, control 추가 여부)를 뽑는다."""
    plan = []
    for group in ("required", "optional"):
        for name, meta in (spec.get("input", {}).get(group) or {}).items():
            typ = meta[0]
            opts = meta[1] if len(meta) > 1 and isinstance(meta[1], dict) else {}
            # COMBO 는 선택지 리스트로 오기도 하고("euler", ...) 문자열 "COMBO" 에
            # options 를 따로 담아 오기도 한다. 후자를 놓치면 위젯이 통째로 빠진다.
            is_combo = isinstance(typ, list) or typ == "COMBO"
            is_widget = is_combo or typ in SCALAR_WIDGETS

            if isinstance(typ, list):
                default = typ[0] if typ else None
            elif typ == "COMBO":
                default = opts.get("default") or (opts.get("options") or [None])[0]
            else:
                default = opts.get("default")

            plan.append({
                "name": name,
                "type": "COMBO" if is_combo else typ,
                "widget": is_widget,
                "default": default,
                # 시드처럼 control_after_generate 가 붙은 위젯은 widgets_values 에
                # 값 다음 칸을 하나 더 먹는다.
                "control": bool(opts.get("control_after_generate")) or name in AUTO_CONTROL_NAMES,
                "image_upload": bool(opts.get("image_upload")),
            })
    return plan


def convert(api_wf, info):
    nodes, links = [], []
    link_id = 0
    # api 노드 id 는 문자열, UI 는 정수 id 를 쓴다.
    id_map = {nid: i + 1 for i, nid in enumerate(api_wf)}

    # 깊이(=입력 사슬 길이)로 열을 나눠 대충이라도 읽을 수 있게 배치한다.
    depth = {}

    def calc_depth(nid, seen=()):
        if nid in depth:
            return depth[nid]
        if nid in seen:
            return 0
        d = 0
        for v in api_wf[nid].get("inputs", {}).values():
            if isinstance(v, list) and len(v) == 2 and str(v[0]) in api_wf:
                d = max(d, calc_depth(str(v[0]), seen + (nid,)) + 1)
        depth[nid] = d
        return d

    for nid in api_wf:
        calc_depth(nid)

    col_count = {}
    for nid, node in api_wf.items():
        ctype = node["class_type"]
        spec = info.get(ctype)
        if spec is None:
            sys.exit(f"노드 정의를 못 찾음: {ctype} (ComfyUI 에 설치돼 있는지 확인)")
        plan = widget_plan(spec)
        api_inputs = node.get("inputs", {})

        d = depth[nid]
        row = col_count.get(d, 0)
        col_count[d] = row + 1

        ui_inputs, widgets_values = [], []
        for p in plan:
            val = api_inputs.get(p["name"])
            linked = isinstance(val, list) and len(val) == 2 and str(val[0]) in api_wf

            if p["widget"]:
                # API 워크플로가 생략한 optional 위젯(예: CreateVideo.bit_depth)은
                # 선언된 기본값으로 채운다. None 을 넣으면 UI 가 그대로 서버에 보내고
                # "Failed to convert an input value to a INT value" 로 실행이 죽는다.
                have = p["name"] in api_inputs and not linked
                widgets_values.append(val if have else p["default"])
                if p["control"]:
                    widgets_values.append("fixed")
                if p["image_upload"]:
                    widgets_values.append("image")

            # 위젯이든 소켓이든 슬롯은 항상 만든다. 일부만 빼면 widgets_values 와
            # inputs 의 순서가 어긋나 프론트엔드가 값을 엉뚱한 위젯에 붙인다.
            entry = {"name": p["name"], "type": p["type"], "link": None}
            if p["widget"]:
                entry["widget"] = {"name": p["name"]}
            ui_inputs.append(entry)

        # ByPassTypeTuple 을 쓰는 노드(ImageBatchDivider 등)는 출력 타입은 1개만
        # 보고하면서 이름은 10개를 준다. 개수는 둘 중 큰 쪽을 따르고, 타입이 모자라면
        # 마지막 타입을 재사용한다 — 이런 노드는 모든 출력이 같은 타입이다.
        out_types = list(spec.get("output") or [])
        out_names = list(spec.get("output_name") or out_types)
        count = max(len(out_types), len(out_names))
        outputs = []
        for i in range(count):
            t = out_types[i] if i < len(out_types) else (out_types[-1] if out_types else "*")
            outputs.append({
                "name": out_names[i] if i < len(out_names) else t,
                "type": t, "slot_index": i, "links": [],
            })

        nodes.append({
            "id": id_map[nid],
            "type": ctype,
            "pos": [100 + d * 380, 100 + row * 260],
            "size": [340, 26 + 24 * max(1, len(widgets_values))],
            "flags": {}, "order": d, "mode": 0,
            "inputs": ui_inputs, "outputs": outputs,
            "properties": {"Node name for S&R": ctype},
            "widgets_values": widgets_values,
            "title": node.get("_meta", {}).get("title"),
        })

    by_id = {n["id"]: n for n in nodes}

    # 링크: [link_id, from_node, from_slot, to_node, to_slot, type]
    for nid, node in api_wf.items():
        tgt = by_id[id_map[nid]]
        for name, val in (node.get("inputs") or {}).items():
            if not (isinstance(val, list) and len(val) == 2 and str(val[0]) in api_wf):
                continue
            src = by_id[id_map[str(val[0])]]
            slot = next((i for i, e in enumerate(tgt["inputs"]) if e["name"] == name), None)
            if slot is None:
                sys.exit(f"{node['class_type']} 의 입력 {name} 에 해당하는 슬롯이 없음")
            link_id += 1
            ltype = src["outputs"][val[1]]["type"]
            links.append([link_id, src["id"], val[1], tgt["id"], slot, ltype])
            tgt["inputs"][slot]["link"] = link_id
            src["outputs"][val[1]]["links"].append(link_id)

    for n in nodes:
        if n["title"] is None:
            del n["title"]

    return {
        "id": str(uuid.uuid4()), "revision": 0,
        "last_node_id": max(id_map.values()) if id_map else 0,
        "last_link_id": link_id,
        "nodes": nodes, "links": links, "groups": [],
        "config": {}, "extra": {}, "version": 0.4,
    }


def verify(api_wf, ui):
    """API 쪽 연결이 UI 쪽에 하나도 빠짐없이 옮겨졌는지 확인한다."""
    id_map = {nid: i + 1 for i, nid in enumerate(api_wf)}
    expected = set()
    for nid, node in api_wf.items():
        for name, val in (node.get("inputs") or {}).items():
            if isinstance(val, list) and len(val) == 2 and str(val[0]) in api_wf:
                expected.add((id_map[str(val[0])], val[1], id_map[nid], name))

    by_id = {n["id"]: n for n in ui["nodes"]}
    got = set()
    for lid, sn, ss, tn, ts, _t in ui["links"]:
        got.add((sn, ss, tn, by_id[tn]["inputs"][ts]["name"]))

    missing, extra = expected - got, got - expected
    if missing or extra:
        print(f"  연결 불일치 — 누락 {sorted(missing)} / 초과 {sorted(extra)}", file=sys.stderr)
        return False

    # widgets_values 에 None 이 남으면 UI 는 멀쩡히 열리지만 Queue 를 누르는 순간
    # 서버 검증에서 죽는다. 로드해 보기 전에 여기서 걸러낸다.
    holes = [f"{n.get('title') or n['type']}(id {n['id']})"
             for n in ui["nodes"] if any(v is None for v in n["widgets_values"])]
    if holes:
        print(f"  위젯 값이 비어 있음: {', '.join(holes)}", file=sys.stderr)
        return False

    print(f"  링크 {len(expected)}개 일치, 노드 {len(ui['nodes'])}개", file=sys.stderr)
    return True


def main():
    p = argparse.ArgumentParser(description="API 워크플로 → UI 워크플로 변환")
    p.add_argument("api_workflow")
    p.add_argument("--title", help="저장 파일명 (기본: 입력 파일명에서 _api 제거)")
    p.add_argument("--master", default=os.environ.get("COMFY_MASTER", "http://localhost:8188"))
    p.add_argument("-o", "--outdir", default=None,
                   help="출력 디렉토리 (기본: stdout 으로 JSON 출력)")
    args = p.parse_args()

    api_wf = json.load(open(args.api_workflow))
    info = object_info(args.master)
    ui = convert(api_wf, info)

    ok = verify(api_wf, ui)
    if not ok:
        sys.exit(1)

    if args.outdir is None:
        json.dump(ui, sys.stdout, ensure_ascii=False, indent=2)
        print()
        return

    name = args.title or os.path.basename(args.api_workflow).replace("_api.json", "")
    out = os.path.join(args.outdir, name + ".json")
    with open(out, "w") as f:
        json.dump(ui, f, ensure_ascii=False, indent=2)
    print(f"  저장: {out}", file=sys.stderr)


if __name__ == "__main__":
    main()
