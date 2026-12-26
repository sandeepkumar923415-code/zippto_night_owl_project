import pandas as pd
from reportlab.platypus import *
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
S=getSampleStyleSheet()
def table(rows):
    t=Table([[Paragraph(str(c),S['BodyText']) for c in r] for r in rows],repeatRows=1)
    t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.lightgrey),('VALIGN',(0,0),(-1,-1),'TOP')]));return t
def build(src,out):
    flow=[];rows=[]
    for line in open(src,encoding='utf-8').read().split('\n')+['']:
        line=line.replace('₹','Rs ')
        if line.startswith('|'):
            c=[x.strip() for x in line.strip('|').split('|')]
            if not set(''.join(c))<=set('-: '): rows.append(c)
            continue
        if rows: flow+=[table(rows),Spacer(1,6)];rows=[]
        if line.startswith('# '): flow.append(Paragraph(line[2:],S['Title']))
        elif line.startswith('## '): flow.append(Paragraph(line[3:],S['Heading2']))
        elif line.startswith('- '): flow.append(Paragraph(line[2:],S['BodyText'],bulletText='•'))
        elif line: flow.append(Paragraph(line,S['BodyText']))
    d=SimpleDocTemplate(out,pagesize=A4,topMargin=40,bottomMargin=40,leftMargin=45,rightMargin=45);d.build(flow);print(out,d.page,'pages')
def md(path): 
    d=pd.read_csv(path).round(3); return '\n'.join('| '+' | '.join(map(str,r))+' |' for r in [list(d.columns)]+d.values.tolist())
ans=[('1 Delivered orders','316,981'),('2 Net GMV by city since launch','Bengaluru ₹3,21,23,772; Mumbai ₹2,91,64,027; Gurugram ₹1,70,17,373; Hyderabad ₹1,68,15,853'),('3 Night share','16.89%'),('4 AOV night / day','₹475.08 / ₹575.30'),('5 On-time night / day','80.31% / 66.58%'),('6 Margin per order night / day','-₹21.52 / ₹97.17'),('7 Worst night city','Hyderabad (-₹52.14)'),('8 Night repeat rate','85.72%'),('9 Refund rate night / day','2.72% / 1.81%'),('10 Duplicates removed','3,702'),('11 UTC rows','102,224'),('12 Night orders per user','Free 0.747, control 0.650, lift 14.85%')]
report=f"""# Zippto Night Owl: Analysis Report
## Data quality (M1)
| Issue | Rows affected | Fix |
|---|---|---|
| Duplicate order IDs (both source systems) | 3,702 removed | One row per order_id; copies agree on time, GMV, status and city |
| UTC and IST mixed | 102,224 raw rows in UTC | Added 5h30 to legacy_pos rows |
| City spellings and trailing spaces | about 1 lakh raw rows | Trim, lowercase, map to 4 cities |
| Test orders | 900 after de-duplication | Removed (is_test) |
| Cancelled orders | 8,661 | Excluded |
| Refunds as negative rows | 10,005 | Joined to parent order by ID; no orphans |

Counts: 340,249 raw, 336,547 after de-duplication, 335,647 after removing tests, 316,981 delivered.
## Unit economics (M2)
Net revenue = 22% of (GMV - discount) + delivery fee. Less rider, ₹7 packaging and ₹2,300 per night store-night. Refunds are not in the cost sheet's formula, so they are shown separately (after_refunds). No orders fall between 04:00 and 06:00.

{md('docs/unit_economics.csv')}

Night orders are not margin-positive: -₹21.52 per order (-₹34.44 after refunds). Before store cost they earn ₹48.71, but the store adds ₹70.23 per order.
## The 12 questions (M3)
Queries are in docs/ANSWERS.md and sql/02_questions.sql.

| Question | Answer |
|---|---|
"""+'\n'.join(f'| {a} | {b} |' for a,b in ans)+f"""
## Experiment (M4)
Randomisation looks sound: group split p = 0.34, city mix p = 0.49, and pre-launch orders and GMV do not differ significantly. Intervals are 95%, using Welch's t-test.

{md('docs/experiment.csv')}

Free delivery did not raise conversion significantly. It raised night orders per user, left AOV unchanged and cut margin, including all-day margin per user.

Novelty effect:

{md('docs/novelty_weekly.csv')}

The lift fell from about 37% in week 9 to about 0% in week 16.
## Dashboard (M5)
Streamlit app (app.py). Night store cost is split equally across the orders of each store-night. Filtering to one experiment group gives it only its share of that cost.
## AI judgment (M7)
- AI (Claude) wrote the cleaning SQL, analysis code, dashboard and these documents.
- Checks in the code: no unmapped city, duplicate copies compared field by field, allocated store cost equal to the total store cost.
- Where AI was wrong: its first city mapping missed trailing spaces ("bengaluru ", "hyderabad "). Those rows had no city, so Bengaluru ranked second instead of first and Hyderabad's night margin was wrong. Seeing a blank city in the Q2 output exposed it; the fix was to trim before mapping.
"""
open('docs/REPORT.md','w',encoding='utf-8').write(report)
memo="""# CFO memo: Zippto Night Owl
Data: 28 September to 22 November 2026.
## Decision
End free night delivery. Do not expand night delivery. Keep it in Bengaluru and Mumbai on trial, and test running fewer night stores in Hyderabad and Gurugram. Review after 4 weeks.
## Evidence
- Night orders lose ₹21.52 each (day orders earn ₹97.17). The total night loss is about ₹6.3 lakh in 8 weeks, or ₹10.1 lakh after refunds.
- Free delivery costs margin: ₹37.26 per night order before store cost, against ₹61.99 in control. All-day margin per user fell ₹7.47 (95% CI ₹1.16 to ₹13.77).
- Its order lift did not last: about 37% in week 9, about 0% in week 16.
## What this does not solve
Removing free delivery is not enough alone. At control-group margin, a store needs about 37 orders a night to cover ₹2,300; the average is about 33, and Hyderabad and Gurugram are lower.
## Risks
- Fewer stores may lengthen delivery times and lose orders. Test one store per city first.
- The experiment tested free versus paid delivery, not closing stores. It gives no evidence on that step.
- Eight weeks may not show seasonal demand or long-term retention (night repeat rate is 85.72%).
- Night refund rate (2.72%) is above day (1.81%) and needs a root-cause check.
"""
open('docs/CFO_MEMO.md','w',encoding='utf-8').write(memo)
build('docs/REPORT.md','docs/REPORT.pdf'); build('docs/CFO_MEMO.md','docs/CFO_MEMO.pdf')
