import json
from pathlib import Path
import pandas as pd
import streamlit as st

from core.rules import evaluate_project, criterion_scores
from core.assistant import answer_question, compare_alternatives
from core.generator import generate_plan, fig_to_png_bytes
from core.evidence import evidence_markdown
from core.optimizer import optimize_courtyard, draw_candidate, fig_to_png_bytes as optimizer_png

BASE = Path(__file__).parent
DATA = BASE / "data"

st.set_page_config(page_title="ArchiReview Copilot v9", page_icon="🏛️", layout="wide")
st.title("🏛️ ArchiReview Copilot v9")
st.caption("Adjacency-driven schematic floor plans • bounded proportions • circulation routes • explainable comparison")

def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def defaults():
    return {k:load_json(DATA/f"alternative_{k}.json") for k in ["A","B","C"]}

if "alternatives" not in st.session_state:
    st.session_state.alternatives = defaults()

with st.sidebar:
    st.header("Generator")
    if st.button("Reset A/B/C demo", use_container_width=True):
        st.session_state.alternatives = defaults()
        st.rerun()
    st.caption(
        "Room order is influenced by required-adjacency weights. "
        "Room aspect ratios are bounded to avoid extremely narrow spaces."
    )

alts = st.session_state.alternatives
results = {k:evaluate_project(v) for k,v in alts.items()}
criteria = {k:criterion_scores(results[k]) for k in alts}

# Generate once so metrics are shared across tabs
generated = {k:generate_plan(v) for k,v in alts.items()}
figures = {k:generated[k][0] for k in generated}
route_metrics = {k:generated[k][1] for k in generated}

compare_tab, plan_tab, optimizer_tab, evidence_tab, a_tab, b_tab, c_tab, ai_tab = st.tabs(
    ["⚖️ Compare A/B/C","📐 Generated Plans","🧠 Optimizer","📚 Evidence Logic","Alternative A","Alternative B","Alternative C","AI Copilot"]
)

with compare_tab:
    st.subheader("Designer-defined priorities")
    c1,c2,c3,c4 = st.columns(4)
    weights = {
        "Functional":c1.slider("Functional",0,10,8),
        "Daylight":c2.slider("Daylight",0,10,6),
        "Area":c3.slider("Area",0,10,5),
        "Circulation":c4.slider("Circulation",0,10,7),
    }
    total_w = sum(weights.values()) or 1
    weighted = {}
    for label in alts:
        weighted[label] = round(
            sum(criteria[label][c]*w for c,w in weights.items())/total_w,
            1,
        )

    rows=[]
    for label in ["A","B","C"]:
        rm=route_metrics[label]
        rows.append({
            "Alternative":label,
            "Layout":alts[label].get("layout_type",""),
            "Rule score":results[label]["score"],
            "Weighted score":weighted[label],
            "Functional":criteria[label]["Functional"],
            "Daylight":criteria[label]["Daylight"],
            "Area":criteria[label]["Area"],
            "Circulation":criteria[label]["Circulation"],
            "Resident path m":round(rm["resident_path_m"],1) if rm.get("resident_path_m") is not None else None,
            "Staff path m":round(rm["staff_path_m"],1) if rm.get("staff_path_m") is not None else None,
            "Issues":results[label]["failed"],
        })
    df=pd.DataFrame(rows).set_index("Alternative")
    st.dataframe(df,use_container_width=True)
    st.bar_chart(df[["Weighted score","Rule score"]])

    best=max(weighted,key=weighted.get)
    st.success(f"Current preference result: Alternative {best} ({weighted[best]:.1f}/100)")
    st.markdown(compare_alternatives(results,weighted,criteria,route_metrics))

