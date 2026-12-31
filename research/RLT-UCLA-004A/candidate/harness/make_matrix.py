import json
S={"C0":"053513016e14d7dbae03ec73477c4e728fa778f7","C1":"dbee06dc1f69abd7e0b0a999bc316fb3e6bf3f2b","C2":"7734553384abb90d4cb1568aa036c278e372aafb","C3":"e8c1e9b842e6e7fa85a453e0423d3a149cd6fc32","PREKPP":"4427f7a31d3f7ea8ea76b5711eab802cb22754ac"}
R=["Rivers_real","Pipes_real","Flux_frc","bgc_real_BEC","bgc_real_MARBL"]; A=["Rivers_ana","Pipes_ana","Filament"]
IMG={"gnu":"ghcr.io/dafyddstephenson/roms_gfortran_build_env:1.0","intel":"ghcr.io/cworthy-ocean/marbl_ifx_openmpi:0.0"}
J=[]
def add(g,cfg,comp,case,patches="",shim=""):
    b=case.startswith("bgc_real"); J.append(dict(id=f"{g}-{cfg}-{comp}-{case}",group=g,config=cfg,ref=S[cfg],compiler=comp,image=IMG[comp],case=case,example="bgc_real" if b else case,bgc=case.split("_")[-1] if b else "",patches=patches,shim=shim))
for c in("C0","C1","C2","C3"):
    for k in("gnu","intel"):
        for e in R+A: add("CELL",c,k,e)
for e in R: add("D1","PREKPP","intel",e); add("D2","C1","gnu",e,"kpp_restore"); add("D5","C1","gnu",e,"partit_scalar")
for e in R+A[:2]: add("D3a","C1","gnu",e,"kpp_vtsq_only"); add("D3b","C1","gnu",e,"kpp_ghat_only")
for g,p,s in(("N1","syntax_error",""),("N2","","1")):
    for c,k in(("C0","intel"),("C2","intel"),("C1","gnu"),("C3","gnu")): add(g,c,k,"Filament",p,s)
for g,p,s in(("N3","syntax_error",""),("N4","","1")):
    for c,k in(("C2","intel"),("C3","gnu")): add(g,c,k,"bgc_real_BEC",p,s)
add("N4b","C3","gnu","bgc_real_BEC","kpp_restore","1"); add("N5","C1","gnu","Filament","benchmark_digit")
assert len({j["id"] for j in J})==len(J)<=256; json.dump(J,open("matrix-run1.json","w"),indent=1); print(len(J))
