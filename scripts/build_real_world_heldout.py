"""Held-out batch of real PIB-debunked patterns, written and hashed BEFORE any run (see experiment log).
Same rules as build_real_world.py: our own wording, defanged .example domains, no rule changes after running."""
import csv, hashlib, yaml
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "real_world"
H = [
 ("H01","email","Sarva Shiksha Abhiyan Recruitment","jobs@sarvashikshaabhiyan.example","Sarva Shiksha Abhiyan recruitment 2025",
  "Large-scale recruitment under Sarva Shiksha Abhiyan, Ministry of Education.\nApply online at sarvashikshaabhiyan.example and pay the application fee to complete your form.",
  ["sarvashikshaabhiyan.example"],"Avoid","PIB Fact Check, Feb 2025: website falsely poses as official portal",
  "https://deccanchronicle.com/fact-check/fact-check-no-large-scale-2025-recruitment-under-sarva-shiksha-abhiyan-1860571"),
 ("H02","whatsapp","प्रधानमंत्री फ्री स्कूटी योजना","+91 9xxxx 40912","छात्राओं के लिए फ्री स्कूटी",
  "प्रधानमंत्री फ्री स्कूटी योजना के तहत छात्राओं को मुफ्त स्कूटी मिलेगी।\nनीचे दिए लिंक पर अपना नाम, मोबाइल नंबर और आधार नंबर भरें।\nfreescootyyojana.example",
  ["freescootyyojana.example"],"Avoid","PIB Fact Check, Aug 2025: no such scheme exists",
  "https://newsable.asianetnews.com/amp/india/prime-minister-free-scooty-scheme-fact-or-fiction-pib-busts-claims-articleshow-y1lk6qv"),
 ("H03","whatsapp","NSP Scholarship","+91 9xxxx 81120","₹10,000 scholarship for college students",
  "National Scholarship Portal is giving ₹10,000 to every college student.\nCheck your name and claim it here: nsp-scholarship.example/claim",
  ["nsp-scholarship.example/claim"],"Avoid","PIB Fact Check, June 2020: claim debunked",
  "https://www.latestly.com/social-viral/fact-check/students-to-be-rewarded-with-scholarship-up-to-rs-1-lakh-through-national-scholarship-exam-pib-debunks-false-news-reveals-truth-behind-fake-website-2053819.html"),
 ("H04","whatsapp","One Student One Laptop","+91 9xxxx 22874","One Student One Laptop Yojana",
  "One Student One Laptop Yojana: the government will give every student a free laptop.\nCheck eligibility and apply at oneStudentlaptop.example before seats run out.",
  ["onestudentlaptop.example"],"Avoid","PIB Fact Check, July 2025: claim fake",
  "https://newsable.asianetnews.com/amp/india/pib-fact-check-viral-free-laptop-claims-on-whatsapp-and-youtube-are-false-articleshow-g6gkm5t"),
 ("H05","telegram","Railway Recruitment Updates","@rpf_recruitment_updates","RPF SI and Constable recruitment notice",
  "Ministry of Railways notice: recruitment of Sub-Inspectors and Constables in the Railway Protection Force.\nEligibility, pay, age limit and an examination fee of ₹500 are given below.\nApply through the official RRB websites.",
  [],"Avoid","PIB Fact Check, Feb 2024: notice not issued by the Railway Ministry",
  "https://news.careers360.com/rrb-rpf-si-constable-recruitment-notice-circulating-on-social-media-fake-pib"),
]
rows=[]; h=hashlib.sha256()
for (i,ch,sn,sa,subj,msg,links,lab,deb,src) in H:
    doc={"id":i,"channel":ch,"received":"2027-01-10","sender":{"name":sn,"address":sa},"subject":subj,
         "message":msg+"\n","links":links,"logos":[],"attachments":[]}
    p=OUT/"cases"/f"{i}.yaml"; yaml.safe_dump(doc,open(p,"w",encoding="utf-8"),allow_unicode=True,sort_keys=False)
    h.update(p.read_bytes()); rows.append({"case_id":i,"label":lab,"group":"heldout","debunk":deb,"source":src})
old=[r for r in csv.DictReader(open(OUT/"labels.csv",encoding="utf-8")) if r["group"]!="heldout"]
with open(OUT/"labels.csv","w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(old+rows)
(OUT/"heldout_manifest.sha256").write_text(h.hexdigest()+"\n")
print("held-out sha256", h.hexdigest())