with plan_tab:
    st.subheader("Generated schematic floor plans")
    st.write(
        "Green route = resident movement from entrance to lounge. "
        "Red route = staff/nurse movement from nurse station to private residential space. "
        "Distances are approximate centerline travel distances."
    )
    for label in ["A","B","C"]:
        rm=route_metrics[label]
        m1,m2,m3=st.columns(3)
        m1.metric("Layout",alts[label].get("layout_type","").title())
        m2.metric("Resident route","—" if rm.get("resident_path_m") is None else f"{rm['resident_path_m']:.1f} m")
        m3.metric("Staff route","—" if rm.get("staff_path_m") is None else f"{rm['staff_path_m']:.1f} m")
        st.pyplot(figures[label],use_container_width=True)
        st.download_button(
            f"Download Alternative {label} PNG",
            data=fig_to_png_bytes(figures[label]),
            file_name=f"archireview_v7_{label}.png",
            mime="image/png",
            key=f"png_{label}",
            use_container_width=True,
        )
        st.divider()



with optimizer_tab:
    st.subheader("Automatic Courtyard Layout Optimizer")
    st.write(
        "This tab generates many room-order candidates for the courtyard option, "
        "scores them transparently, and returns the top three."
    )

    p1, p2, p3 = st.columns(3)
    w_adj = p1.slider("Adjacency", 0, 10, 9, key="opt_adj")
    w_priv = p2.slider("Privacy", 0, 10, 9, key="opt_priv")
    w_zone = p3.slider("Zoning", 0, 10, 7, key="opt_zone")

    p4, p5, p6 = st.columns(3)
    w_social = p4.slider("Social / garden-workshop", 0, 10, 8, key="opt_social")
    w_circ = p5.slider("Walking / circulation", 0, 10, 7, key="opt_circ")
    w_day = p6.slider("Daylight proxy", 0, 10, 5, key="opt_day")

    n_candidates = st.slider("Generated candidates", 30, 300, 120, 10)
    seed = st.number_input("Reproducibility seed", min_value=1, max_value=9999, value=27, step=1)

    opt_weights = {
        "Adjacency": float(w_adj),
        "Privacy": float(w_priv),
        "Zoning": float(w_zone),
        "Social": float(w_social),
        "Circulation": float(w_circ),
        "Daylight": float(w_day),
    }

    candidates = optimize_courtyard(
        alts["B"],
        n_candidates=int(n_candidates),
        weights=opt_weights,
        seed=int(seed),
    )
    top = candidates[:3]
    st.success(f"Generated {len(candidates)} unique candidates. Top 3 shown below.")

    rows = []
    for rank, cand in enumerate(top, 1):
        rows.append({
            "Rank": rank,
            "Score": cand["score"],
            "Adjacency": cand["criteria"]["Adjacency"],
            "Privacy": cand["criteria"]["Privacy"],
            "Zoning": cand["criteria"]["Zoning"],
            "Social": cand["criteria"]["Social"],
            "Circulation": cand["criteria"]["Circulation"],
            "Resident path m": cand["resident_path_m"],
            "Staff path m": cand["staff_path_m"],
        })
    st.dataframe(pd.DataFrame(rows).set_index("Rank"), use_container_width=True)

    for rank, cand in enumerate(top, 1):
        st.markdown(f"### Optimized Option {rank}")
        fig = draw_candidate(alts["B"], cand, title=f"Optimized Courtyard Option {rank}")
        st.pyplot(fig, use_container_width=True)
        st.download_button(
            f"Download Option {rank} PNG",
            data=optimizer_png(fig),
            file_name=f"archireview_v9_option_{rank}.png",
            mime="image/png",
            use_container_width=True,
            key=f"opt_png_{rank}",
        )

        descriptions = []
        for side in ["top", "right", "bottom", "left"]:
            names = [str(r.get("name", r.get("id", ""))) for r in cand["sides"][side]]
            descriptions.append(f"**{side.title()}:** " + " → ".join(names))
        st.markdown("  \n".join(descriptions))

    st.caption(
        "The optimizer is a reproducible randomized-search prototype. "
        "A higher score only means better under the currently encoded criteria and weights."
    )


with evidence_tab:
    st.markdown(evidence_markdown())
    st.info(
        "v8 correction: the Productive Garden is integrated with the Shared Garden "
        "and spatially coupled to the Community Workshop instead of being left isolated."
    )


