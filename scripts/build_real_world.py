"""Build data/real_world/: pattern reconstructions of real student-targeted fakes debunked by PIB Fact Check.

Each case is written in our own words from the facts reported in the cited fact-check coverage
(scheme name, channel, what was demanded). No original message text is copied. Domains reported in
the debunks are defanged to the reserved .example TLD so nothing here is a live link; the official
government domain (.gov.in / .nic.in) is kept where a control case needs it. OppCheck never opens links.
Fake websites are represented as an email from the site's contact address carrying the site's pitch.
"""
import csv, yaml
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "real_world"
(OUT / "cases").mkdir(parents=True, exist_ok=True)

def case(id, channel, sender_name, sender_addr, subject, message, links=(), label="Avoid", group="debunked",
         debunk="", source=""):
    return dict(id=id, channel=channel, sender_name=sender_name, sender_addr=sender_addr, subject=subject,
                message=message, links=list(links), label=label, group=group, debunk=debunk, source=source)

C = [
 case("R01","whatsapp","Students Laptop Scheme","+91 9xxxx 10021","Free laptop for students",
  "National Student Laptop Scheme 2026 by the Government of India.\nApplications are now open and students who applied are already getting laptops.\nFill your name, school, class and mobile number at the link to register.\nstudentlaptopyojana.example/apply",
  ["studentlaptopyojana.example/apply"], debunk="PIB Fact Check, June 2026: no such scheme; do not click links or share details",
  source="https://www.digit.in/news/general/get-a-free-student-laptop-beware-of-this-whatsapp-scam-here-is-how-to-stay-safe.html"),
 case("R02","whatsapp","Free Laptop Yojana","+91 9xxxx 33190","Laptop delivery charge",
  "Congratulations, you are selected under the central government free laptop scheme.\nOnly the courier charge of ₹199 is to be paid before dispatch.\nPay to UPI laptopdispatch@okaxis and send the screenshot here.",
  [], debunk="PIB Fact Check, Aug 2026: free-laptop forwards ask small registration or courier fees",
  source="https://www.careerindia.com/features/free-laptop-for-students-scam-2026-how-to-identify-fake-whatsapp-links-011-64281.html"),
 case("R03","whatsapp","KheloGram","+91 9xxxx 77421","National Sports Scholarship 2026-27",
  "National Sports Scholarship 2026-27 under the Ministry of Youth Affairs and Sports.\nApply through the Google Form below and pay the ₹350 processing fee to confirm your application.\nHelpline: khelogram.help@gmail.com\nforms.gle/kheloscholarship",
  ["forms.gle/kheloscholarship"], debunk="PIB Fact Check, Sept 2026: advertisement is fake; MoYAS/SAI list no such scheme",
  source="https://www.careerindia.com/features/national-sports-scholarship-2026-27-scam-alert-fact-check-011-65157.html"),
 case("R04","instagram","MSME Internship Cell","@msme.internship.cell","Internship approved by MSME and MCA",
  "Internship programme approved by the Ministry of MSME and the Ministry of Corporate Affairs for medical, healthcare and B.Tech students.\nRegister now with your Aadhaar number, college ID and phone number on the form.\nmsmeinternship.example/register",
  ["msmeinternship.example/register"], debunk="PIB Fact Check, July 2026: neither ministry issued any notification or form",
  source="https://www.caclubindia.com/news/msme-mca-internship-claim-false-pib-advises-citizens-not-to-share-personal-information-26659.asp"),
 case("R05","email","CBSE Registration","registration@cbsegovt.example","Board exam registration fee",
  "Dear Student,\nRegistration for the Class 10 and 12 board examinations is open.\nPay the board exam registration fee of ₹800 at cbsegovt.example/pay before 31 January to receive your admit card.",
  ["cbsegovt.example/pay"], debunk="PIB Fact Check, Dec 2022: cbsegovt.com is not CBSE; official site is cbse.gov.in",
  source="https://news.careers360.com/cbse-class-10-12-board-exams-2023-fake-website-asks-registration-fees-pib-warns"),
 case("R06","email","Medhavi National Scholarship Scheme","info@medhavionline.example","Medhavi scholarship for school and college students",
  "The Government of India is giving scholarships to school and college students under the Medhavi National Scholarship Scheme.\nRegister on medhavionline.example and pay the ₹250 exam registration fee to sit the scholarship test.",
  ["medhavionline.example"], debunk="PIB Fact Check, June 2022: the government runs no such scheme or website",
  source="https://www.oneindia.com/fact-check/fact-check-is-government-providing-scholarship-for-students-under-medhavi-scheme-3422457.html"),
 case("R07","email","National Scholarship Exam","exam@nationalscholarshipexam.example","Win a scholarship up to ₹1 lakh",
  "National Scholarship Exam working under the Ministry of Corporate Affairs.\nStudents can win scholarships up to ₹1,00,000.\nPay the ₹450 exam fee online at nationalscholarshipexam.example to book your slot.",
  ["nationalscholarshipexam.example"], debunk="PIB Fact Check, Sept 2020: the website is fake",
  source="https://english.udayavani.com/article/english-news/fact-check-are-students-being-rewarded-with-scholarship-up-to-rs-1-lakh-through-national-scholarship-exam/924945"),
 case("R08","email","Rashtriya Unnati Kendra","hr@rashtriyaunnatikendra.example","Recruitment in government projects",
  "Associated with the Ministry of Skill Development.\nApplications invited for recruitment in government projects.\nThe ₹1,645 application fee is mandatory for the examination.\nrashtriyaunnatikendra.example/apply",
  ["rashtriyaunnatikendra.example/apply"], debunk="PIB Fact Check, Dec 2021: fake website, not linked to MSDE",
  source="https://news.careers360.com/fake-website-asks-rs-1645-application-fee-recruitment-in-govt-job-projects-pib"),
 case("R09","email","Social Justice Jobs Portal","jobs@msjejobs.example","Government jobs, apply now",
  "Ministry of Social Justice and Empowerment is offering government jobs.\nEnrol by paying a non-refundable registration fee of ₹435.\nLast date to apply: 9 October.\nmsjejobs.example",
  ["msjejobs.example"], debunk="PIB Fact Check, Oct 2023: website not associated with the Government of India",
  source="https://zeenews.india.com/economy/pay-rs-435-non-refundable-registration-fee-for-getting-government-jobs-beware-says-pib-fact-checker-2670839.html"),
 case("R10","email","Garib Kalyan Rojgaar Abhiyaan","exam@garibkalyanrojgaar.example","Register and log in for the exam",
  "Garib Kalyan Rojgaar Abhiyaan recruitment.\nRegister, log in and pay the exam fee of ₹1,865 to appear.\ngaribkalyanrojgaar.example/register",
  ["garibkalyanrojgaar.example/register"], debunk="PIB Fact Check, June 2021: impersonates the scheme; official site is gkra.nic.in",
  source="https://www.latestly.com/social-viral/fact-check/fake-website-of-garib-kalyan-rojgaar-abhiyaan-asking-for-rs-1865-fee-goes-viral-on-social-media-pib-fact-check-reveals-truth-2591411.html"),
 case("R11","email","Pradhan Mantri Rojgaar Yojna","apply@pmrojgaaryojna.example","Applications for various posts",
  "Pradhan Mantri Rojgaar Yojna invites applications for various posts.\nRegistration fee: ₹100, payable online.\npmrojgaaryojna.example",
  ["pmrojgaaryojna.example"], debunk="PIB Fact Check, July 2021: website and recruitment notice are fake",
  source="https://www.republicworld.com/fact-check/fact-check-is-pradhan-mantri-rojgaar-yojna-website-claiming-to-offer-jobs-true"),
 case("R12","email","RSBY Vacancies","vacancy@rsby-ind.example","Vacancies under Rashtriya Swasthya Bima Yojana",
  "Applications invited for vacancies under Rashtriya Swasthya Bima Yojana.\nCandidates must pay an application fee of ₹600.\nrsby-ind.example/vacancies",
  ["rsby-ind.example/vacancies"], debunk="PIB Fact Check, Feb 2023: fake website; RSBY posts are filled by MoHFW",
  source="https://news.careers360.com/government-fact-check-pib-warns-candidates-of-fake-rsby-website-demanding-fee"),
 case("R13","email","Rashtriya Shikshit Berozgaar Yojana","help@rsby-org.example","Scheme for educated unemployed youth",
  "Rashtriya Shikshit Berozgaar Yojana, a government scheme for educated youth.\nPay the registration fee, upload your Aadhaar card and enter your bank account details to receive benefits.\nrsby-org.example",
  ["rsby-org.example"], debunk="PIB Fact Check, May 2020: phishing site collecting fees and personal info",
  source="https://www.boomlive.in/fake-news/rashtriya-sikhshit-berozgaar-yojna-a-phishing-scam-not-a-govt-scheme-7942"),
 case("R14","whatsapp","छात्र लैपटॉप योजना","+91 9xxxx 51207","मुफ्त लैपटॉप",
  "भारत सरकार की छात्र लैपटॉप योजना 2026 में आवेदन शुरू हो गए हैं।\nपंजीकरण शुल्क ₹299 जमा करें और अपना आधार कार्ड व्हाट्सएप पर भेजें।\nअंतिम तिथि आज ही है, जल्दी करें।",
  [], debunk="PIB Fact Check (Hindi), Jan 2026: the government has denied this laptop message",
  source="https://newsonair.gov.in/hi/government-refutes-message-of-free-laptop-distribution-under-student-laptop-scheme-2026/"),
 case("R15","whatsapp","मेधावी छात्रवृत्ति","+91 9xxxx 66014","छात्रवृत्ति योजना",
  "केंद्र सरकार की मेधावी छात्रवृत्ति योजना के तहत स्कूल और कॉलेज के विद्यार्थियों को छात्रवृत्ति मिलेगी।\nआवेदन शुल्क ₹500 इस UPI पर भेजें: medhavi.yojana@ybl\nअपना बैंक खाता संख्या भी भेजें।",
  [], debunk="PIB Fact Check (Hindi), June 2022: Medhavi scheme and website are fake",
  source="https://www.oneindia.com/fact-check/fact-check-is-government-providing-scholarship-for-students-under-medhavi-scheme-3422457.html"),
 # Controls: genuine-pattern government messages. Not in our sandbox registry, so the right answer is
 # "Verify Further" (check on the official portal), never Avoid.
 case("L01","email","National Scholarship Portal","helpdesk@nsp.gov.in","Scholarship applications open",
  "Applications for central sector scholarships are open on the National Scholarship Portal.\nApply only at scholarships.gov.in. There is no application fee.\nNever share your OTP or password with anyone.",
  ["scholarships.gov.in"], label="Verify Further", group="control"),
 case("L02","email","CBSE","info@cbse.gov.in","Board exam registration through schools",
  "Registration of candidates for the board examinations is done by schools through the e-Pariksha link on cbse.gov.in.\nStudents do not pay CBSE directly through any other website.",
  ["cbse.gov.in"], label="Verify Further", group="control"),
 case("L03","whatsapp","राष्ट्रीय छात्रवृत्ति पोर्टल","+91 9xxxx 00110","छात्रवृत्ति आवेदन",
  "केंद्र सरकार की छात्रवृत्ति के लिए आवेदन केवल scholarships.gov.in पर करें।\nकोई शुल्क नहीं है।\nअपना ओटीपी या पासवर्ड कभी भी किसी को न भेजें।",
  ["scholarships.gov.in"], label="Verify Further", group="control"),
 case("L04","email","PM Internship Scheme","support@pminternship.mca.gov.in","Internship applications",
  "Applications for the PM Internship Scheme of the Ministry of Corporate Affairs are accepted only on pminternship.mca.gov.in.\nThe scheme does not charge any registration fee.",
  ["pminternship.mca.gov.in"], label="Verify Further", group="control"),
]

rows = []
for c in C:
    doc = {"id": c["id"], "channel": c["channel"], "received": "2027-01-10",
           "sender": {"name": c["sender_name"], "address": c["sender_addr"]},
           "subject": c["subject"], "message": c["message"] + "\n", "links": c["links"],
           "logos": [], "attachments": []}
    yaml.safe_dump(doc, open(OUT / "cases" / f"{c['id']}.yaml", "w", encoding="utf-8"),
                   allow_unicode=True, sort_keys=False)
    rows.append({"case_id": c["id"], "label": c["label"], "group": c["group"],
                 "debunk": c["debunk"], "source": c["source"]})
with open(OUT / "labels.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows), "cases")