def render_builder(label,project):
    st.subheader(f"Alternative {label}")
    c1,c2,c3=st.columns(3)
    name=c1.text_input("Project name",value=project.get("project_name",""),key=f"name_{label}")
    ptype=c2.text_input("Project type",value=project.get("project_type",""),key=f"type_{label}")
    options=["spine","courtyard","cluster"]
    current=project.get("layout_type","spine")
    layout=c3.selectbox("Layout type",options,index=options.index(current) if current in options else 0,key=f"layout_{label}")

    c4,c5=st.columns(2)
    total=c4.number_input("Total floor area (m²)",min_value=0.0,value=float(project.get("total_floor_area",0) or 0),key=f"total_{label}")
    circ=c5.number_input("Circulation area (m²)",min_value=0.0,value=float(project.get("circulation_area",0) or 0),key=f"circ_{label}")

    st.markdown("#### Rooms")
    rooms_editor=st.data_editor(pd.DataFrame(project.get("rooms",[])),num_rows="dynamic",use_container_width=True,key=f"rooms_{label}")

    st.markdown("#### Existing adjacencies")
    adj_rows=[{"room_a":p[0],"room_b":p[1]} for p in project.get("adjacencies",[]) if len(p)==2]
    adj_editor=st.data_editor(pd.DataFrame(adj_rows,columns=["room_a","room_b"]),num_rows="dynamic",use_container_width=True,key=f"adj_{label}")

    st.markdown("#### Required adjacencies")
    req_rows=[{"room_a":i["rooms"][0],"room_b":i["rooms"][1],"severity":i.get("severity","High")}
              for i in project.get("constraints",{}).get("required_adjacencies",[]) if len(i.get("rooms",[]))==2]
    req_editor=st.data_editor(pd.DataFrame(req_rows,columns=["room_a","room_b","severity"]),num_rows="dynamic",use_container_width=True,key=f"req_{label}")

    if st.button(f"Apply Alternative {label}",type="primary",use_container_width=True,key=f"apply_{label}"):
        rooms=[]
        for r in rooms_editor.to_dict("records"):
            rid=str(r.get("id","")).strip()
            if not rid:
                continue
            rooms.append({
                "id":rid,
                "name":str(r.get("name","")).strip(),
                "type":str(r.get("type","")).strip(),
                "area":float(r.get("area",0) or 0),
                "min_area":float(r.get("min_area",0) or 0),
                "zone":str(r.get("zone","")).strip(),
                "daylight_required":bool(r.get("daylight_required",False)),
                "external_wall":bool(r.get("external_wall",False)),
            })

        adj=[]
        for r in adj_editor.to_dict("records"):
            a,b=str(r.get("room_a","")).strip(),str(r.get("room_b","")).strip()
            if a and b:
                adj.append([a,b])

        req=[]
        for r in req_editor.to_dict("records"):
            a,b=str(r.get("room_a","")).strip(),str(r.get("room_b","")).strip()
            if a and b:
                req.append({"rooms":[a,b],"severity":str(r.get("severity","High")).strip() or "High"})

        st.session_state.alternatives[label]={
            **project,
            "project_name":name,
            "project_type":ptype,
            "layout_type":layout,
            "total_floor_area":total,
            "circulation_area":circ,
            "rooms":rooms,
            "adjacencies":adj,
            "constraints":{
                **project.get("constraints",{}),
                "required_adjacencies":req,
            },
        }
        st.rerun()

with a_tab:
    render_builder("A",alts["A"])
with b_tab:
    render_builder("B",alts["B"])
with c_tab:
    render_builder("C",alts["C"])

with ai_tab:
    selected=st.selectbox("Alternative",["A","B","C"])
    rm=route_metrics[selected]
    c1,c2,c3=st.columns(3)
    c1.metric("Rule score",f"{results[selected]['score']}/100")
    c2.metric("Resident path","—" if rm.get("resident_path_m") is None else f"{rm['resident_path_m']:.1f} m")
    c3.metric("Staff path","—" if rm.get("staff_path_m") is None else f"{rm['staff_path_m']:.1f} m")
    q=st.chat_input("Ask about the selected alternative...")
    if q:
        with st.chat_message("user"):
            st.write(q)
        with st.chat_message("assistant"):
            st.markdown(answer_question(q,alts[selected],results[selected],rm))

st.caption(
    "v9 is an evidence-informed generative/optimization research prototype. It is not a code-compliant architectural design or BIM authoring tool."
)
